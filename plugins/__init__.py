from abc import ABC, abstractmethod
from pathlib import Path
from importlib import util

class MintpaperPlugin(ABC):
    registered_plugins = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        name = cls.__name__
        if name not in MintpaperPlugin.registered_plugins:
            MintpaperPlugin.registered_plugins[name] = cls

    @staticmethod
    @abstractmethod
    def get_plugin_info():
        return {}

    @staticmethod
    @abstractmethod
    def get_plugin_settings_info():
        return []

    @classmethod
    def build_settings_dict(cls, monitor):
        settings_info = cls.get_plugin_settings_info()
        class_id = cls.__name__
        plugin_settings = monitor.setdefault('plugin_settings', {}).get(class_id)
        if plugin_settings is None:
            plugin_settings = {}

        settings_dict = {}
        for info in settings_info:
            properties = []
            if type(info.get('property')) is list:
                properties = zip(info.get('property'), info.get('default', [0] * len(info.get('property'))))
            elif info.get('property') is not None:
                properties = [(info.get('property'), info.get('default', 0))]

            for prop in properties:
                settings_dict[prop[0]] = plugin_settings.get(prop[0], prop[1])

        return settings_dict

    def __init__(self, engine, settings):
        self.engine = engine # The MintpaperEngine instance running us
        self.settings = settings # A dict containing our current settings values
        self.event_handlers = {} # A dict containing our event handlers

    def setup(self):
        return True

    def update(self):
        pass

    def teardown(self):
        for child in self.engine.container.get_children():
            self.container.remove(child)

    def handle_event(self, event, data):
        if event in self.event_handlers:
            event_handlers[event](data)

class NoPlugin(MintpaperPlugin):
    @staticmethod
    def get_plugin_info():
        return {
            'display_name': 'NoPlugin',
            'description': 'Fallback in case there is no valid plugin selected',
            'internal_use': True
        }

    @staticmethod
    def get_plugin_settings_info():
        return []

    def __init__(self, engine, settings):
        super().__init__(engine, settings)
    
    def setup(self):
        return True

def load_plugin_folder(folder_path):
    plugin_folder_path = Path(folder_path)

    if not plugin_folder_path.is_dir():
        return

    potential_plugins_paths = plugin_folder_path.glob('*.py')
    for p in potential_plugins_paths:
        if p.name.startswith('.') or p.name.startswith('__'):
            continue

        try:
            spec = util.spec_from_file_location(p.name, p)
            module = util.module_from_spec(spec)
            spec.loader.exec_module(module)
        except Exception as e:
            print(f"Plugin Loader exception on {p.as_posix()}: {e}")
