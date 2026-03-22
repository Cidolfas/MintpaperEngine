import gi
gi.require_version('Gtk', '3.0')
gi.require_version('WebKit2', '4.1')
from gi.repository import Gtk, Gdk, WebKit2
import os
import mpv

from plugins import MintpaperPlugin

class MintpaperEvents:
    MOUSE_MOVE = "MOUSE_MOVE"
    MOUSE_CLICK = "MOUSE_CLICK"
    UPDATE_STATS = "UPDATE_STATS"
    SET_VOLUME = "SET_VOLUME"
    SET_MUTED = "SET_MUTED"
    SET_PAUSED = "SET_PAUSED"
    PERFORMANCE_MODE = "PERFORMANCE_MODE"

class MintpaperEngine:
    def __init__(self, mon_data):
        self.mon = mon_data
        self.window = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
        
        # Enable transparency support
        screen = self.window.get_screen()
        visual = screen.get_rgba_visual()
        if visual:
            self.window.set_visual(visual)

        # STABLE LAYERING: DESKTOP ensures icons are on top
        self.window.set_type_hint(Gdk.WindowTypeHint.DESKTOP)
        self.window.set_keep_below(True)
        self.window.set_decorated(False)
        self.window.set_accept_focus(False)
        self.window.set_skip_taskbar_hint(True)
        
        geo = mon_data.get('geometry', mon_data) 
        self.window.move(geo['x'], geo['y'])
        self.window.resize(geo['w'], geo['h'])
        
        self.container = Gtk.Box()
        self.window.add(self.container)

        self.performance_mode_active = False

        self.plugin = None

    def destroy(self):
        if self.plugin:
            self.plugin.teardown()

        self.window.destroy()

    def set_plugin(self, cls):
        if self.plugin:
            self.plugin.teardown()

        if not isinstance(cls, type) or not issubclass(cls, MintpaperPlugin):
            self.plugin = None
            return

        settings = cls.build_settings_dict(self.mon)

        self.plugin = cls(self, settings)
        if not self.plugin.setup():
            self.plugin = None

    def update(self):
        if not self.window.get_realized():
            return

        if self.plugin:
            self.plugin.update()

    def handle_event(self, event, data):
        if not self.window.get_realized():
            return

        if not self.plugin:
            return

        if event == MintpaperEvents.MOUSE_MOVE:
            geo = self.mon['geometry']
            local_x = data.get('x', -1) - geo['x']
            local_y = data.get('y', -1) - geo['y']
            
            if not (0 <= local_x <= geo['w'] and 0 <= local_y <= geo['h']):
                return
            
            data = { 'local_x': local_x, 'local_y': local_y }
        
        self.plugin.handle_event(event, data)

    def set_performance_mode(self, new_mode):
        if new_mode != self.performance_mode_active:
            self.performance_mode_active = new_mode
            self.handle_event(MintpaperEvents.PERFORMANCE_MODE, {'active': new_mode})
