import gi
gi.require_version('Gtk', '3.0')
gi.require_version('PangoCairo', '1.0')
from gi.repository import Gtk, Gdk, Pango, PangoCairo
import os
import subprocess

from plugins import MintpaperPlugin

class MintpaperSettingsControlTypes():
    CHECKBOX = 'CHECKBOX'
    SLIDER = 'SLIDER'
    CHECKBOX_AND_SLIDER = 'CHECKBOX_AND_SLIDER'
    FILE_PATH = 'FILE_PATH'
    DIRECTORY_PATH = 'DIRECTORY_PATH'
    COMBO_BOX = 'COMBO_BOX'
    TEXT_ENTRY = 'TEXT_ENTRY'
    SPIN_BUTTON = 'SPIN_BUTTON'

    @staticmethod
    def get_builders():
        return {
            MintpaperSettingsControlTypes.CHECKBOX: MintpaperSettingsControlTypes.build_checkbox,
            MintpaperSettingsControlTypes.SLIDER: MintpaperSettingsControlTypes.build_slider,
            MintpaperSettingsControlTypes.CHECKBOX_AND_SLIDER: MintpaperSettingsControlTypes.build_checkbox_and_slider,
            MintpaperSettingsControlTypes.FILE_PATH: MintpaperSettingsControlTypes.build_file_path,
            MintpaperSettingsControlTypes.DIRECTORY_PATH: MintpaperSettingsControlTypes.build_directory_path,
            MintpaperSettingsControlTypes.COMBO_BOX: MintpaperSettingsControlTypes.build_combo_box,
            MintpaperSettingsControlTypes.TEXT_ENTRY: MintpaperSettingsControlTypes.build_text_entry,
            MintpaperSettingsControlTypes.SPIN_BUTTON: MintpaperSettingsControlTypes.build_spin_button
        }

    @staticmethod
    def build_checkbox(panel, schema, bound_data):
        hbox = Gtk.Box(spacing=10)

        if schema.get('label') is not None:
            label = Gtk.Label(label=schema.get('label'))
            hbox.pack_start(label, False, False, 0)
        
        bound_property = schema.get('property')
        check = Gtk.CheckButton(**schema.get('settings', {}))
        check.set_active(bound_data.get(bound_property, False))

        def handle_toggle(button):
            bound_data[bound_property] = button.get_active()

        check.connect("toggled", handle_toggle)
        hbox.pack_start(check, False, False, 0)
        
        return hbox

    @staticmethod
    def build_slider(panel, schema, bound_data):
        hbox = Gtk.Box(spacing = 10)

        if schema.get('label') is not None:
            label = Gtk.Label(label=schema.get('label'))
            hbox.pack_start(label, False, False, 0)

        bound_property = schema.get('property')
        adjustment = Gtk.Adjustment(value = bound_data.get(bound_property, 0), **schema.get('settings', {}))
        scale = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, adjustment=adjustment)
        scale.set_digits(0)

        def handle_changed(scale):
            bound_data[bound_property] = scale.get_value()

        scale.connect("value-changed", handle_changed)
        hbox.pack_start(scale, True, True, 0)

        return hbox

    @staticmethod
    def build_checkbox_and_slider(panel, schema, bound_data):
        hbox = Gtk.Box(spacing = 10)

        if schema.get('label') is not None:
            label = Gtk.Label(label=schema.get('label'))
            hbox.pack_start(label, False, False, 0)

        check_bound_property = schema.get('property', [None, None])[0]
        check = Gtk.CheckButton(**schema.get('checkbox_settings', {}))
        check.set_active(bound_data.get(check_bound_property, False))

        slider_bound_property = schema.get('property', [None, None])[1]
        adjustment = Gtk.Adjustment(value = bound_data.get(slider_bound_property, 0), **schema.get('slider_settings', {}))
        scale = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, adjustment=adjustment)
        scale.set_digits(0)
        scale.set_sensitive(not bound_data.get(check_bound_property, False))

        def handle_toggle(button):
            bound_data[check_bound_property] = button.get_active()
            scale.set_sensitive(not button.get_active())

        check.connect("toggled", handle_toggle)

        def handle_slider_changed(scale):
            bound_data[slider_bound_property] = scale.get_value()

        scale.connect("value-changed", handle_slider_changed)

        hbox.pack_start(check, False, False, 0)
        hbox.pack_start(scale, True, True, 0)

        return hbox

    @staticmethod
    def build_file_path(panel, schema, bound_data):
        hbox = Gtk.Box(spacing = 10)

        if schema.get('label') is not None:
            label = Gtk.Label(label=schema.get('label'))
            hbox.pack_start(label, False, False, 0)

        bound_property = schema.get('property')

        entry = Gtk.Entry()
        entry.set_text(bound_data.get(bound_property, ''))
        entry.set_editable(False)

        browse_btn = Gtk.Button(label="File")
        def handle_browse(button):
            dialog = Gtk.FileChooserDialog(title="Select File", parent=panel, action=Gtk.FileChooserAction.OPEN)
            dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
            if dialog.run() == Gtk.ResponseType.OK:
                bound_data[bound_property] = dialog.get_filename()
                entry.set_text(dialog.get_filename())
            dialog.destroy()

        browse_btn.connect("clicked", handle_browse)
        
        hbox.pack_start(entry, True, True, 0)
        hbox.pack_start(browse_btn, False, False, 0)

        return hbox

    @staticmethod
    def build_directory_path(panel, schema, bound_data):
        hbox = Gtk.Box(spacing = 10)

        if schema.get('label') is not None:
            label = Gtk.Label(label=schema.get('label'))
            hbox.pack_start(label, False, False, 0)

        bound_property = schema.get('property')
        
        entry = Gtk.Entry()
        entry.set_text(bound_data.get(bound_property, ''))
        entry.set_editable(False)

        browse_btn = Gtk.Button(label="Folder")
        def handle_browse(button):
            dialog = Gtk.FileChooserDialog(title="Select Folder", parent=panel, action=Gtk.FileChooserAction.SELECT_FOLDER)
            dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
            if dialog.run() == Gtk.ResponseType.OK:
                bound_data[bound_property] = dialog.get_filename()
                entry.set_text(dialog.get_filename())
            dialog.destroy()

        browse_btn.connect("clicked", handle_browse)
        
        hbox.pack_start(entry, True, True, 0)
        hbox.pack_start(browse_btn, False, False, 0)

        return hbox

    @staticmethod
    def build_combo_box(panel, schema, bound_data):
        hbox = Gtk.Box(spacing = 10)

        if schema.get('label') is not None:
            label = Gtk.Label(label=schema.get('label'))
            hbox.pack_start(label, False, False, 0)

        bound_property = schema.get('property')
        options = schema.get('options', [])

        combo = Gtk.ComboBoxText()
        for i in options:
            combo.append_text(i[0])
        
        current_value = bound_data.get('property')
        current_idx = -1
        if current_value is not None:
            current_idx = next((i for i, item in enumerate(options) if item[1] == current_value), -1)
        combo.set_active(current_idx)

        def handle_changed(widget):
            widget_idx = widget.get_active()
            if widget_idx >= 0:
                bound_data[bound_property] = options[widget_idx][1]

        combo.connect("changed", handle_changed)

        return hbox

    @staticmethod
    def build_text_entry(panel, schema, bound_data):
        hbox = Gtk.Box(spacing = 10)

        if schema.get('label') is not None:
            label = Gtk.Label(label=schema.get('label'))
            hbox.pack_start(label, False, False, 0)

        bound_property = schema.get('property')
        
        entry = Gtk.Entry()
        entry.set_text(bound_data.get(bound_property, ''))

        def handle_editing_done(entry):
            bound_data[bound_property] = entry.get_text()

        entry.connect("editing-done", handle_editing_done)

        hbox.pack_start(entry, False, False, 0)

        return hbox

    @staticmethod
    def build_spin_button(panel, schema, bound_data):
        hbox = Gtk.Box(spacing = 10)

        if schema.get('label') is not None:
            label = Gtk.Label(label=schema.get('label'))
            hbox.pack_start(label, False, False, 0)

        bound_property = schema.get('property')

        adjustment = Gtk.Adjustment(**schema.get('settings', {}))
        spin = Gtk.SpinButton(adjustment=adjustment, climb_rate=1.0, digits=0)
        spin.set_numeric(True)
        spin.set_update_policy(Gtk.SpinButtonUpdatePolicy.IF_VALID)

        def handle_changed(button):
            bound_data[bound_property] = spin.get_value_as_int()

        spin.connect("value-changed", handle_changed)

        hbox.pack_start(spin, False, False, 0)

        return hbox

class MintpaperControlPanel(Gtk.Window):
    def __init__(self, app_instance):
        super().__init__(title="Mintpaper Control Panel")
        self.app = app_instance
        self.set_border_width(15)
        self.set_default_size(500, 700)
        self.set_resizable(False)

        # Selected Monitor ID (defaults to Primary)
        self.selected_monitor = None
        self.selected_plugin = None
        self.selected_plugin_class = None
        self.selected_plugin_settings = None
        self.set_selected_monitor(next((m for m in self.app.config['monitors'] if m['isPrimary'])))

        main_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=15)
        self.add(main_vbox)

        # --- 1. THE MONITOR MAP ---
        main_vbox.pack_start(Gtk.Label(label="<b>Monitor Layout</b> (Click to select)", use_markup=True, xalign=0), False, False, 0)
        
        self.map_area = Gtk.DrawingArea()
        self.map_area.set_size_request(-1, 200)
        self.map_area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.map_area.connect("draw", self.on_draw_map)
        self.map_area.connect("button-press-event", self.on_map_clicked)
        main_vbox.pack_start(self.map_area, False, False, 0)

        main_vbox.pack_start(Gtk.Separator(), False, False, 5)

        # --- 2. SETTINGS AREA ---
        self.settings_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        main_vbox.pack_start(self.settings_vbox, True, True, 0)
        
        self.refresh_settings_ui()

        # --- 3. APPLY BUTTON ---
        btn_box = Gtk.ButtonBox(orientation=Gtk.Orientation.HORIZONTAL)
        btn_box.set_layout(Gtk.ButtonBoxStyle.END)
        apply_btn = Gtk.Button(label="Apply Changes")
        apply_btn.connect("clicked", self.on_apply)
        btn_box.add(apply_btn)
        main_vbox.pack_end(btn_box, False, False, 0)

        self.show_all()

        self.connect("delete-event", self.on_hide_window)

    def on_hide_window(self, widget, event):
        self.hide()
        return True

    def set_selected_monitor(self, mon):
        self.selected_monitor = mon
        if mon is not None:
            self.set_selected_plugin(mon.get('current_plugin'))
        else:
            self.set_selected_plugin(None)
            print("ERROR: Control panel trying to set selected monitor to None")

    def set_selected_plugin(self, plugin):
        self.selected_plugin = plugin
        self.selected_plugin_class = MintpaperPlugin.registered_plugins.get(plugin)

        if self.selected_plugin_class is not None:
            self.selected_plugin_settings = self.selected_plugin_class.build_settings_dict(self.selected_monitor)
        else:
            self.selected_plugin_settings = None

    def get_map_metrics(self, widget):
        """Calculates scaling for drawing and hit-detection."""
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        monitors = self.app.config.get('monitors', [])

        if not monitors:
            return 0, 0, 1, 0, 0
        
        try:
            min_x = min(m['geometry']['x'] for m in monitors)
            max_x = max(m['geometry']['x'] + m['geometry']['w'] for m in monitors)
            min_y = min(m['geometry']['y'] for m in monitors)
            max_y = max(m['geometry']['y'] + m['geometry']['h'] for m in monitors)
        except (KeyError, ValueError):
            return 0, 0, 1, 0, 0

        total_w = max_x - min_x
        total_h = max_y - min_y

        padding = 30
        scale = min((width - padding*2) / total_w, (height - padding*2) / total_h)
        off_x = (width - total_w * scale) / 2
        off_y = (height - total_h * scale) / 2

        return min_x, min_y, scale, off_x, off_y

    def refresh_settings_ui(self):
        """Rebuilds UI for the selected monitor."""
        for child in self.settings_vbox.get_children():
            self.settings_vbox.remove(child)

        mon = self.selected_monitor
        if not mon:
            return
        
        title = f"Settings for Monitor {mon['id']}: {mon['name']}"
        if mon['isPrimary']: title += " ★"
        self.settings_vbox.pack_start(Gtk.Label(label=f"<b>{title}</b>", use_markup=True, xalign=0), False, False, 0)

        # --- PERFORMANCE ---
        self.perf_check = Gtk.CheckButton(label="Performance Mode (Auto-Pause when covered)")
        self.perf_check.set_active(mon.get("performance_mode", True))
        self.perf_check.connect("toggled", self.on_performance_toggle_changed)
        self.settings_vbox.pack_start(self.perf_check, False, False, 0)

        # --- PLUGIN SELECTION ---
        current_plugin = self.selected_plugin
        plugin_store = Gtk.ListStore(str, str)
        plugin_items = []
        for id, cls in MintpaperPlugin.registered_plugins.items():
            plugin_info = cls.get_plugin_info()
            if not plugin_info.get('internal_use', False):
                plugin_items.append([plugin_info.get('display_name', id), id])
        plugin_items.sort(key=lambda x: x[0].casefold())
        for x in plugin_items:
            plugin_store.append(x)
        current_plugin_idx = next((i for i, item in enumerate(plugin_items) if item[1] == current_plugin), -1)

        plugin_combo = Gtk.ComboBox.new_with_model(plugin_store)
        plugin_combo.set_entry_text_column(0)
        plugin_combo.connect("changed", self.on_plugin_combo_changed)
        renderer_text = Gtk.CellRendererText()
        plugin_combo.pack_start(renderer_text, True)
        plugin_combo.add_attribute(renderer_text, "text", 0)
        plugin_combo.set_active(current_plugin_idx)
        
        self.settings_vbox.pack_start(plugin_combo, False, False, 0)

        # --- PLUGIN SETTINGS FRAME ---
        
        plugin_settings_frame = Gtk.Frame()
        self.settings_vbox.pack_start(plugin_settings_frame, True, True, 0)

        plugin_settings_scroll = Gtk.ScrolledWindow()
        plugin_settings_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        plugin_settings_frame.add(plugin_settings_scroll)

        self.plugin_settings_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        plugin_settings_scroll.add(self.plugin_settings_vbox)

        self.refresh_plugin_settings_ui()

        self.show_all()

    def refresh_plugin_settings_ui(self):
        for child in self.plugin_settings_vbox.get_children():
            self.plugin_settings_vbox.remove(child)

        if self.selected_plugin_class is None:
            return

        builders = MintpaperSettingsControlTypes.get_builders()

        schemas = self.selected_plugin_class.get_plugin_settings_info()
        categories = {}
        uncategorized = []
        for s in schemas:
            c = s.get('category')
            if c is not None:
                categories.setdefault(c, []).append(s)
            else:
                uncategorized.append(s)

        sorted_categories = sorted(categories.items())

        for c, slist in sorted_categories:
            self.plugin_settings_vbox.pack_start(Gtk.Label(label=f"<b>{c}</b>", use_markup=True, xalign=0), False, False, 0)
            for s in slist:
                control_type = s.get('control_type')
                if control_type in builders:
                    hbox = builders[control_type](self, s, self.selected_plugin_settings)
                    self.plugin_settings_vbox.pack_start(hbox, True, True, 0)

        for s in uncategorized:
            control_type = s.get('control_type')
            if control_type in builders:
                hbox = builders[control_type](self, s, self.selected_plugin_settings)
                self.plugin_settings_vbox.pack_start(hbox, True, True, 0)

        self.show_all()

    def on_draw_map(self, widget, cr):
        if not self.app.engines or len(self.app.engines) == 0:
            return False
        
        if not self.app.engines[0].window.get_realized():
            GLib.timeout_add(200, widget.queue_draw)
            return False
        
        min_x, min_y, scale, off_x, off_y = self.get_map_metrics(widget)
        
        for m in self.app.config['monitors']:
            geo = m['geometry']
            x, y = off_x + (geo['x'] - min_x) * scale, off_y + (geo['y'] - min_y) * scale
            w, h = geo['w'] * scale, geo['h'] * scale

            if m == self.selected_monitor:
                cr.set_source_rgb(0.22, 0.87, 0.76)
                cr.set_line_width(3)
                cr.rectangle(x-3, y-3, w+6, h+6)
                cr.stroke()

            cr.set_source_rgb(0.12, 0.12, 0.12)
            cr.rectangle(x, y, w, h)
            cr.fill_preserve()
            cr.set_source_rgb(0.4, 0.4, 0.4)
            cr.set_line_width(1)
            cr.stroke()

            layout = PangoCairo.create_layout(cr)
            if m['isPrimary']:
                cr.set_source_rgb(1, 0.8, 0)
                layout.set_markup("<span size='large'>★</span>")
                sw, sh = layout.get_pixel_size()
                cr.move_to(x + (w/2) - (sw/2), y + (h/2) - (sh/2))
                PangoCairo.show_layout(cr, layout)

            cr.set_source_rgb(0.7, 0.7, 0.7)
            layout.set_text(f"ID: {m['id']}")
            cr.move_to(x + 5, y + 5)
            PangoCairo.show_layout(cr, layout)

    def on_map_clicked(self, widget, event):
        mx, my, scale, ox, oy = self.get_map_metrics(widget)
        for m in self.app.config['monitors']:
            g = m['geometry']
            x, y = ox + (g['x'] - mx) * scale, oy + (g['y'] - my) * scale
            w, h = g['w'] * scale, g['h'] * scale
            if x <= event.x <= x + w and y <= event.y <= y + h:
                if m is not self.selected_monitor:
                    self.set_selected_monitor(m)
                    self.refresh_settings_ui()
                    self.map_area.queue_draw()
                return True
        return True

    def on_performance_toggle_changed(self, checkbox):
        self.selected_monitor["performance_mode"] = checkbox.get_active()

    def on_plugin_combo_changed(self, combo):
        tree_iter = combo.get_active_iter()
        if tree_iter is not None:
            model = combo.get_model()
            new_plugin = model[tree_iter][1]

            if self.selected_plugin != new_plugin:
                self.set_selected_plugin(new_plugin)
                self.refresh_plugin_settings_ui()

    def on_apply(self, btn):
        if not self.selected_monitor:
            return

        if self.selected_plugin is not None:
            self.selected_monitor["current_plugin"] = self.selected_plugin
            self.selected_monitor["plugin_settings"][self.selected_plugin] = self.selected_plugin_settings

        self.app.save_config()
        self.app.reload_engines()
