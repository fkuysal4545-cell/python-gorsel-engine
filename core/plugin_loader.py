import importlib.util
import os
import sys
import traceback
from pathlib import Path

class PluginManager:
    def __init__(self,engine,directory=None):
        self.engine=engine
        if directory is None:
            if getattr(sys,"frozen",False):
                directory=Path(sys.executable).resolve().parent/"plugins"
            else:
                directory=Path(__file__).resolve().parent.parent/"plugins"
        self.directory=Path(directory)
        self.plugins={}
        self.errors={}
        self.directory.mkdir(parents=True,exist_ok=True)
        self.scan()
    def scan(self):
        self.directory.mkdir(parents=True,exist_ok=True)
        for path in sorted(self.directory.glob("*.py")):
            if path.name.startswith("_"):continue
            plugin_id=path.stem
            if plugin_id in self.plugins:continue
            try:
                spec=importlib.util.spec_from_file_location("phlox_plugin_"+plugin_id,path)
                if spec is None or spec.loader is None:raise ImportError("Plugin module spec could not be created")
                module=importlib.util.module_from_spec(spec)
                sys.modules[spec.name]=module
                spec.loader.exec_module(module)
                factory=getattr(module,"create_plugin",None)
                plugin=factory(self.engine) if callable(factory) else getattr(module,"Plugin")(self.engine)
                if not callable(getattr(plugin,"draw",None)):raise TypeError("Plugin must provide draw(surface)")
                if not callable(getattr(plugin,"update",None)):raise TypeError("Plugin must provide update(dt)")
                plugin.enabled=bool(getattr(plugin,"enabled",False))
                plugin.plugin_id=plugin_id
                plugin.name=str(getattr(plugin,"name",plugin_id))
                self.plugins[plugin_id]=plugin
                self.errors.pop(plugin_id,None)
            except Exception as exc:
                self.errors[plugin_id]=f"{type(exc).__name__}: {exc}"
        return self.snapshot()
    def snapshot(self):
        return [(key,str(getattr(value,"name",key)),bool(getattr(value,"enabled",False))) for key,value in self.plugins.items()]
    def set_enabled(self,plugin_id,enabled):
        plugin=self.plugins.get(plugin_id)
        if plugin is None:return False
        plugin.enabled=bool(enabled)
        callback=getattr(plugin,"on_enable" if enabled else "on_disable",None)
        if callable(callback):callback()
        return True
    def update(self,dt):
        for plugin in tuple(self.plugins.values()):
            if plugin.enabled:
                try:plugin.update(dt)
                except Exception as exc:self.errors[plugin.plugin_id]=f"{type(exc).__name__}: {exc}";plugin.enabled=False
    def draw(self,surface):
        for plugin in tuple(self.plugins.values()):
            if plugin.enabled:
                try:plugin.draw(surface)
                except Exception as exc:self.errors[plugin.plugin_id]=f"{type(exc).__name__}: {exc}";plugin.enabled=False
