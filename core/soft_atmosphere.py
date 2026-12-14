import math
import pygame
from PIL import Image,ImageDraw,ImageFilter

MODES=("Kapalı","Derinlik Algılı Sinematik Kar","Gece Yağmuru & Su Sıçraması","Matrix Dijital Kod Yağmuru","Sıcak Köz & Ateş Kıvılcımları","Kozmik Yıldızlar & Meteorlar","Büyülü Ateşböcekleri & Bokeh","Hacimsel Işık Hüzmeleri (God Rays)","Rüzgarda Savrulan Sakura Yaprakları","Şimşekli Fırtına","Yüzen Kül Sisi (Ash)","Tron Siberpunk Izgara")

class SoftAtmosphere:
    def __init__(self,size,scale=2):
        self.size=tuple(map(int,size));self.scale=max(1,int(scale));self.time=0.0;self._cache=None
    def resize(self,size):
        size=tuple(map(int,size))
        if size!=self.size:self.size=size;self._cache=None
    def render(self,mode,dt):
        self.time+=max(0,min(.05,float(dt)));w,h=self.size;s=self.scale
        if mode=="Kapalı":return None
        image=Image.new("RGBA",(w*s,h*s),(0,0,0,0));d=ImageDraw.Draw(image,"RGBA");t=self.time
        count=max(48,(w*h)//14000)
        if mode in (MODES[1],MODES[2],MODES[3],MODES[4],MODES[5],MODES[6],MODES[8],MODES[9],MODES[10]):
            for i in range(count):
                x=(i*7919+int(math.sin(t*.17+i)*31))%(w*s);y=(i*3571+int(t*(18+i%29)*s))%(h*s)
                if mode==MODES[1]:color=(190,220,245,90);r=1+i%3
                elif mode==MODES[2]:color=(90,205,235,95);r=1
                elif mode==MODES[3]:color=(65,245,110,120);r=1
                elif mode==MODES[4]:color=(255,105+i%100,30,130);r=1+i%2
                elif mode==MODES[5]:color=(135,175,255,120);r=1
                elif mode==MODES[6]:color=(145,255,175,65);r=2+i%5
                elif mode==MODES[8]:color=(255,120,170,115);r=2
                elif mode==MODES[9]:color=(170,215,255,120);r=1
                else:color=(175,155,135,75);r=1+i%2
                d.ellipse((x-r*s,y-r*s,x+r*s,y+r*s),fill=color)
        elif mode==MODES[7]:
            for i in range(7):
                x=int((.08+i*.14)*w*s);d.polygon([(x-12*s,0),(x+8*s,0),(x+int(100*math.sin(t*.2+i))*s,h*s)],fill=(155,205,255,13))
            image=image.filter(ImageFilter.GaussianBlur(13*s))
        elif mode==MODES[11]:
            for y in range(0,h*s,48*s):
                d.line((0,y,w*s,y),fill=(20,180,220,22),width=2*s)
            for x in range(0,w*s,48*s):
                d.line((x,0,x,h*s),fill=(20,180,220,22),width=2*s)
            image=image.filter(ImageFilter.GaussianBlur(1.2*s))
        if mode==MODES[9] and int(t*1.7)%7==0:
            x=int((.18+.64*(.5+.5*math.sin(t*2.3)))*w*s);d.line((x,0,x+24*s,h*s),fill=(210,235,255,120),width=2*s)
        image=image.resize((w,h),Image.Resampling.LANCZOS)
        raw=image.tobytes()
        surface=pygame.image.frombuffer(raw,(w,h),"RGBA").copy()
        return surface
