import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk
import mpv
from pathlib import Path
import random
from datetime import datetime

from plugins import MintpaperPlugin
from ui.editor import MintpaperSettingsControlTypes

class SlideshowPlugin(MintpaperPlugin):
    @staticmethod
    def get_plugin_info():
        return {
            'display_name': 'Slideshow',
            'description': 'Display a random video file from a directory, changing over time'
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
                'property': 'video_folder',
                'default': '',
                'control_type': MintpaperSettingsControlTypes.DIRECTORY_PATH
            },
            {
                'property': 'file_filter',
                'default': '',
                'control_type': MintpaperSettingsControlTypes.TEXT_ENTRY,
                'label': "FileFilter"
            },
            {
                'property': 'stretch_to_fit',
                'default': True,
                'control_type': MintpaperSettingsControlTypes.COMBO_BOX,
                'options': [('Stretch to fit', True), ('Shrink to fit', False)]
            },
            {
                'property': 'cycle_duration',
                'default': 300,
                'control_type': MintpaperSettingsControlTypes.SPIN_BUTTON,
                'settings': {'lower': 0, 'upper': 9999, 'step_increment': 30},
                'label': "Cycle time (in seconds)"
            }
        ]

    def __init__(self, engine, settings):
        super().__init__(engine, settings)
        self.player = None
        self.folder_path = None
        self.current_video_path = None
        self.last_cycle_time = datetime.min

        self.event_handlers = {
            MintpaperEvents.SET_PAUSED: self.set_paused,
            MintpaperEvents.SET_MUTED: self.set_muted,
            MintpaperEvents.SET_VOLUME: self.set_volume
        }
    
    def setup(self):
        if 'video_folder' not in self.settings:
            return False

        self.folder_path = Path(self.settings['video_folder']).absolute()
        if not self.folder_path.is_dir():
            return False

        drawing_area = Gtk.DrawingArea()
        self.engine.container.pack_start(drawing_area, True, True, 0)
        
        # We must show the window so the DrawingArea gets an X11 ID (wid)
        self.engine.window.show_all()
        
        wid = drawing_area.get_window().get_xid()
        panscan = 1.0 if self.settings.get('stretch_to_fit', True) else 0.0
        self.player = mpv.MPV(wid=wid, loop=True, hwdec="auto", stop_screensaver="no", mute=self.settings.get('muted', True), panscan=panscan)
        self.play_next_video()

        return True

    def update(self):
        cycle_duration = self.settings.get('cycle_duration', 300)

        if cycle_duration <= 0:
            return

        now = datetime.now()
        delta = now - self.last_cycle_time
        if delta.total_seconds() >= cycle_duration:
            self.play_next_video()
            self.last_cycle_time = now
    
    def set_paused(self, data):
        self.player.pause = data.get('should_pause', True)

    def set_muted(self, data):
        self.player.mute = data.get('should_mute', True)

    def set_volume(self, data):
        volume = data.get('volume', 0)
        self.player.volume = volume

    def play_next_video(self):
        if not self.folder_path:
            return

        possible_videos = list(self.folder_path.glob(self.settings.get('file_filter', ''), case_sensitive=False))
        if self.current_video_path:
            possible_videos = [path for path in possible_videos if path is not self.current_video_path]

        next_video = random.choice(possible_videos)

        self.current_video_path = next_video
        self.player.play(self.current_video_path.as_posix())
