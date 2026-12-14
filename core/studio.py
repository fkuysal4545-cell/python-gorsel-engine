import json
import sys
from pathlib import Path
import pygame

def resource_path(relative):
    base=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent.parent))
    return str(base/relative)

class SettingsStore:
    DEFAULTS={"scene":"WelcomeScene","color_theme":"Orijinal (Temasız)","director":False,"lyrics":False,"theme":"CYBERPUNK","fullscreen":False,"clean_export":True,"duration":"12s","quality":"1080p","export_fps":60,"export_format":"landscape","fit_mode":"Fit","audio_source":"Sistem Sesi","watermark":True,"image_zoom":1.0,"atmosphere":"Kapalı","effects":{"VHS Glitch":False,"CRT Çizgileri":True,"Bayer Dithering":False,"Ping-Pong Tünel":False,"GPU Shader":True,"ASCII Modu":False,"Otomatik Yönetmen":False,"Kinetik Şarkı Sözleri":False,"Engine by Phlox Filigranı":True}}
    def __init__(self,path=None):
        default=Path(sys.executable).resolve().parent/"settings.json" if getattr(sys,"frozen",False) else Path("settings.json")
        self.path=Path(path) if path else default
        self.values={key:(dict(value) if isinstance(value,dict) else value) for key,value in self.DEFAULTS.items()}
        self.load()
    def load(self):
        try:
            data=json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(data,dict):
                self.values.update(data)
                raw=data.get("effects")
                effects=dict(self.DEFAULTS["effects"])
                if isinstance(raw,dict):effects.update(raw)
                else:
                    effects["Otomatik Yönetmen"]=bool(data.get("director",False))
                    effects["Kinetik Şarkı Sözleri"]=bool(data.get("lyrics",False))
                    effects["Engine by Phlox Filigranı"]=bool(data.get("watermark",True))
                self.values["effects"]=effects
        except (OSError,ValueError,TypeError):pass
        return dict(self.values)
    def save(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.path.write_text(json.dumps(self.values,ensure_ascii=False,indent=2),encoding="utf-8")
        return self.path

class StudioMenu:
    TABS=("Sahneler","Temalar","Efektler","Kayıt","Galeri")
    SCENES=("Crimson Eye Bloom","Event Horizon","Cyber Crawler","Liquid Chrome","Contour Reveal")
    ATMOSPHERES=("Kapalı","Loş Kar","Siberpunk Yağmur","Matrix Dijital Yağmuru","Ateş Kıvılcımları","Kozmik Yıldızlar","Büyülü Ateşböcekleri","Sinematik Işık Hüzmeleri","Sakura / Kızıl Yapraklar","Şimşek ve Fırtına")
    EFFECTS=("VHS Glitch","CRT Çizgileri","Bayer Dithering","Ping-Pong Tünel","GPU Shader","ASCII Modu","Otomatik Yönetmen","Kinetik Şarkı Sözleri","Engine by Phlox Filigranı")
    THEMES=("Cyberpunk Neon","Gothic Noir","Matrix Terminal","Amber CRT","Vaporwave Sunset","Arctic Frost","Blood Moon","Retro GameBoy","Solar Flare","Midnight Synth")
    THEME_KEYS=("CYBERPUNK","GOTHIC_NOIR","MATRIX","AMBER_CRT","VAPORWAVE","ARCTIC_FROST","BLOOD_MOON","GAMEBOY","SOLAR_FLARE","MIDNIGHT_SYNTH")
    DURATIONS=("12s","20s","30s","60s","Manuel")
    QUALITIES=("720p","1080p","2K","4K")
    FORMATS=("Yatay 16:9 PC","Dikey 9:16 Reels-TikTok")
    def __init__(self):
        self.open=False
        self.rect=pygame.Rect(14,14,520,650)
        self.row_height=39
        self.scroll=0
        self.tab=0
        self.font=None
        self.small=None
        self.tiny=None
        self.rows=[]
        self.row_rects=[]
        self.tab_rects=[]
        self.blur_cache=None
        self.blur_counter=0
        self.blur_size=None
        self.content_rect=pygame.Rect(0,0,0,0)
    def toggle(self):
        self.open=not self.open
        return self.open
    def _build_rows(self,settings,plugins,gallery_entries=None):
        if self.tab==0:
            rows=[("section","SAHNE KÜTÜPHANESİ"),("home","Ana Ekrana Dön")]
            rows.extend(("scene",i,name) for i,name in enumerate(self.SCENES))
            rows.append(("section","HARİCİ EKLENTİLER"))
            rows.extend(("plugin",pid,name,bool(enabled)) for pid,name,enabled in plugins)
            if not plugins:rows.append(("info","Yeni eklentiler plugins/ klasöründen yüklenir"))
        elif self.tab==1:
            rows=[("section","RENK SİSTEMİ")]
            rows.extend(("theme",i,name) for i,name in enumerate(self.THEMES))
        elif self.tab==2:
            rows=[("section","GÖRSEL EFEKTLER")]
            effects=settings.get("effects",{})
            rows.extend(("effect",name,bool(effects.get(name,False))) for name in self.EFFECTS)
            rows.append(("section","SİNEMATİK ATMOSFER"))
            rows.extend(("atmosphere",name,name==settings.get("atmosphere","Kapalı")) for name in self.ATMOSPHERES)
        elif self.tab==3:
            rows=[("section","KADRAJ VE ÇIKTI")]
            rows.append(("selector","format","Format",self.FORMATS[1] if settings.get("export_format","landscape")=="portrait" else self.FORMATS[0],self.FORMATS))
            rows.append(("selector","duration","Süre",settings.get("duration","12s"),self.DURATIONS))
            rows.append(("selector","quality","Kalite",settings.get("quality","1080p"),self.QUALITIES))
            rows.append(("selector","fps","FPS",str(settings.get("export_fps",60)),("30","60")))
            rows.append(("switch","clean_export","Temiz Kayıt · HUD Gizle",bool(settings.get("clean_export",True))))
            rows.append(("action","file","Görsel / Preset Seç"))
            rows.append(("action","mp4","MP4 Kaydet  ·  F12"))
            rows.append(("action","wallpaper","Wallpaper Engine Paketi Üret  ·  F10"))
        else:
            rows=[("section","KİŞİSEL SAHNE KASASI"),("action","gallery_save","Galeriye Kaydet")]
            if gallery_entries:
                rows.extend(("gallery_item",item.get("id"),item.get("name","Adsız Sahne"),item.get("thumbnail"),item.get("saved_at","")) for item in gallery_entries)
            else:
                rows.append(("info","Henüz kayıt yok · İlk sahneni kaydet"))
        return rows
    def _fonts(self):
        if self.font is None:
            try:
                from assets.download_fonts import pygame_font
                self.font=pygame_font("Inter-Medium.ttf",25)
                self.small=pygame_font("Inter-Medium.ttf",21)
                self.tiny=pygame_font("JetBrainsMono-Regular.ttf",13)
            except Exception:
                self.font=pygame.font.Font(None,25)
                self.small=pygame.font.Font(None,21)
                self.tiny=pygame.font.Font(None,15)
    def _draw_switch(self,surface,rect,label,checked):
        track=pygame.Rect(rect.right-55,rect.y+10,42,20)
        pygame.draw.rect(surface,(27,177,190) if checked else (70,85,103),track,border_radius=11)
        knob_x=track.right-10 if checked else track.x+10
        pygame.draw.circle(surface,(240,252,255),(knob_x,track.centery),8)
        surface.blit(self.small.render(label,True,(222,235,247)),(rect.x+10,rect.y+10))

    def _draw_tab_icon(self,surface,rect,index):
        cx,cy=rect.x+12,rect.centery
        color=(155,239,245) if index==self.tab else (115,166,185)
        if index==0:
            pygame.draw.circle(surface,color,(cx-3,cy-3),3,1)
            pygame.draw.circle(surface,color,(cx+4,cy+3),3,1)
            pygame.draw.line(surface,color,(cx-1,cy),(cx+2,cy+1),1)
        elif index==1:
            for offset in (-4,0,4):pygame.draw.circle(surface,color,(cx+offset,cy),2)
        elif index==2:
            for offset in (-5,0,5):
                pygame.draw.line(surface,color,(cx-5,cy+offset),(cx+5,cy+offset),1)
                pygame.draw.circle(surface,color,(cx+(offset//5)*3,cy+offset),2)
        else:
            pygame.draw.rect(surface,color,pygame.Rect(cx-6,cy-6,12,12),1,border_radius=2)
            pygame.draw.line(surface,color,(cx,cy-3),(cx,cy+3),1)
            pygame.draw.polygon(surface,color,[(cx-3,cy+1),(cx,cy+4),(cx+3,cy+1)])
    def draw(self,surface,settings=None,plugins=None,gallery_entries=None):
        if not self.open:return
        settings=settings or {}
        plugins=plugins or []
        self._fonts()
        self.rect.width=max(200,min(520,surface.get_width()-28))
        self.rect.height=max(150,min(surface.get_height()-28,820))
        self.rect.topleft=(14,14)
        if self.blur_cache is None or self.blur_size!=self.rect.size or self.blur_counter%2==0:
            source=surface.subsurface(self.rect).copy()
            small=pygame.transform.smoothscale(source,(max(1,self.rect.width//9),max(1,self.rect.height//9)))
            blurred=pygame.Surface(self.rect.size,pygame.SRCALPHA)
            blurred.blit(pygame.transform.smoothscale(small,self.rect.size),(0,0))
            blurred.fill((5,12,27,174),special_flags=pygame.BLEND_RGBA_MULT)
            blurred.fill((7,14,30,152),special_flags=pygame.BLEND_RGBA_ADD)
            mask=pygame.Surface(self.rect.size,pygame.SRCALPHA)
            pygame.draw.rect(mask,(255,255,255,255),mask.get_rect(),border_radius=20)
            blurred.blit(mask,(0,0),special_flags=pygame.BLEND_RGBA_MULT)
            blurred.set_alpha(236)
            self.blur_cache=blurred
            self.blur_size=self.rect.size
        self.blur_counter+=1
        surface.blit(self.blur_cache,self.rect)
        pygame.draw.rect(surface,(205,241,255,42),self.rect,1,border_radius=20)
        pygame.draw.rect(surface,(95,225,238,115),self.rect.inflate(-2,-2),1,border_radius=19)
        surface.blit(self.font.render("PHLOX",True,(240,250,255)),(self.rect.x+18,self.rect.y+13))
        surface.blit(self.tiny.render("VISUAL STUDIO  /  CONTROL DECK",True,(126,179,199)),(self.rect.x+100,self.rect.y+19))
        self.tab_rects=[]
        tab_y=self.rect.y+52
        tab_w=(self.rect.width-28)//len(self.TABS)
        for i,name in enumerate(self.TABS):
            rect=pygame.Rect(self.rect.x+12+i*tab_w,tab_y,tab_w-3,38)
            self.tab_rects.append((rect,i))
            active=i==self.tab
            color=(25,118,139,210) if active else (24,39,58,175)
            pygame.draw.rect(surface,color,rect,border_radius=9)
            pygame.draw.rect(surface,(94,222,236,190) if active else (145,180,201,55),rect,1,border_radius=9)
            self._draw_tab_icon(surface,rect,i)
            shown=name if self.rect.width>=500 else ("Sahne" if i==0 else "Tema" if i==1 else "Efekt" if i==2 else "Kayıt" if i==3 else "Galeri")
            label=self.tiny.render(shown,True,(240,252,255) if active else (151,181,199))
            surface.blit(label,label.get_rect(center=(rect.centerx+7,rect.centery)))
        clip=pygame.Rect(self.rect.x+12,self.rect.y+101,self.rect.width-24,self.rect.height-139)
        self.content_rect=clip.copy()
        self.rows=self._build_rows(settings,plugins,gallery_entries)
        max_scroll=max(0,sum(86 if row[0]=="gallery_item" else self.row_height for row in self.rows)-clip.height)
        self.scroll=max(0,min(self.scroll,max_scroll))
        self.row_rects=[]
        old_clip=surface.get_clip()
        surface.set_clip(clip)
        y=clip.y-self.scroll
        for row in self.rows:
            row_height=86 if row[0]=="gallery_item" else self.row_height
            rect=pygame.Rect(clip.x,y,clip.width,row_height)
            self.row_rects.append((rect,row))
            if rect.bottom>=clip.top and rect.top<=clip.bottom:
                if row[0]=="section":
                    surface.blit(self.tiny.render(row[1],True,(88,219,231)),(rect.x+8,rect.y+12))
                    pygame.draw.line(surface,(90,180,199,90),(rect.x+8,rect.bottom-1),(rect.right-8,rect.bottom-1),1)
                elif row[0]=="home":
                    pygame.draw.rect(surface,(18,72,88,210),rect.inflate(-4,-5),border_radius=9)
                    label=self.small.render(row[1],True,(225,246,250))
                    surface.blit(label,(rect.x+12,rect.y+9))
                elif row[0]=="scene":
                    active=settings.get("scene","WelcomeScene")==("ASCIIEyeScene","BlackHoleScene","CyberCrawlerScene","LiquidChromeScene","ContourRevealScene")[row[1]]
                    self._draw_switch(surface,rect,row[2][:34],active)
                elif row[0]=="theme":
                    active=settings.get("theme","CYBERPUNK")==self.THEME_KEYS[row[1]]
                    pygame.draw.rect(surface,(22,43,62,180),rect.inflate(-4,-5),border_radius=9)
                    pygame.draw.circle(surface,((0,238,255),(210,205,214),(45,255,85),(255,166,73),(255,112,205),(126,221,255),(220,45,65),(155,188,15),(255,190,50),(160,95,255))[row[1]],(rect.x+22,rect.centery),7)
                    label=self.small.render(row[2],True,(235,245,252) if active else (178,199,214))
                    surface.blit(label,(rect.x+40,rect.y+9))
                    if active:pygame.draw.rect(surface,(100,230,240),rect.inflate(-4,-5),1,border_radius=9)
                elif row[0] in ("effect","plugin"):
                    self._draw_switch(surface,rect,row[1] if row[0]=="effect" else row[2],row[2] if row[0]=="effect" else row[3])
                elif row[0]=="atmosphere":
                    active=row[2]
                    pygame.draw.rect(surface,(24,44,64,190) if not active else (20,103,119,200),rect.inflate(-4,-5),border_radius=8)
                    surface.blit(self.small.render(row[1][:39],True,(235,247,252)),(rect.x+10,rect.y+9))
                    pygame.draw.circle(surface,(105,239,225) if active else (75,100,119),(rect.right-17,rect.centery),5)
                elif row[0]=="selector":
                    _,key,label,value,choices=row
                    pygame.draw.rect(surface,(24,44,64,190),rect.inflate(-4,-5),border_radius=8)
                    surface.blit(self.small.render(label,True,(161,191,207)),(rect.x+10,rect.y+9))
                    value_surface=self.tiny.render(str(value),True,(230,248,255))
                    surface.blit(value_surface,(rect.right-value_surface.get_width()-28,rect.y+11))
                    pygame.draw.polygon(surface,(112,223,233),[(rect.right-17,rect.y+15),(rect.right-9,rect.y+15),(rect.right-13,rect.y+21)])
                elif row[0]=="switch":self._draw_switch(surface,rect,row[2],row[3])
                elif row[0]=="action":
                    pygame.draw.rect(surface,(20,75,91,190),rect.inflate(-4,-5),border_radius=9)
                    surface.blit(self.small.render(row[2],True,(221,245,250)),(rect.x+10,rect.y+9))
                    pygame.draw.circle(surface,(104,225,235),(rect.right-17,rect.centery),4)
                elif row[0]=="info":
                    surface.blit(self.tiny.render(row[1],True,(142,175,194)),(rect.x+8,rect.y+12))
                elif row[0]=="gallery_item":
                    pygame.draw.rect(surface,(19,39,57,205),rect.inflate(-3,-4),border_radius=9)
                    thumb=row[3]
                    if thumb is not None:
                        preview=pygame.Surface((112,63)).convert()
                        preview.fill((4,9,18))
                        scale=min(112/thumb.get_width(),63/thumb.get_height())
                        size=(max(1,int(thumb.get_width()*scale)),max(1,int(thumb.get_height()*scale)))
                        scaled=pygame.transform.smoothscale(thumb,size)
                        preview.blit(scaled,scaled.get_rect(center=preview.get_rect().center))
                        surface.blit(preview,(rect.x+7,rect.y+9))
                    surface.blit(self.small.render(str(row[2])[:25],True,(230,244,250)),(rect.x+128,rect.y+15))
                    surface.blit(self.tiny.render(str(row[4])[:22],True,(130,169,188)),(rect.x+128,rect.y+43))
                    delete=pygame.Rect(rect.right-38,rect.y+26,28,28)
                    pygame.draw.rect(surface,(104,42,57,210),delete,border_radius=7)
                    pygame.draw.line(surface,(255,205,210),(delete.x+8,delete.y+8),(delete.right-8,delete.bottom-8),2)
                    pygame.draw.line(surface,(255,205,210),(delete.right-8,delete.y+8),(delete.x+8,delete.bottom-8),2)
            y+=row_height
        surface.set_clip(old_clip)
        surface.blit(self.tiny.render("TAB  ·  KAPAT     SCROLL  ·  GEZİN",True,(112,160,180)),(self.rect.x+18,self.rect.bottom-25))
    def hit_test(self,pos):
        if not self.open:return None
        for rect,index in self.tab_rects:
            if rect.collidepoint(pos):return ("tab",index)
        if not self.rect.collidepoint(pos):return None
        for rect,row in self.row_rects:
            if rect.collidepoint(pos):
                if row[0]=="gallery_item":
                    delete=pygame.Rect(rect.right-38,rect.y+26,28,28)
                    return ("gallery_delete" if delete.collidepoint(pos) else "gallery_load",row[1])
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
