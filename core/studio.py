import json
import sys
from pathlib import Path
import pygame

def resource_path(relative):
    base=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent.parent))
    return str(base/relative)

class SettingsStore:
    def __init__(self,path=None):
        default=Path(sys.executable).resolve().parent/"settings.json" if getattr(sys,"frozen",False) else Path("settings.json")
        self.path=Path(path) if path else default;self.values={"scene":"MasterShowcase","director":False,"lyrics":False,"theme":"CYBERPUNK","fullscreen":False,"clean_export":True,"duration":"12s","quality":"1080p","export_fps":60,"fit_mode":"Fit","audio_source":"Sistem Sesi","watermark":True,"image_zoom":1.0};self.load()
    def load(self):
        try:
            data=json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(data,dict):
                for key in self.values:
                    if key in data:self.values[key]=data[key]
        except (OSError,ValueError,TypeError):pass
        return dict(self.values)
    def save(self):
        self.path.parent.mkdir(parents=True,exist_ok=True);self.path.write_text(json.dumps(self.values,ensure_ascii=False,indent=2),encoding="utf-8");return self.path

class StudioMenu:
    ITEMS=("Görsel / Preset Seç","Sahne Değiştir (ASCII Eye dahil)","Otomatik Yönetmen (M)","Kinetik Şarkı Sözleri (L)","Wallpaper Engine Paketi (F10)","MP4 Kaydet (F12)","Ayarı JSON Paylaş (S)","Temiz Kayıt: Açık / Kapalı","Süre: 12s / 20s / 30s / 60s / Manuel","Kalite: 720p / 1080p / 2K / 4K","FPS: 30 / 60","Görsel: Fill / Fit","Ses: Sistem / Mikrofon / Oto-Ritim","Engine by Phlox: Açık / Kapalı")
    def __init__(self):
        self.open=False;self.rect=pygame.Rect(12,90,410,610);self.row_height=40;self.font=None
    def toggle(self):self.open=not self.open;return self.open
    def draw(self,surface):
        if not self.open:return
        panel=pygame.Surface(self.rect.size,pygame.SRCALPHA);panel.fill((5,10,24,220));pygame.draw.rect(panel,(40,180,200,220),panel.get_rect(),1,border_radius=8);surface.blit(panel,self.rect)
        if self.font is None:self.font=pygame.font.Font(None,20)
        surface.blit(self.font.render("PHLOX VISUAL STUDIO",True,(225,255,250)),(self.rect.x+12,self.rect.y+5))
        for i,label in enumerate(self.ITEMS):
            y=self.rect.y+34+i*self.row_height;surface.blit(self.font.render(label,True,(160,235,240)),(self.rect.x+12,y+4));pygame.draw.line(surface,(35,75,95),(self.rect.x+10,y+31),(self.rect.right-10,y+31),1)
    def hit_test(self,pos):
        if not self.open or not self.rect.collidepoint(pos):return None
        index=(pos[1]-self.rect.y-34)//self.row_height
        return int(index) if 0<=index<len(self.ITEMS) else None
