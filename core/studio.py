import json
import os
import sys
from pathlib import Path
import pygame


def resource_path(relative):
    base=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent.parent))
    return str(base/relative)


def load_tr_font(size,bold=False):
    paths=[
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for path in paths:
        if os.path.exists(path):
            try:return pygame.font.Font(path,size)
            except pygame.error:pass
    return pygame.font.SysFont("segoeui",size,bold=bold)


class SettingsStore:
    DEFAULTS={
        "scene":"ClownfishScene","color_theme":"Orijinal (Temasız)","theme":"ORIGINAL",
        "director":False,"lyrics":False,"fullscreen":False,"clean_export":True,
        "duration":"12s","quality":"1080p","export_fps":60,"export_format":"landscape",
        "fit_mode":"Fit","audio_source":"Sistem Sesi","watermark":True,"image_zoom":1.0,
        "atmosphere":"Kapalı",
        "effects":{
            "Yağmurlu Pencere Camı":False,"Kim Asendorf Pixel Sorting":False,
            "Bas Şok Dalgası":False,"Renkli ASCII":False,"Sinematik VHS":False,
            "Kavisli CRT":False,"Bayer Dithering":False,"Ping-Pong Işık Tüneli":False,
            "Canlı Kod Paneli":False,"GPU Shader":False,"Otomatik Yönetmen":False,
            "Kinetik Şarkı Sözleri":False,"Phlox Filigranı":True
        }
    }
    def __init__(self,path=None):
        default=Path(sys.executable).resolve().parent/"settings.json" if getattr(sys,"frozen",False) else Path("settings.json")
        self.path=Path(path) if path else default
        self.values={k:(dict(v) if isinstance(v,dict) else v) for k,v in self.DEFAULTS.items()}
        self.load()
    def load(self):
        try:
            data=json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(data,dict):
                self.values.update(data)
                effects=dict(self.DEFAULTS["effects"])
                if isinstance(data.get("effects"),dict):
                    effects.update(data["effects"])
                    if "Phlox Filigranı" not in data["effects"] and "watermark" in data:
                        effects["Phlox Filigranı"]=bool(data["watermark"])
                    if "Otomatik Yönetmen" not in data["effects"] and "director" in data:
                        effects["Otomatik Yönetmen"]=bool(data["director"])
                    if "Kinetik Şarkı Sözleri" not in data["effects"] and "lyrics" in data:
                        effects["Kinetik Şarkı Sözleri"]=bool(data["lyrics"])
                else:
                    effects["Otomatik Yönetmen"]=bool(data.get("director",False))
                    effects["Kinetik Şarkı Sözleri"]=bool(data.get("lyrics",False))
                    effects["Phlox Filigranı"]=bool(data.get("watermark",True))
                self.values["effects"]=effects
        except (OSError,ValueError,TypeError):pass
        return dict(self.values)
    def save(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.path.write_text(json.dumps(self.values,ensure_ascii=False,indent=2),encoding="utf-8")
        return self.path


class GlassControlPanel:
    TABS=("Sahneler","Temalar","Efektler","Atmosfer","Kayıt")
    SCENES=("3D Clownfish & Anemone","Crimson Eye","Event Horizon Black Hole","Star Nest Volumetric Nebula","Christmas Cat & Music Box","ASCII Heart — 30 Dil","3D Plush Kitten","Ocean Drive 1986","Two of Us")
    THEMES=("Orijinal (Temasız)","Blade Runner 2049","The Batman Noir","John Wick Neon","Dune (Arrakis)","Matrix Reloaded","Cyberpunk Edgerunners","Oppenheimer IMAX","Sin City Noir","Ghost of Tsushima","Amber CRT","Blood Moon","Vaporwave Sunset","Arctic Frost","Retro GameBoy","Solar Flare","Midnight Synth")
    THEME_KEYS=THEMES
    EFFECTS=("Yağmurlu Pencere Camı","Kim Asendorf Pixel Sorting","Bas Şok Dalgası","Renkli ASCII","Sinematik VHS","Kavisli CRT","Bayer Dithering","Ping-Pong Işık Tüneli","Canlı Kod Paneli","GPU Shader","Otomatik Yönetmen","Kinetik Şarkı Sözleri","Phlox Filigranı")
    ATMOSPHERES=("Kapalı","Derinlik Algılı Sinematik Kar","Gece Yağmuru & Su Sıçraması","Matrix Dijital Kod Yağmuru","Sıcak Köz & Ateş Kıvılcımları","Kozmik Yıldızlar & Meteorlar","Büyülü Ateşböcekleri & Bokeh","Hacimsel Işık Hüzmeleri (God Rays)","Rüzgarda Savrulan Sakura Yaprakları","Şimşekli Fırtına","Yüzen Kül Sisi (Ash)","Tron Siberpunk Izgara")
    DURATIONS=("12s","20s","30s","60s","Manuel")
    QUALITIES=("720p","1080p","2K","4K")
    FORMATS=("Yatay 16:9 PC","Dikey 9:16 Reels-TikTok")
    def __init__(self):
        self.open=False
        self.width=440
        self.rect=pygame.Rect(0,0,440,650)
        self.tab=0
        self.scroll=0
        self.row_height=42
        self.font=load_tr_font(18)
        self.bold=load_tr_font(22,True)
        self.small=load_tr_font(15)
        self.tiny=load_tr_font(12)
        self.rows=[]
        self.row_rects=[]
        self.tab_rects=[]
        self.content_rect=pygame.Rect(0,0,0,0)
    def toggle(self):
        self.open=not self.open
        if self.open:self.scroll=0
        return self.open
    def _build_rows(self,settings,plugins):
        if self.tab==0:
            rows=[("section","SAHNE KÜTÜPHANESİ"),("home","Ana ekrana dön")]
            rows.extend(("scene",i,n) for i,n in enumerate(self.SCENES))
            rows.append(("section","EKLENTİLER"))
            rows.extend(("plugin",pid,n,bool(enabled)) for pid,n,enabled in plugins)
            if not plugins:rows.append(("info","plugins/ klasöründen eklenti ekleyebilirsin"))
        elif self.tab==1:
            rows=[("section","17 SİNEMATİK RENK PROFİLİ")]
            rows.extend(("theme",i,n) for i,n in enumerate(self.THEMES))
        elif self.tab==2:
            rows=[("section","GÖRSEL EFEKTLER")]
            effects=settings.get("effects",{})
            rows.extend(("effect",n,bool(effects.get(n,False))) for n in self.EFFECTS)
        elif self.tab==3:
            rows=[("section","ATMOSFER KATMANI")]
            rows.extend(("atmosphere",n,n==settings.get("atmosphere","Kapalı")) for n in self.ATMOSPHERES)
        else:
            rows=[("section","KAYIT VE DIŞA AKTARIM"),
                ("selector","format","Kadraj",self.FORMATS[1] if settings.get("export_format")=="portrait" else self.FORMATS[0],self.FORMATS),
                ("selector","duration","Süre",settings.get("duration","12s"),self.DURATIONS),
                ("selector","quality","Çözünürlük",settings.get("quality","1080p"),self.QUALITIES),
                ("selector","fps","Kare hızı",str(settings.get("export_fps",60)),("30","60")),
                ("switch","clean_export","Temiz kayıt",bool(settings.get("clean_export",True))),
                ("action","mp4","MP4 kaydını başlat / bitir  ·  F12"),
                ("action","wallpaper","Wallpaper Engine kaydı  ·  F10"),
                ("action","file","Fotoğraf / preset aç")]
        return rows
    def draw(self,surface,settings=None,plugins=None,gallery_entries=None):
        if not self.open:return
        settings=settings or {};plugins=plugins or []
        width=min(self.width,max(260,surface.get_width()-16))
        height=min(max(240,surface.get_height()-24),820)
        self.rect=pygame.Rect(surface.get_width()-width-8,12,width,height)
        panel=pygame.Surface(self.rect.size,pygame.SRCALPHA)
        panel.fill((14,17,26,232))
        pygame.draw.rect(panel,(255,255,255,22),panel.get_rect(),1,border_radius=18)
        pygame.draw.line(panel,(117,224,235,95),(18,2),(width-18,2),1)
        surface.blit(panel,self.rect)
        surface.blit(self.bold.render("PHLOX",True,(241,248,255)),(self.rect.x+18,self.rect.y+14))
        surface.blit(self.tiny.render("GLASS CONTROL PANEL  /  V10.0",True,(128,190,205)),(self.rect.x+112,self.rect.y+22))
        self.tab_rects=[]
        tab_y=self.rect.y+54
        tab_w=(width-24)//len(self.TABS)
        for i,name in enumerate(self.TABS):
            rect=pygame.Rect(self.rect.x+12+i*tab_w,tab_y,tab_w-3,36)
            self.tab_rects.append((rect,i))
            active=i==self.tab
            pygame.draw.rect(surface,(28,112,132,220) if active else (31,43,59,190),rect,border_radius=8)
            pygame.draw.rect(surface,(110,225,238,130) if active else (170,195,210,35),rect,1,border_radius=8)
            label=self.tiny.render(name,True,(245,252,255) if active else (155,178,195))
            surface.blit(label,label.get_rect(center=rect.center))
        clip=pygame.Rect(self.rect.x+12,self.rect.y+101,width-24,height-139)
        self.content_rect=clip
        self.rows=self._build_rows(settings,plugins)
        total=sum(34 if r[0]=="section" else self.row_height for r in self.rows)
        self.scroll=max(0,min(self.scroll,max(0,total-clip.height)))
        self.row_rects=[]
        old=surface.get_clip();surface.set_clip(clip)
        y=clip.y-self.scroll
        for row in self.rows:
            rh=34 if row[0]=="section" else self.row_height
            rect=pygame.Rect(clip.x,y,clip.width,rh);self.row_rects.append((rect,row))
            if rect.bottom>=clip.top and rect.top<=clip.bottom:
                kind=row[0]
                if kind=="section":
                    surface.blit(self.tiny.render(row[1],True,(95,218,230)),(rect.x+8,rect.y+9))
                elif kind in ("home","action"):
                    pygame.draw.rect(surface,(23,65,82,210),rect.inflate(-4,-5),border_radius=8)
                    surface.blit(self.small.render(row[-1],True,(224,242,248)),(rect.x+10,rect.y+10))
                elif kind=="scene":
                    active=settings.get("scene")==("ASCIIEyeScene","BlackHoleScene","CyberCrawlerScene","LiquidChromeScene","ContourRevealScene","OceanDriveScene","GlowingLiliesScene","UpsideDownScene","GothamNoirScene","TitanOmnitrixScene")[row[1]]
                    self._draw_toggle(surface,rect,row[2],active)
                elif kind=="theme":
                    active=settings.get("color_theme","Orijinal (Temasız)")==row[2]
                    pygame.draw.rect(surface,(23,39,56,190),rect.inflate(-4,-5),border_radius=7)
                    pygame.draw.circle(surface,(100,224,234) if active else (105,125,145),(rect.x+17,rect.centery),5)
                    surface.blit(self.small.render(row[2],True,(246,250,255) if active else (177,196,210)),(rect.x+31,rect.y+10))
                elif kind in ("effect","plugin"):
                    self._draw_toggle(surface,rect,row[1] if kind=="effect" else row[2],row[2] if kind=="effect" else row[3])
                elif kind=="atmosphere":
                    pygame.draw.rect(surface,(24,91,104,205) if row[2] else (23,39,56,190),rect.inflate(-4,-5),border_radius=7)
                    surface.blit(self.small.render(row[1][:42],True,(236,247,251)),(rect.x+10,rect.y+10))
                elif kind=="selector":
                    _,key,label,value,choices=row
                    pygame.draw.rect(surface,(23,39,56,190),rect.inflate(-4,-5),border_radius=7)
                    surface.blit(self.small.render(label,True,(165,192,207)),(rect.x+10,rect.y+10))
                    val=self.tiny.render(str(value),True,(240,250,255))
                    surface.blit(val,(rect.right-val.get_width()-28,rect.y+13))
                    pygame.draw.polygon(surface,(110,225,235),[(rect.right-17,rect.y+13),(rect.right-9,rect.y+13),(rect.right-13,rect.y+20)])
                elif kind=="switch":
                    self._draw_toggle(surface,rect,row[2],row[3])
                elif kind=="info":
                    surface.blit(self.tiny.render(row[1],True,(143,174,190)),(rect.x+8,rect.y+12))
            y+=rh
        surface.set_clip(old)
        surface.blit(self.tiny.render("TAB  ·  KAPAT       TEKERLEK  ·  KAYDIR",True,(115,164,181)),(self.rect.x+17,self.rect.bottom-24))
    def _draw_toggle(self,surface,rect,label,checked):
        track=pygame.Rect(rect.right-49,rect.y+11,38,20)
        pygame.draw.rect(surface,(27,174,185) if checked else (65,80,98),track,border_radius=10)
        pygame.draw.circle(surface,(244,250,252),(track.right-10 if checked else track.x+10,track.centery),8)
        surface.blit(self.small.render(str(label)[:34],True,(224,238,245)),(rect.x+9,rect.y+10))
    def hit_test(self,pos):
        if not self.open:return None
        for rect,index in self.tab_rects:
            if rect.collidepoint(pos):return ("tab",index)
        if not self.rect.collidepoint(pos):return None
        for rect,row in self.row_rects:
            if rect.collidepoint(pos):
                if row[0]=="home":return ("home",)
                if row[0]=="scene":return ("scene",row[1])
                if row[0]=="theme":return ("theme",row[1])
                if row[0]=="effect":return ("effect",row[1])
                if row[0]=="plugin":return ("plugin",row[1])
                if row[0]=="atmosphere":return ("atmosphere",row[1])
                if row[0]=="selector":return ("selector",row[1])
                if row[0]=="switch":return ("switch",row[1])
                if row[0]=="action":return ("action",row[1])
        return None
    def scroll_by(self,amount):
        if self.open:self.scroll=max(0,self.scroll-int(amount)*self.row_height)


StudioMenu=GlassControlPanel
