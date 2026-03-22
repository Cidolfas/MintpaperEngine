import gi
gi.require_version('Gtk', '3.0')
gi.require_version('WebKit2', '4.1')
from gi.repository import Gtk, GLib, Gdk, WebKit2
from pathlib import Path

from engine.window import MintpaperEvents
from plugins import MintpaperPlugin

class WebviewPlugin(MintpaperPlugin):
    @staticmethod
    def get_plugin_info():
        return {
            'display_name': 'Webview',
            'description': 'Display a local html page with javascript interactivity'
        }

    @staticmethod
    def get_plugin_settings_info():
        return [
            {
                'property': ['muted', 'volume'],
                'default': [True, 50],
                'control_type': MintpaperSettingsControlTypes.CHECKBOX_AND_SLIDER,
                'checkbox_settings': {'label': 'Mute'},
                'slider_settings': {'lower': 0, 'upper': 100},
                'category': 'Audio'
            },
            {
                'property': 'html_path',
                'default': '',
                'control_type': MintpaperSettingsControlTypes.FILE_PATH
            },
            {
                'property': 'fps_limit',
                'default': 60,
                'control_type': MintpaperSettingsControlTypes.SLIDER,
                'settings': {'lower': 15, 'upper': 144},
                'label': 'FPS Limit'
            }
        ]

    def __init__(self, engine, settings):
        super().__init__(engine, settings)
        self.webview = None

        self.event_handlers = {
            MintpaperEvents.MOUSE_MOVE: self.on_mouse_move,
            MintpaperEvents.MOUSE_CLICK: self.on_mouse_click,
            MintpaperEvents.UPDATE_STATS: self.update_stats,
            MintpaperEvents.SET_VOLUME: self.set_volume,
            MintpaperEvents.SET_MUTED: self.set_muted,
            MintpaperEvents.SET_PAUSED: self.set_paused
        }
    
    def setup(self):
        if 'html_path' not in settings:
            return False

        file_path = Path(settings['html_path']).absolute()
        if not file_path.is_file():
            return False

        self.webview = WebKit2.WebView()
        self.webview.set_background_color(Gdk.RGBA(0, 0, 0, 0))
        
        webview_settings = self.webview.get_settings()
        webview_settings.set_allow_file_access_from_file_urls(True)
        webview_settings.set_enable_2d_canvas_acceleration(True)
        webview_settings.set_media_playback_allows_inline(True)
        webview_settings.set_media_playback_requires_user_gesture(False)
        
        self.engine.container.pack_start(self.webview, True, True, 0)
        self.engine.window.show_all()

        self.webview.set_is_muted(self.settings.get('muted', True))
        
        self.webview.load_uri(file_path.as_uri())

        # Make sure the webview has loaded before we execute JS
        fps_limit = self.settings.get('fps_limit', 60)
        volume = self.settings.get('volume', 50)
        GLib.timeout_add(1000, lambda: self.webview.run_javascript(f"if(window.setFPS) {{ setFPS({fps_limit}); if(window.updateVolume) {{ updateVolume({volume}); }}}}"))

        return True

    def on_mouse_move(self, data):
        local_x = data.get('local_x')
        local_y = data.get('local_y')
        script = f"if(window.updateMouse) {{ window.updateMouse({local_x}, {local_y}); }}"
        GLib.idle_add(self.webview.run_javascript, script, None, None, None)

    def on_mouse_click(self, data):
        val = "true" if data.get('clicked') else "false"
        script = f"if(window.updateClick) {{ window.updateClick({val}); }}"
        GLib.idle_add(self.webview.run_javascript, script, None, None, None)

    def update_stats(self, data):
        json_stats = json.dumps(data)
        GLib.idle_add(engine.webview.run_javascript, f"if (window.updateStats) {{ updateStats({json_stats}); }}", None, None, None)
    
    def set_paused(self, data):
        should_pause = data.get('should_pause', True)

        # 1. Hardware Pause: Stop the WebKit process from rendering
        # This is the 'Nuclear' pause that saves CPU
        if hasattr(self.webview, 'set_is_paused'):
            self.webview.set_is_paused(should_pause)
        
        # 2. JS Fallback: Also tell the JS to stop any loops/animations
        val = "true" if should_pause else "false"
        script = f"""
            if (window.mintpaper_paused !== {val}) {{
                window.mintpaper_paused = {val};
                document.querySelectorAll('video').forEach(v => {val} ? v.pause() : v.play());
                // Custom event for wallpaper creators to listen to
                window.dispatchEvent(new CustomEvent('wallpaperPause', {{ detail: {val} }}));
            }}
        """
        self.webview.run_javascript(script, None, None, None)

    def set_volume(self, data):
        volume = data.get('volume', 0)
        script = f"if(window.updateVolume) {{ updateVolume({volume}); }}"
        GLib.idle_add(engine.webview.run_javascript, script, None, None, None)

    def set_muted(self, data):
        should_mute = data.get('should_mute', True)
        self.webview.set_is_muted(should_mute)
