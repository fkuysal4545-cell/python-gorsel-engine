import inspect
import re
from pathlib import Path
import pygame

TOKEN=re.compile(r"(#.*$)|(\"[^\"]*\"|'[^']*')|(\b\d+(?:\.\d+)?\b)|(\b(?:def|class|return|import|from|for|in|if|else|elif|while|and|or|not|as|lambda|with|None|True|False|try|except|raise|pass)\b)|(\b[A-Za-z_]\w*(?=\())")
COLORS=((105,130,145),(135,205,145),(240,174,110),(190,145,225),(115,175,235),(188,204,216))

def build_code_image(source,font=None,width=1800):
    font=font or pygame.font.SysFont("consolas",13)
    lines=str(source).splitlines() or [""]
    line_h=font.get_linesize()+5
    image=pygame.Surface((max(500,int(width)),max(line_h,len(lines)*line_h)),pygame.SRCALPHA)
    image.fill((7,10,17,235))
    number_font=pygame.font.SysFont("consolas",11)
    for row,line in enumerate(lines):
        y=row*line_h
        image.blit(number_font.render(str(row+1).rjust(4),True,(95,117,135)),(8,y+2))
        x=55
        pos=0
        for match in TOKEN.finditer(line):
            if match.start()>pos:
                part=line[pos:match.start()]
                image.blit(font.render(part,True,COLORS[5]),(x,y))
                x+=font.size(part)[0]
            group=next((i for i,g in enumerate(match.groups()) if g is not None),5)
            token=match.group(0)
            image.blit(font.render(token,True,COLORS[group]),(x,y))
            x+=font.size(token)[0]
            pos=match.end()
        if pos<len(line):
            image.blit(font.render(line[pos:],True,COLORS[5]),(x,y))
    return image

class LiveCodePanel:
    def __init__(self,height=230):
        self.height=int(height)
        self.offset=0
        self.font=pygame.font.SysFont("consolas",13)
        self.small=pygame.font.SysFont("consolas",12)
        self._key=None
        self._image=None
    def source_for(self,scene,effects=None):
        effects=effects or {}
        root=Path(__file__).resolve().parent.parent
        selected=None
        if effects.get("Kim Asendorf Pixel Sorting"):selected=root/"effects"/"pixel_sort.py"
        elif effects.get("Yağmurlu Pencere Camı"):selected=root/"effects"/"raindrop_glass.py"
        elif effects.get("Bas Şok Dalgası"):selected=root/"effects"/"v9_pipeline.py"
        elif effects.get("Bayer Dithering"):selected=root/"core"/"engine.py"
        try:
            path=selected or Path(getattr(scene,"source_path",None) or inspect.getsourcefile(type(scene))).resolve()
            return path,path.read_text(encoding="utf-8",errors="replace")
        except Exception:
            return None,"Source code is unavailable for this scene."
    def scroll_by(self,amount):
        self.offset=max(0,self.offset-int(amount)*3)
    def draw(self,surface,scene,fps=60,effects=None):
        path,source=self.source_for(scene,effects)
        try:
            key=(str(path),path.stat().st_mtime_ns,surface.get_width())
        except OSError:
            key=(str(path),hash(source),surface.get_width())
        if key!=self._key:
            self._image=build_code_image(source,self.font,max(500,surface.get_width()-18))
            self._key=key
            self.offset=0
        w,h=surface.get_size()
        panel_h=min(self.height,max(120,h//2))
        top=h-panel_h
        overlay=pygame.Surface((w,panel_h),pygame.SRCALPHA)
        overlay.fill((7,10,17,228))
        pygame.draw.line(overlay,(83,205,218,160),(0,0),(w,0),1)
        title=path.name if path else "Scene source"
        overlay.blit(self.small.render(title,True,(180,215,225)),(14,7))
        overlay.blit(self.small.render("● running  %d fps"%max(0,int(fps)),True,(90,235,145)),(w-170,7))
        line_h=self.font.get_linesize()+5
        visible=max(1,(panel_h-32)//line_h)
        total=max(1,self._image.get_height()//line_h)
        self.offset=max(0,min(self.offset,max(0,total-visible)))
        source_rect=pygame.Rect(0,self.offset*line_h,self._image.get_width(),visible*line_h)
        overlay.blit(self._image,(0,30),source_rect)
        active_line=int((pygame.time.get_ticks()/520.0))%total
        active_y=30+(active_line-self.offset)*line_h
        if 30<=active_y<panel_h:
            glow=pygame.Surface((w,line_h),pygame.SRCALPHA)
            glow.fill((38,94,66,72))
            overlay.blit(glow,(0,active_y))
            pygame.draw.line(overlay,(80,220,145,180),(0,active_y),(w,active_y),1)
        surface.blit(overlay,(0,top))
