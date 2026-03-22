import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk
import mpv
from pathlib import Path

from engine.window import MintpaperEvents
from plugins import MintpaperPlugin

class VideoPlugin(MintpaperPlugin):
    @staticmethod
    def get_plugin_info():
        return {
            'display_name': 'Video',
            'description': 'Display a looping video file'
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
                'property': 'video_path',
                'default': '',
                'control_type': MintpaperSettingsControlTypes.FILE_PATH
            },
            {
                'property': 'stretch_to_fit',
                'default': True,
                'control_type': MintpaperSettingsControlTypes.COMBO_BOX,
                'options': [('Stretch to fit', True), ('Shrink to fit', False)]
            }
        ]

    def __init__(self, engine, settings):
        super().__init__(engine, settings)
        self.player = None

        self.event_handlers = {
            MintpaperEvents.SET_PAUSED: self.set_paused,
            MintpaperEvents.SET_MUTED: self.set_muted,
            MintpaperEvents.SET_VOLUME: self.set_volume
        }
    
    def setup(self):
        if 'video_path' not in settings:
            return False

        file_path = Path(settings['video_path']).absolute()
        if not file_path.is_file():
            return False

        panscan = 1.0
        if 'stretch_to_fit' in settings:
            panscan = 1.0 if settings['stretch_to_fit'] else 0.0

        drawing_area = Gtk.DrawingArea()
        self.engine.container.pack_start(drawing_area, True, True, 0)
        
        # We must show the window so the DrawingArea gets an X11 ID (wid)
        self.engine.window.show_all()
        
        wid = drawing_area.get_window().get_xid()
        self.player = mpv.MPV(wid=wid, loop=True, hwdec="auto", stop_screensaver="no", mute=self.settings.get('muted', True), panscan=panscan)
        self.player.volume = self.settings.get('volume', 50)
        self.player.play(video_path)

        return True
    
    def set_paused(self, data):
        self.player.pause = data.get('should_pause', True)

    def set_muted(self, data):
        self.player.mute = data.get('should_mute', True)

    def set_volume(self, data):
        volume = data.get('volume', 0)
        self.player.volume = volume
