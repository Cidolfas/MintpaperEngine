#!/usr/bin/env python3
import socket
import sys

_instance_lock_socket = None

def ensure_single_instance():
    lock_socket = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    try:
        lock_socket.bind('\0mintpaper_engine_lock')
        return lock_socket
    except socket.error:
        print("Wallpapery: Mintpaper is already running in the background.")
        sys.exit(0)

ensure_single_instance()


import gi
gi.require_version('Gtk', '3.0')
gi.require_version('WebKit2', '4.1') 
gi.require_version('AyatanaAppIndicator3', '0.1')
from gi.repository import Gtk, GLib, Gdk # Added Gdk for signals
from gi.repository import AyatanaAppIndicator3 as AppIndicator
import os
import json
import sys
import psutil
from pynput import mouse

# --- PORTABILITY FIX ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.environ['PYTHONUNBUFFERED'] = '1'

try:
    from engine import MintpaperEngine, MintpaperEvents, AudioController
    from ui.editor import MintpaperControlPanel
    from engine.display import sync_config, get_monitor_data
    from plugins import MintpaperPlugin, NoPlugin, load_plugin_folder
except ImportError as e:
    print(f"Error: Could not find engine components. {e}")
    sys.exit(1)

class WallpaperyApp:
    def __init__(self):
        print("Wallpapery: Starting MintpaperEngine manager...")
        
        # 1. Hardware Discovery & Configuration Sync
        # This replaces manual load_config and the temp_scanner
        self.config = sync_config(os.path.join(BASE_DIR, "config.json"))
        self.engines = []

        load_plugin_folder('./plugins')

        # 2. Setup Windows for each monitor detected in config.json
        for mon_data in self.config["monitors"]:
            self.setup_monitor(mon_data)

        # 3. Audio & UI Setup
        self.audio_ctrl = AudioController(engines=self.engines)
        self.audio_ctrl.start()
        self.ui = MintpaperControlPanel(self)

        # 4. Global Interactivity (Mouse Listener)
        self.mouse_listener = mouse.Listener(on_move=self.on_mouse_move, on_click=self.on_mouse_click)
        self.mouse_listener.start()

        # 5. --- SYSTEM EVENT LISTENER ---
        # If you rotate a monitor or plug a new one in, this triggers a reload
        self.screen = Gdk.Screen.get_default()
        if self.screen:
            self.screen.connect("monitors-changed", self.on_monitors_changed)

        GLib.timeout_add(500, self.update_loop)
        GLib.timeout_add(2000, self.update_system_stats)

        self.setup_tray()

    def setup_tray(self):
        self.indicator = AppIndicator.Indicator.new(
            "mintpaper-engine",
            "applications-graphics",
            AppIndicator.IndicatorCategory.APPLICATION_STATUS
        )
        self.indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)
        menu = Gtk.Menu()
        item_panel = Gtk.MenuItem(label="Control Panel")
        item_panel.connect("activate", lambda _: self.ui.present() if hasattr(self, 'ui') and self.ui else print("Wallpapery: UI not ready yet."))
        menu.append(item_panel)

        item_quit = Gtk.MenuItem(label="Quit")
        item_quit.connect("activate", self.on_quit)
        menu.append(item_quit)

        menu.show_all()
        self.indicator.set_menu(menu)

    def on_quit(self, *args):
        print("Mintpaper: Cleaning up engine...")
        for engine in self.engines:
            engine.destroy()
            
        if hasattr(self, 'editor') and self.editor:
            self.editor.destroy()
        Gtk.main_quit()

    def on_monitors_changed(self, screen):
        """Triggers when Linux Mint detects a display geometry change."""
        print("Wallpapery: Display geometry changed! Syncing config and reloading...")
        self.config = sync_config(os.path.join(BASE_DIR, "config.json"))
        self.reload_engines()

    def on_mouse_move(self, x, y):
        for engine in self.engines:
            engine.handle_event(MintpaperEvents.MOUSE_MOVE, {'x': x, 'y': y})

    def on_mouse_click(self, x, y, button, pressed):
        if button == mouse.Button.left:
            for engine in self.engines:
                engine.handle_event(MintpaperEvents.MOUSE_CLICK, {'pressed': pressed})

    def update_system_stats(self):
        stats = {
            "cpu": psutil.cpu_percent(interval=None),
            "ram": psutil.virtual_memory().percent,
            "disk": psutil.disk_usage('/').percent
        }
        for engine in self.engines:
            engine.handle_event(MintpaperEvents.UPDATE_STATS, stats)
                    
        return True
    
    def save_config(self):
        config_path = os.path.join(BASE_DIR, "config.json")
        try:
            with open(config_path, 'w') as f:
                json.dump(self.config, f, indent=4)
            print("Wallpaper: Config saved.")
        except Exception as e:
            print(f"Wallpaper: Error saving config: {e}")

    def setup_monitor(self, mon_data):
        engine = MintpaperEngine(mon_data)
        self.engines.append(engine)

        # Get the desired plugin (fallback to error)
        plugin_to_use = mon_data.get('plugin')
        plugin_class = MintpaperPlugin.registered_plugins.get(plugin_to_use, NoPlugin)

        engine.set_plugin(plugin_class)

        # Force the window to "Realize" so it gets a GdkWindow handle
        engine.window.show_all()

        # Schedule the lowering with a safety check
        # We use a single 2000ms delay because 500ms happens before nemo fully initializes
        GLib.timeout_add(2000, self.force_lower_engine, engine)


    def force_lower_engine(self, engine):
        """Safely pushes the wallpaper window behind desktop icons."""
        if not hasattr(engine, 'window') or engine.window is None:
            return False
            
        # Ensure the widget is mapped to the screen and has a valid window handle
        if engine.window.get_realized() and engine.window.get_window():
            # Apply wallpaper behaviors
            engine.window.set_keep_below(True)
            engine.window.get_window().lower()

            #engine.window.get_window().set_type_hint(Gdk.WindowTypeHint.DESKTOP) Turn this on if icons do not appear above wallpaper upon startup
            return False # Successfully lowered, stop the timeout
            
        # If not realized yet, return True to let GLib try again in 500ms
        return True

    def reload_engines(self):
        print("Wallpapery: Reloading engines...")
        for engine in self.engines:
            engine.destroy()
        self.engines = []
        
        # Re-run the setup loop with updated config
        for mon_data in self.config["monitors"]:
            self.setup_monitor(mon_data)
        
        self.audio_ctrl.engines = self.engines
        self.audio_ctrl.start()

    def update_loop(self):
        # Skip if no engines exist yet
        if not self.engines:
            return True

        for engine in self.engines:
            try:
                engine.update()
            except Exception as e:
                # Just skip this specific engine instead of crashing the whole loop
                continue

        # This MUST run even if the JS calls above fail
        try:
            if hasattr(self, 'audio_ctrl'):
                self.audio_ctrl.update()
        except Exception as e:
            print(f"Wallpapery: Audio controller logic error: {e}")
            
        return True

if __name__ == "__main__":
    GLib.set_prgname("mintpaper-engine")
    GLib.set_application_name("Mintpaper Engine")

    Gtk.Window.set_default_icon_name("applications-graphics")

    _instance_lock = ensure_single_instance()
    app = WallpaperyApp()
    print("Wallpapery: Active. Press Ctrl+C to exit.")
    Gtk.main()
