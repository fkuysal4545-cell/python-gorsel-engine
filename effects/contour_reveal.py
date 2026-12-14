from pathlib import Path
import numpy as np
import pygame

from core.timeline import Timeline

class ContourReveal:
    def __init__(self, image=None, size=(1080,720)):
        self.size=tuple(map(int,size))
        self.original=None
        self.theme='CYBERPUNK'
        self.edge_map=None
        self.contours=[]
        self.mask=None
        self.gradient=None
        self.total_points=0
        self.trace_progress=0.0
        self.fill_progress=0.0
        self.shimmer_progress=0.0
        self.quote_alpha=0.0
        self.timeline=Timeline(max_delta=0.05)
        self.timeline.add_track(self,"trace_progress",[(0.0,0.0),(7.0,1.0)])
        self.timeline.add_track(self,"fill_progress",[(7.0,0.0),(13.0,1.0)])
        self.timeline.add_track(self,"shimmer_progress",[(13.0,0.0),(18.0,1.0)])
        self.timeline.add_track(self,"quote_alpha",[(14.0,0.0),(15.2,1.0)])
        self.quote="IŞIK, KARANLIĞIN İÇİNDEN KENDİ YOLUNU ÇİZER."
        self.source_lines=self._read_source()
        self.code_scroll=0.0
        self.elapsed=0.0
        self.quote_font=pygame.font.SysFont("consolas",22,bold=True)
        self.code_font=pygame.font.SysFont("consolas",12)
        if image is not None:
            self.load(image)

    def _read_source(self):
        try:
            return Path(__file__).read_text(encoding="utf-8").splitlines()
        except OSError:
            return ["PYTHON GORSEL ENGINE","CONTOUR REVEAL","GRADIENT / SHIMMER"]

    def load(self, image):
        if isinstance(image,(str,Path)):
            path=Path(image)
            if not path.is_file():
                raise FileNotFoundError(path)
            try:
                import cv2
                data=cv2.imread(str(path),cv2.IMREAD_COLOR)
                if data is None:
                    raise ValueError("image could not be decoded")
                rgb=cv2.cvtColor(data,cv2.COLOR_BGR2RGB)
            except ImportError:
                loaded=pygame.image.load(str(path)).convert()
                rgb=np.transpose(pygame.surfarray.array3d(loaded),(1,0,2))
        elif isinstance(image,pygame.Surface):
            rgb=np.transpose(pygame.surfarray.array3d(image),(1,0,2))
        else:
            rgb=np.asarray(image,dtype=np.uint8)
            if rgb.ndim!=3 or rgb.shape[2]<3:
                raise ValueError("image must be an RGB array")
            rgb=rgb[:,:,:3]
        self.original=np.ascontiguousarray(rgb,dtype=np.uint8)
        self._build_contours()
        self._build_gradient()
        self.timeline.reset()
        self.elapsed=0.0
        return self

    def set_theme(self, theme):
        key=str(theme).upper()
        if key != self.theme and self.original is not None:
            self.theme=key
            self._build_gradient()

    def _build_contours(self):
        image=self.original
        gray=(image[...,0]*0.2126+image[...,1]*0.7152+image[...,2]*0.0722).astype(np.uint8)
        try:
            import cv2
            edges=cv2.Canny(gray,65,155,L2gradient=True)
            try:
                skeleton=cv2.ximgproc.thinning(edges)
            except (AttributeError, cv2.error):
                skeleton=np.zeros_like(edges)
                element=cv2.getStructuringElement(cv2.MORPH_CROSS,(3,3))
                work=edges.copy()
                while cv2.countNonZero(work):
                    opened=cv2.morphologyEx(work,cv2.MORPH_OPEN,element)
                    residue=cv2.subtract(work,opened)
                    skeleton=cv2.bitwise_or(skeleton,residue)
                    work=cv2.erode(work,element)
            found=cv2.findContours(skeleton,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
            raw=found[-2]
            paths=[]
            for contour in raw:
                points=contour.reshape(-1,2)
                if len(points)>=2:
                    paths.append(points.astype(np.int32))
            mask=skeleton
        except ImportError:
            gy,gx=np.gradient(gray.astype(np.float32))
            magnitude=np.hypot(gx,gy)
            edges=(magnitude>34).astype(np.uint8)*255
            paths=[]
            for y in range(edges.shape[0]):
                xs=np.flatnonzero(edges[y])
                if len(xs)>1:
                    paths.append(np.column_stack((xs,np.full(len(xs),y))).astype(np.int32))
            mask=edges.copy()
        paths.sort(key=lambda points:len(points),reverse=True)
        self.contours=paths
        self.edge_map=edges
        self.mask=mask
        self.total_points=max(1,sum(len(path) for path in paths))

    def _build_gradient(self):
        height,width=self.original.shape[:2]
        y,x=np.mgrid[0:height,0:width].astype(np.float32)
        blend=np.clip((x/max(1,width-1)*0.58)+(y/max(1,height-1)*0.42),0,1)
        stops=np.array([[35,235,220],[20,205,125],[160,65,245]],dtype=np.float32)
        first=np.clip(blend*2,0,1)
        second=np.clip((blend-0.5)*2,0,1)
        rgb=stops[0][None,None,:]*(1-first[...,None])+stops[1][None,None,:]*first[...,None]
        rgb=rgb*(1-second[...,None])+stops[2][None,None,:]*second[...,None]
        luminance=self.original.astype(np.float32).mean(axis=2)/255.0
        rgb*=0.58+0.42*luminance[...,None]
        from effects.color_grading import grade_rgb
        graded=grade_rgb(self.original,self.theme,0.88).astype(np.float32)
        rgb=rgb*0.62+graded*0.38
        rgb*=((self.mask>0)[...,None]).astype(np.float32)
        self.gradient=np.clip(rgb,0,255).astype(np.uint8)

    def update(self,dt):
        delta=max(0.0,float(dt))
        self.elapsed+=delta
        self.timeline.update(delta)
        self.code_scroll+=delta*8.0

    def _fit(self,surface):
        width,height=surface.get_size()
        source_h,source_w=self.original.shape[:2]
        scale=min(width/source_w,height/source_h)
        target=(max(1,int(source_w*scale)),max(1,int(source_h*scale)))
        offset=((width-target[0])//2,(height-target[1])//2)
        return target,offset

    def _draw_trace(self,surface,target,offset):
        points_budget=int(self.total_points*self.trace_progress)
        consumed=0
        height,width=self.original.shape[:2]
        edge=np.zeros((height,width),dtype=np.uint8)
        try:
            import cv2
            for path in self.contours:
                if consumed>=points_budget:break
                count=min(len(path),points_budget-consumed)
                if count>=2:
                    cv2.polylines(edge,[path[:count].reshape(-1,1,2)],False,255,1,cv2.LINE_AA)
                consumed+=len(path)
            outer=cv2.GaussianBlur(edge,(0,0),sigmaX=9.0)
            inner=cv2.GaussianBlur(edge,(0,0),sigmaX=2.2)
        except ImportError:
            from PIL import Image,ImageDraw,ImageFilter
            mask=Image.new("L",(width,height),0)
            painter=ImageDraw.Draw(mask)
            for path in self.contours:
                if consumed>=points_budget:break
                count=min(len(path),points_budget-consumed)
                if count>=2:painter.line([tuple(map(int,p)) for p in path[:count]],fill=255,width=1)
                consumed+=len(path)
            edge=np.asarray(mask,dtype=np.uint8)
            outer=np.asarray(mask.filter(ImageFilter.GaussianBlur(9)),dtype=np.uint8)
            inner=np.asarray(mask.filter(ImageFilter.GaussianBlur(2)),dtype=np.uint8)
        layers=[]
        for blur,color,alpha in ((outer,(18,105,255),150),(inner,(15,205,255),190),(edge,(220,255,255),255)):
            rgba=np.empty((height,width,4),dtype=np.uint8)
            rgba[:,:,:3]=color
            rgba[:,:,3]=(blur.astype(np.uint16)*alpha//255).astype(np.uint8)
            image=pygame.image.frombuffer(rgba.tobytes(),(width,height),"RGBA").copy()
            image=pygame.transform.smoothscale(image,target)
            layers.append(image)
        for layer in layers:surface.blit(layer,offset)

    def _draw_fill(self,surface,target,offset):
        if self.fill_progress<=0:
            return
        height,width=self.gradient.shape[:2]
        image=pygame.image.frombuffer(self.gradient.tobytes(),(width,height),"RGB")
        image=pygame.transform.smoothscale(image,target)
        image.set_alpha(int(255*min(1.0,max(0.0,self.fill_progress))))
        surface.blit(image,offset)

    def _draw_shimmer(self,surface,target,offset):
        if self.shimmer_progress<=0:
            return
        width,height=target
        x=int((-width*0.55)+(width*2.1)*self.shimmer_progress)
        beam=pygame.Surface((width,height),pygame.SRCALPHA)
        pygame.draw.polygon(beam,(120,255,245,0),[(x-90,0),(x-25,0),(x+145,height),(x+80,height)])
        pygame.draw.polygon(beam,(190,255,255,75),[(x-24,0),(x+8,0),(x+178,height),(x+146,height)])
        surface.blit(beam,offset)

    def draw(self,surface):
        surface.fill((2,4,12))
        if self.original is None:
            font=pygame.font.Font(None,34)
            label=font.render("FOTOGRAFI SURUKLE VE BIRAK",True,(60,220,230))
            surface.blit(label,label.get_rect(center=surface.get_rect().center))
            return
        target,offset=self._fit(surface)
        if self.fill_progress>0:
            self._draw_fill(surface,target,offset)
        self._draw_trace(surface,target,offset)
        self._draw_shimmer(surface,target,offset)
        if self.shimmer_progress>0:
            breath=1.0+0.012*np.sin(self.elapsed*2.4)
            if abs(breath-1.0)>0.002:
                frame=pygame.Surface(target)
                frame.blit(surface,(-offset[0],-offset[1]),pygame.Rect(offset[0],offset[1],target[0],target[1]))
                scaled=pygame.transform.smoothscale(frame,(max(1,int(target[0]*breath)),max(1,int(target[1]*breath))))
                surface.blit(scaled,scaled.get_rect(center=(surface.get_width()//2,surface.get_height()//2)))
        if self.quote_alpha>0:
            alpha=int(235*self.quote_alpha)
            text=self.quote_font.render(self.quote,True,(225,255,250))
            text.set_alpha(alpha)
            shadow=self.quote_font.render(self.quote,True,(30,220,210))
            shadow.set_alpha(int(alpha*0.45))
            rect=text.get_rect(center=(surface.get_width()//2,surface.get_height()-82))
            surface.blit(shadow,(rect.x+2,rect.y+3))
            surface.blit(text,rect)
            panel=pygame.Surface((245,170),pygame.SRCALPHA)
            panel.fill((4,12,25,155))
            surface.blit(panel,(surface.get_width()-265,24))
            start=int(self.code_scroll)%max(1,len(self.source_lines))
            for index in range(12):
                line=self.source_lines[(start+index)%len(self.source_lines)][:31]
                glyph=self.code_font.render(line,True,(75,210,180))
                surface.blit(glyph,(surface.get_width()-255,34+index*13))
