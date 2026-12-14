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
        self.path=Path(path) if path else default
        self.values={"scene":"MasterShowcase","director":False,"lyrics":False,"theme":"CYBERPUNK","fullscreen":False,"clean_export":True,"duration":"12s","quality":"1080p","export_fps":60,"fit_mode":"Fit","audio_source":"Sistem Sesi","watermark":True,"image_zoom":1.0,"atmosphere":"Kapalı","effects":{"VHS Glitch":False,"CRT Çizgileri":True,"Bayer Dithering":False,"Ping-Pong Tünel":False,"GPU Shader":True,"ASCII Modu":False,"Otomatik Yönetmen":False,"Kinetik Şarkı Sözleri":False,"Engine by Phlox Filigranı":True}}
        self.load()
    def load(self):
        try:
            data=json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(data,dict):
                self.values.update(data)
                raw_effects=self.values.get("effects")
                effects=dict(raw_effects) if isinstance(raw_effects,dict) else {}
                if isinstance(data.get("effects"),dict):
                    effects.update(data["effects"])
                else:
                    effects["Otomatik Yönetmen"]=bool(self.values.get("director",False))
                    effects["Kinetik Şarkı Sözleri"]=bool(self.values.get("lyrics",False))
                    effects["Engine by Phlox Filigranı"]=bool(self.values.get("watermark",True))
                self.values["effects"]=effects
        except (OSError,ValueError,TypeError):pass
        return dict(self.values)
    def save(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.path.write_text(json.dumps(self.values,ensure_ascii=False,indent=2),encoding="utf-8")
        return self.path

class StudioMenu:
    SCENES=("Master Showcase","Contour Reveal","Fraktal Doğa","ASCII Eye")
    ATMOSPHERES=("Kapalı","Loş Kar","Siberpunk Yağmur","Matrix Yağmuru","Ateş Kıvılcımları","Kozmik Yıldızlar")
    EFFECTS=("VHS Glitch","CRT Çizgileri","Bayer Dithering","Ping-Pong Tünel","GPU Shader","ASCII Modu","Otomatik Yönetmen","Kinetik Şarkı Sözleri","Engine by Phlox Filigranı")
    ACTIONS=("Görsel / Preset Seç","Temiz Kayıt: Açık / Kapalı","Süre / Kalite / FPS","MP4 Kaydet","Wallpaper Engine Paketi Üret")
    def __init__(self):
        self.open=False
        self.rect=pygame.Rect(12,12,340,600)
        self.row_height=31
        self.scroll=0
        self.font=None
        self.small=None
        self.rows=[]
    def toggle(self):
        self.open=not self.open
        return self.open
    def _build_rows(self,settings,plugins):
        rows=[("header","SAHNELER")]
        rows.extend(("scene",i,name) for i,name in enumerate(self.SCENES))
        rows.append(("atmosphere", "Atmosfer: "+str(settings.get("atmosphere","Kapalı"))))
        rows.append(("header","EFEKTLER"))
        effects=settings.get("effects",{})
        rows.extend(("effect",name,bool(effects.get(name,False))) for name in self.EFFECTS)
        rows.append(("header","EKLENTİLER"))
        rows.extend(("plugin",plugin_id,name,bool(enabled)) for plugin_id,name,enabled in plugins)
        rows.append(("header","KAYIT VE DOSYALAR"))
        rows.extend((("action",0,self.ACTIONS[0]),))
        rows.append(("action",1,"Temiz Kayıt: "+("AÇIK" if settings.get("clean_export",True) else "KAPALI")))
        rows.append(("action",2,f"Süre / Kalite / FPS: {settings.get('duration','12s')} / {settings.get('quality','1080p')} / {settings.get('export_fps',60)}"))
        rows.append(("action",3,self.ACTIONS[3]))
        rows.append(("action",4,self.ACTIONS[4]))
        return rows
    def draw(self,surface,settings=None,plugins=None):
        if not self.open:return
        settings=settings or {}
        plugins=plugins or []
        self.rect.height=min(surface.get_height()-24,760)
        self.rect.x=12
        self.rect.y=12
        panel=pygame.Surface(self.rect.size,pygame.SRCALPHA)
        panel.fill((5,10,24,238))
        pygame.draw.rect(panel,(35,180,205,235),panel.get_rect(),1,border_radius=10)
        surface.blit(panel,self.rect)
        if self.font is None:self.font=pygame.font.Font(None,22)
        if self.small is None:self.small=pygame.font.Font(None,19)
        surface.blit(self.font.render("PHLOX CONTROL DECK",True,(225,255,250)),(self.rect.x+14,self.rect.y+10))
        self.rows=self._build_rows(settings,plugins)
        clip=pygame.Rect(self.rect.x+8,self.rect.y+42,self.rect.width-16,self.rect.height-50)
        old_clip=surface.get_clip()
        surface.set_clip(clip)
        y=clip.y-self.scroll
        self.row_rects=[]
        for row in self.rows:
            rect=pygame.Rect(clip.x,y,clip.width,self.row_height)
            self.row_rects.append((rect,row))
            if rect.bottom>=clip.y and rect.top<=clip.bottom:
                if row[0]=="header":
                    pygame.draw.line(surface,(35,100,120),(rect.x,rect.y+24),(rect.right,rect.y+24),1)
                    label=self.small.render(row[1],True,(70,220,225))
                    surface.blit(label,(rect.x+5,rect.y+5))
                elif row[0]=="scene":
                    scene_names=("MasterShowcase","ContourRevealScene","FractalNatureScene","ASCIIEyeScene")
                    active=settings.get("scene","MasterShowcase")==scene_names[row[1]]
                    self._checkbox(surface,rect,row[2],active)
                elif row[0]=="effect":
                    self._checkbox(surface,rect,row[1],row[2])
                elif row[0]=="plugin":
                    self._checkbox(surface,rect,row[2],row[3])
                else:
                    label=row[1] if row[0]!="action" else row[2]
                    surface.blit(self.small.render(label,True,(185,225,235)),(rect.x+8,rect.y+7))
                    if row[0]=="atmosphere":
                        pygame.draw.rect(surface,(25,70,90),rect.inflate(-5,-5),1,border_radius=5)
                    elif row[0]=="action":
                        pygame.draw.rect(surface,(30,90,105),rect.inflate(-5,-5),1,border_radius=5)
            y+=self.row_height
        surface.set_clip(old_clip)
        footer=self.small.render("TAB: kapat  |  Kaydır: paneli gez",True,(105,165,185))
        surface.blit(footer,(self.rect.x+12,self.rect.bottom-20))
    def _checkbox(self,surface,rect,label,checked):
        box=pygame.Rect(rect.x+7,rect.y+7,17,17)
        pygame.draw.rect(surface,(20,55,70),box,border_radius=3)
        pygame.draw.rect(surface,(60,210,220) if checked else (90,125,140),box,1,border_radius=3)
        if checked:
            pygame.draw.line(surface,(110,255,220),(box.x+3,box.y+9),(box.x+7,box.y+13),2)
            pygame.draw.line(surface,(110,255,220),(box.x+7,box.y+13),(box.x+14,box.y+4),2)
        surface.blit(self.small.render(str(label)[:34],True,(195,230,238)),(rect.x+32,rect.y+7))
    def hit_test(self,pos):
        if not self.open or not self.rect.collidepoint(pos):return None
        for rect,row in getattr(self,"row_rects",[]):
            if rect.collidepoint(pos):
                if row[0]=="scene":return ("scene",row[1])
                if row[0]=="effect":return ("effect",row[1])
                if row[0]=="plugin":return ("plugin",row[1])
                if row[0]=="atmosphere":return ("atmosphere",)
                if row[0]=="action":return ("action",row[1])
        return None
    def scroll_by(self,amount):
        if not self.open:return
        content=len(self.rows)*self.row_height
        visible=max(0,self.rect.height-50)
        self.scroll=max(0,min(max(0,content-visible),self.scroll-int(amount)*self.row_height))
