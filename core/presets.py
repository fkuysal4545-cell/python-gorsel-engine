import json
from pathlib import Path
from core.studio import resource_path

DEFAULTS={"name":"Custom Preset","background_image":"","palette":"CYBERPUNK","snow_density":0.35,"rain_density":0.0,"glitch_strength":0.25,"effects":{"ascii":False,"snow":True,"post":True,"vhs":False,"dither":False}}
ALLOWED=set(DEFAULTS)

class PresetManager:
    def __init__(self,directory="presets"):
        self.directory=Path(directory);self.directory.mkdir(parents=True,exist_ok=True);self.bundled_directory=Path(resource_path('presets'));self.current=dict(DEFAULTS)
    def validate(self,data):
        if not isinstance(data,dict):raise ValueError("Preset JSON must be an object")
        result=dict(DEFAULTS);result.update({k:v for k,v in data.items() if k in ALLOWED})
        for key in ("snow_density","rain_density","glitch_strength"):
            value=float(result[key])
            if not 0<=value<=1:raise ValueError(f"{key} must be between 0 and 1")
            result[key]=value
        if not isinstance(result["effects"],dict):raise ValueError("effects must be an object")
        result["effects"]={k:bool(v) for k,v in result["effects"].items() if k in DEFAULTS["effects"]}
        result["palette"]=str(result["palette"])[:40];result["name"]=str(result["name"])[:80];result["background_image"]=str(result["background_image"])[:500]
        return result
    def load(self,path):
        source=Path(path)
        if source.suffix.lower()!=".json":raise ValueError("Only .json presets are supported")
        if not source.is_file() and (self.bundled_directory/source.name).is_file():source=self.bundled_directory/source.name
        self.current=self.validate(json.loads(source.read_text(encoding="utf-8")));return dict(self.current)
    def available(self):
        found={p.name:p for folder in (self.bundled_directory,self.directory) if folder.is_dir() for p in folder.glob('*.json')}
        return sorted(found.values(),key=lambda item:item.name.lower())
    def save(self,path=None):
        if path is None:path=self.directory/(self.current["name"].replace(" ","_")+".json")
        target=Path(path);target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(self.current,ensure_ascii=False,indent=2),encoding="utf-8");return target
    def apply(self,data):
        self.current=self.validate(data);return dict(self.current)
