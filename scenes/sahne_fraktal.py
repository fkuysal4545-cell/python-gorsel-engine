import math
import random
import numpy as np
import pygame
from PIL import Image, ImageDraw, ImageFilter
from core.engine import Scene

MODES=("Altın Oran Ağacı","Koch Buz Kristali","Sinir Ağı / Yıldırım","Kutsal Geometri")
PALETTES=(
    ((8,18,30),(55,238,205),(186,255,238)),
    ((4,14,28),(75,184,255),(225,250,255)),
    ((10,8,24),(115,145,255),(245,250,255)),
    ((12,5,28),(185,105,255),(255,220,250)),
)

def _koch(points,depth):
    for _ in range(depth):
        output=[]
        for a,b in zip(points,points[1:]+points[:1]):
            dx=(b[0]-a[0])/3.0
            dy=(b[1]-a[1])/3.0
            p1=(a[0]+dx,a[1]+dy)
            p3=(a[0]+2*dx,a[1]+2*dy)
            angle=math.atan2(dy,dx)-math.pi/3
            length=math.hypot(dx,dy)
            p2=(p1[0]+math.cos(angle)*length,p1[1]+math.sin(angle)*length)
            output.extend((a,p1,p2,p3))
        points=output
    return points

def _lightning(a,b,depth,displacement,rng):
    if depth<=0:
        return [a,b]
    dx=b[0]-a[0]
    dy=b[1]-a[1]
    length=math.hypot(dx,dy)
    offset=rng.uniform(-displacement,displacement)
    mid=((a[0]+b[0])*.5-dy/max(1,length)*offset,(a[1]+b[1])*.5+dx/max(1,length)*offset)
    left=_lightning(a,mid,depth-1,displacement*.56,rng)
    right=_lightning(mid,b,depth-1,displacement*.56,rng)
    return left[:-1]+right

class FractalNatureScene(Scene):
    def __init__(self,engine):
        super().__init__(engine)
        self.mode=0
        self.time=0.0
        self.seed=73021
        self.font=None
        self.small=None
        self._cache_key=None
        self._cache=None
        self._rng=random.Random(self.seed)

    def handle_event(self,event):
        if event.type==pygame.KEYDOWN and pygame.K_1<=event.key<=pygame.K_4:
            self.mode=event.key-pygame.K_1
            self._cache_key=None
        elif event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
            width,height=self.engine.screen.get_size()
            if event.pos[1]<76:
                self.mode=min(3,max(0,int(event.pos[0]/max(1,width)*4)))
                self._cache_key=None

    def update(self,dt):
        self.time+=min(.05,max(0.0,float(dt)))

    def _tree(self,draw,glow_draw,w,h,color,glow_color):
        def branch(x,y,length,angle,depth,width):
            if depth<=0 or length<2:return
            sway=math.sin(self.time*.7+depth*.31)*.075
            angle+=sway
            ex=x+math.cos(angle)*length
            ey=y+math.sin(angle)*length
            draw.line((x,y,ex,ey),fill=(*color,230),width=max(1,int(width)))
            if depth<5:
                glow_draw.line((x,y,ex,ey),fill=(*glow_color,160),width=max(2,int(width*2.6)))
            ratio=.61803398875
            branch(ex,ey,length*ratio,angle-math.radians(27.5),depth-1,width*.69)
            branch(ex,ey,length*ratio,angle+math.radians(27.5),depth-1,width*.69)
            if depth>6:
                branch(ex,ey,length*.48,angle+math.radians(4),depth-2,width*.55)
        branch(w*.5,h*.94,h*.25,-math.pi/2,10,max(2,w*.006))

    def _koch_crystal(self,draw,glow_draw,w,h,color,glow_color):
        radius=min(w,h)*.39
        points=[(w*.5+math.cos(-math.pi/2+i*2*math.pi/3)*radius,h*.49+math.sin(-math.pi/2+i*2*math.pi/3)*radius) for i in range(3)]
        path=_koch(points,4)
        closed=path+[path[0]]
        draw.line(closed,fill=(*color,255),width=2,joint="curve")
        glow_draw.line(closed,fill=(*glow_color,150),width=5,joint="curve")
        for arm in range(6):
            angle=arm*math.pi/3
            cx,cy=w*.5,h*.49
            end=(cx+math.cos(angle)*radius*.96,cy+math.sin(angle)*radius*.96)
            draw.line((cx,cy,*end),fill=(*color,105),width=1)
            for fraction in (.36,.58,.78):
                px=cx+(end[0]-cx)*fraction
                py=cy+(end[1]-cy)*fraction
                branch=radius*(1-fraction)*.27
                for side in (-1,1):
                    a=angle+side*math.pi/3
                    q=(px+math.cos(a)*branch,py+math.sin(a)*branch)
                    draw.line((px,py,*q),fill=(*glow_color,210),width=2)
                    glow_draw.line((px,py,*q),fill=(*glow_color,120),width=5)

    def _neural_arc(self,draw,glow_draw,w,h,color,glow_color):
        rng=random.Random(self.seed+int(self.time*6.0))
        roots=[(w*.5,h*.96)]
        for index in range(5):
            target=(w*(.16+index*.17),h*.08)
            path=_lightning(roots[0],target,8,h*.035,rng)
            draw.line(path,fill=(*color,245),width=2,joint="curve")
            glow_draw.line(path,fill=(*glow_color,155),width=9,joint="curve")
            for point_index in (3,6):
                if point_index<len(path)-1:
                    start=path[point_index]
                    finish=(start[0]+rng.uniform(-w*.13,w*.13),start[1]-rng.uniform(h*.07,h*.16))
                    fork=_lightning(start,finish,5,h*.012,rng)
                    draw.line(fork,fill=(*color,210),width=1)
                    glow_draw.line(fork,fill=(*glow_color,115),width=5)

    def _mandala(self,draw,glow_draw,w,h,color,glow_color):
        cx,cy=w*.5,h*.5
        pulse=1.0+.025*math.sin(self.time*1.7)
        for ring in range(1,8):
            radius=min(w,h)*(.055+ring*.047)*pulse
            count=12*ring
            points=[]
            for i in range(count+1):
                angle=2*math.pi*i/count+self.time*(.08 if ring%2 else -.06)
                modulation=1.0+.12*math.cos(angle*12)
                points.append((cx+math.cos(angle)*radius*modulation,cy+math.sin(angle)*radius*modulation))
            draw.line(points,fill=(*color,220),width=2,joint="curve")
            glow_draw.line(points,fill=(*glow_color,115),width=6,joint="curve")
            for i in range(12):
                angle=2*math.pi*i/12+self.time*.08
                inner=radius*.72
                outer=radius*1.22
                a=(cx+math.cos(angle)*inner,cy+math.sin(angle)*inner)
                b=(cx+math.cos(angle)*outer,cy+math.sin(angle)*outer)
                draw.line((a,b),fill=(*glow_color,170),width=1)

    def _render(self,size):
        w,h=size
        scale=2
        canvas=Image.new("RGBA",(w*scale,h*scale),(0,0,0,255))
        draw=ImageDraw.Draw(canvas,"RGBA")
        glow_layer=Image.new("RGBA",canvas.size,(0,0,0,0))
        glow=ImageDraw.Draw(glow_layer,"RGBA")
        background,primary,highlight=PALETTES[self.mode]
        canvas.paste((*background,255),(0,0,w*scale,h*scale))
        draw=ImageDraw.Draw(canvas,"RGBA")
        if self.mode==0:self._tree(draw,glow,w*scale,h*scale,primary,highlight)
        elif self.mode==1:self._koch_crystal(draw,glow,w*scale,h*scale,primary,highlight)
        elif self.mode==2:self._neural_arc(draw,glow,w*scale,h*scale,primary,highlight)
        else:self._mandala(draw,glow,w*scale,h*scale,primary,highlight)
        bloom_a=glow_layer.filter(ImageFilter.GaussianBlur(18*scale//2))
        bloom_b=glow_layer.filter(ImageFilter.GaussianBlur(5*scale//2))
        merged=Image.alpha_composite(canvas,bloom_a)
        merged=Image.alpha_composite(merged,bloom_b)
        merged=Image.alpha_composite(merged,glow_layer)
        merged=merged.resize((w,h),Image.Resampling.LANCZOS)
        return pygame.image.frombytes(merged.convert("RGB").tobytes(),(w,h),"RGB")

    def draw(self,surface):
        surface.fill((3,6,16))
        key=(surface.get_size(),self.mode,int(self.time*12) if self.mode in (0,2,3) else 0)
        if key!=self._cache_key or self._cache is None:
            self._cache=self._render(surface.get_size())
            self._cache_key=key
        surface.blit(self._cache,(0,0))
        try:
            from assets.download_fonts import pygame_font
            if self.font is None:
                self.font=pygame_font("Inter-Medium.ttf",18)
                self.small=pygame_font("JetBrainsMono-Regular.ttf",12)
        except Exception:
            if self.font is None:
                self.font=pygame.font.Font(None,22)
                self.small=pygame.font.Font(None,16)
        bar=pygame.Surface((surface.get_width(),64),pygame.SRCALPHA)
        bar.fill((3,8,18,190))
        surface.blit(bar,(0,0))
        title=self.font.render("FRACTAL NATURE",True,(230,244,250))
        surface.blit(title,(20,12))
        for i,name in enumerate(MODES):
            label=self.small.render(f"{i+1}  {name}",True,(90,235,220) if i==self.mode else (145,170,190))
            surface.blit(label,(20+i*surface.get_width()//4,39))
        hint=self.small.render("1-4  MOD DEĞİŞTİR  ·  TAB  STÜDYO",True,(115,145,165))
        surface.blit(hint,(20,surface.get_height()-25))

    def on_exit(self):
        self._cache=None
