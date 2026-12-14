import json
import re
import sys
import time
import uuid
from pathlib import Path

import pygame


class GalleryVault:
    def __init__(self, root=None, thumbnail_size=(320, 180)):
        if root is None:
            base = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
            root = base / "vault"
        self.root = Path(root)
        self.thumbnail_size = tuple(map(int, thumbnail_size))
        self._thumbnail_cache = {}
        self.root.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _slug(value):
        value = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(value).strip()).strip("-").lower()
        return value[:36] or "scene"

    def list_entries(self):
        self.root.mkdir(parents=True, exist_ok=True)
        entries = []
        for folder in self.root.iterdir():
            if not folder.is_dir():
                continue
            metadata_path = folder / "scene.json"
            if not metadata_path.is_file():
                continue
            try:
                data = json.loads(metadata_path.read_text(encoding="utf-8"))
                if isinstance(data, dict) and (folder / "thumb.png").is_file():
                    data["id"] = folder.name
                    data["folder"] = str(folder)
                    entries.append(data)
            except (OSError, ValueError, TypeError):
                continue
        return sorted(entries, key=lambda item: item.get("saved_at", ""), reverse=True)

    def snapshot(self):
        result = []
        for entry in self.list_entries():
            item = dict(entry)
            item["thumbnail"] = self.thumbnail(item)
            result.append(item)
        return result

    def thumbnail(self, entry):
        key = entry.get("id")
        if key in self._thumbnail_cache:
            return self._thumbnail_cache[key]
        path = Path(entry.get("folder", self.root / str(key))) / "thumb.png"
        try:
            surface = pygame.image.load(str(path))
            if pygame.display.get_surface() is not None:
                surface = surface.convert_alpha()
            self._thumbnail_cache[key] = surface
            return surface
        except (OSError, pygame.error):
            return None

    def save(self, scene, surface, settings, name=None):
        self.root.mkdir(parents=True, exist_ok=True)
        scene_name = type(scene).__name__ if scene is not None else "UnknownScene"
        label = str(name or scene_name.replace("Scene", "")).strip()[:64] or scene_name
        stamp = time.strftime("%Y%m%d-%H%M%S")
        entry_id = f"{stamp}-{self._slug(label)}-{uuid.uuid4().hex[:6]}"
        folder = self.root / entry_id
        folder.mkdir(parents=True, exist_ok=False)
        try:
            scale=min(self.thumbnail_size[0]/surface.get_width(),self.thumbnail_size[1]/surface.get_height())
            size=(max(1,int(surface.get_width()*scale)),max(1,int(surface.get_height()*scale)))
            thumb=pygame.transform.smoothscale(surface,size)
            pygame.image.save(thumb,str(folder/"thumb.png"))
            media_loader = getattr(scene, "media_loader", None)
            image_path = getattr(media_loader, "source_path", None)
            payload = {
                "name": label,
                "scene": scene_name,
                "theme": settings.get("theme", "CYBERPUNK"),
                "atmosphere": settings.get("atmosphere", "Kapalı"),
                "effects": dict(settings.get("effects", {})),
                "settings": json.loads(json.dumps(settings, ensure_ascii=False)),
                "seed": getattr(scene, "seed", None),
                "image_path": image_path,
                "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "version": 1
            }
            temporary = folder / "scene.tmp"
            temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            temporary.replace(folder / "scene.json")
            self._thumbnail_cache.pop(entry_id, None)
            return next(item for item in self.list_entries() if item["id"] == entry_id)
        except Exception:
            for path in folder.glob("*"):
                try:
                    path.unlink()
                except OSError:
                    pass
            try:
                folder.rmdir()
            except OSError:
                pass
            raise

    def load(self, entry_id):
        folder = (self.root / str(entry_id)).resolve()
        if folder.parent != self.root.resolve() or not folder.is_dir():
            raise FileNotFoundError("Gallery entry not found")
        path = folder / "scene.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Gallery entry must be a JSON object")
        data["id"] = folder.name
        data["folder"] = str(folder)
        return data

    def delete(self, entry_id):
        folder = (self.root / str(entry_id)).resolve()
        root = self.root.resolve()
        if folder.parent != root or not folder.is_dir():
            return False
        for path in folder.iterdir():
            if path.is_file():
                path.unlink()
        folder.rmdir()
        self._thumbnail_cache.pop(str(entry_id), None)
        return True
