from __future__ import annotations
from functools import lru_cache
import math
import numpy as np

EFFECTS=("Yağmurlu Pencere Camı","Kim Asendorf Pixel Sorting","3D Derinlik Paralaksı","Bas Şok Dalgası","Canlı Kod Paneli","Sinematik VHS","Kavisli CRT","Renkli ASCII","Bayer Dithering","Ping-Pong Işık Tüneli","GPU Shader","Otomatik Müzik Yönetmeni","Kinetik Şarkı Sözleri","Phlox Filigranı")

def _rgb(frame):
    data=np.asarray(frame)
    if data.ndim!=3 or data.shape[2]<3: raise ValueError("frame must be HxWxRGB")
    return np.ascontiguousarray(data[...,:3],dtype=np.uint8)

def rain_refraction(frame,time_value=0.0,strength=1.0):
    src=_rgb(frame);h,w=src.shape[:2];y,x=np.mgrid[:h,:w].astype(np.float32)
    scale=max(1.0,min(w,h)/720.0);px=x/scale;py=y/scale
    dx=np.zeros((h,w),np.float32);dy=np.zeros_like(dx);mask=np.zeros_like(dx)
    for i in range(max(8,(w*h)//50000)):
        cx=((i*127.1)%max(1,w/scale-32))+16+math.sin(time_value*.7+i)*4
        cy=((i*311.7+time_value*(18+i%7))%max(1,h/scale-32))+16
        rx=5+(i*17)%13;ry=9+(i*23)%22;nx=(px-cx)/rx;ny=(py-cy)/ry
        r=nx*nx+ny*ny;drop=np.exp(-r*3.8).astype(np.float32)
        dx+=-2*nx/rx*drop;dy+=-2*ny/ry*drop;mask=np.maximum(mask,drop)
    try:
        import cv2
        warped=cv2.remap(src,np.clip(x+dx*7*strength,0,w-1),np.clip(y+dy*7*strength,0,h-1),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        return np.clip(warped.astype(np.float32)+np.clip(mask*85,0,85)[...,None]*np.array([.8,.9,1.0]),0,255).astype(np.uint8)
    except ImportError:return src

def depth_parallax(frame,time_value=0.0,amount=.012):
    src=_rgb(frame);h,w=src.shape[:2]
    try:
        import cv2
        gray=cv2.cvtColor(src,cv2.COLOR_RGB2GRAY);depth=cv2.GaussianBlur(gray,(0,0),max(3,min(h,w)*.018)).astype(np.float32)/255
        gx=cv2.Sobel(depth,cv2.CV_32F,1,0,ksize=3);gy=cv2.Sobel(depth,cv2.CV_32F,0,1,ksize=3)
        x,y=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32))
        mx=np.clip(x+gx*amount*w*math.sin(time_value*.42),0,w-1);my=np.clip(y+gy*amount*h*math.cos(time_value*.31),0,h-1)
        return cv2.remap(src,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    except ImportError:return src

def bass_shockwave(frame,phase=0.0,strength=.65):
    src=_rgb(frame);h,w=src.shape[:2]
    if phase<=0:return src
    try:
        import cv2
        y,x=np.mgrid[:h,:w].astype(np.float32);cx=(w-1)*.5;cy=(h-1)*.5;dx=x-cx;dy=y-cy;r=np.sqrt(dx*dx+dy*dy)+1e-5
        ring=np.exp(-((r-phase*max(w,h)*.72)/(max(w,h)*.018+1))**2);scale=1+ring*strength*.035
        mx=np.clip(cx+dx*scale,0,w-1);my=np.clip(cy+dy*scale,0,h-1)
        red=cv2.remap(src[:,:,0],mx+ring*2.2,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        green=cv2.remap(src[:,:,1],mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        blue=cv2.remap(src[:,:,2],mx-ring*2.2,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        return np.stack((red,green,blue),axis=-1)
    except ImportError:return src

def analog_tape(frame,time_value=0.0,strength=.5):
    src=_rgb(frame);h,w=src.shape[:2];shift=max(1,int(1+strength*3));out=src.copy()
    out[:,:,0]=np.roll(src[:,:,0],shift,axis=1);out[:,:,2]=np.roll(src[:,:,2],-shift,axis=1)
    band=int((time_value*83)%max(1,h));out[max(0,band-2):min(h,band+3)]=np.roll(out[max(0,band-2):min(h,band+3)],int(math.sin(time_value*17)*w*.025),axis=1)
    return np.clip(out.astype(np.float32)*(.97+.03*np.sin(np.arange(h,dtype=np.float32)*math.pi)[:,None,None]),0,255).astype(np.uint8)

def curved_crt(frame,curvature=.12):
    src=_rgb(frame);h,w=src.shape[:2]
    try:
        import cv2
        y,x=np.mgrid[:h,:w].astype(np.float32);nx=(x-w*.5)/(w*.5);ny=(y-h*.5)/(h*.5);factor=1+curvature*(nx*nx+ny*ny)
        mx=np.clip(w*.5+nx*factor*w*.5,0,w-1);my=np.clip(h*.5+ny*factor*h*.5,0,h-1)
        warped=cv2.remap(src,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
        return np.clip(warped.astype(np.float32)*(.88+.12*(.5+.5*np.cos(np.arange(h,dtype=np.float32)*math.pi)))[:,None,None],0,255).astype(np.uint8)
    except ImportError:return src

def color_ascii(frame,cell=(6,8),font_path=None):
    from PIL import Image,ImageDraw,ImageFont
    src=_rgb(frame);h,w=src.shape[:2];cw,ch=map(int,cell);cols=max(1,w//cw);rows=max(1,h//ch)
    sample=np.asarray(Image.fromarray(src).resize((cols,rows),Image.Resampling.LANCZOS),dtype=np.uint8)
    lum=sample[:,:,0]*.2126+sample[:,:,1]*.7152+sample[:,:,2]*.0722
    ramp=" .'\u0060^,:;Il!i><~+_-?][}{1)(|\\\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"
    canvas=Image.new("RGB",(w,h),(3,5,9));draw=ImageDraw.Draw(canvas)
    if font_path:
        try:font=ImageFont.truetype(font_path,max(7,cw))
        except OSError:font=ImageFont.load_default()
    else:font=ImageFont.load_default()
    for yy in range(rows):
        for xx in range(cols):
            idx=min(len(ramp)-1,int(lum[yy,xx]/255*(len(ramp)-1)))
            draw.text((xx*cw,yy*ch),ramp[idx],font=font,fill=tuple(int(v) for v in sample[yy,xx]))
    return np.asarray(canvas,dtype=np.uint8)

def bayer_dither(frame,levels=5):
    src=_rgb(frame).astype(np.float32);m=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]],np.float32)/16-.5
    h,w=src.shape[:2];noise=np.tile(m,(h//4+1,w//4+1))[:h,:w,None]*255/max(2,levels*3)
    return np.clip(np.round((src+noise)/255*(levels-1))/(levels-1)*255,0,255).astype(np.uint8)

class FeedbackTunnel:
    def __init__(self,decay=.94,zoom=1.008):self.decay=float(np.clip(decay,0,1));self.zoom=float(max(.9,zoom));self.buffer=None
    def apply(self,frame):
        src=_rgb(frame)
        try:
            import cv2
            h,w=src.shape[:2]
            if self.buffer is None or self.buffer.shape!=src.shape:self.buffer=src.copy()
            matrix=cv2.getRotationMatrix2D((w*.5,h*.5),.08,self.zoom)
            prior=cv2.warpAffine(self.buffer,matrix,(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
            self.buffer=np.clip(src.astype(np.float32)+prior.astype(np.float32)*self.decay,0,255).astype(np.uint8)
            return self.buffer.copy()
        except ImportError:return src

def bloom(frame,strength=.65):
    src=_rgb(frame)
    try:
        import cv2
        bright=np.maximum(src.astype(np.int16).max(axis=2)-150,0).astype(np.uint8);bright=cv2.cvtColor(bright,cv2.COLOR_GRAY2RGB)
        wide=cv2.GaussianBlur(bright,(0,0),9);tight=cv2.GaussianBlur(bright,(0,0),2.2)
        return np.clip(src.astype(np.float32)+wide*strength*.42+tight*strength*.25,0,255).astype(np.uint8)
    except ImportError:return src

class V9ImagePipeline:
    def __init__(self):self.feedback=FeedbackTunnel();self.time=0.0;self.rain_shader=None
    def apply(self,frame,enabled,time_value=0.0,bass=0.0):
        result=_rgb(frame);self.time=float(time_value);active=set(enabled or ())
        if "Yağmurlu Pencere Camı" in active:
            if self.rain_shader is None:
                from effects.raindrop_glass import RainDropGlass
                self.rain_shader=RainDropGlass()
            result=self.rain_shader.render(result,self.time)
        if "Kim Asendorf Pixel Sorting" in active:
            from effects.pixel_sort import apply_pixel_sort
            result=apply_pixel_sort(result,bass)
        if "3D Derinlik Paralaksı" in active:result=depth_parallax(result,self.time)
        if "Bas Şok Dalgası" in active and bass>.55:result=bass_shockwave(result,(self.time*.9)%1.0,bass)
        if "Sinematik VHS" in active:result=analog_tape(result,self.time)
        if "Kavisli CRT" in active:result=curved_crt(result)
        if "Renkli ASCII" in active:result=color_ascii(result)
        if "Bayer Dithering" in active:result=bayer_dither(result)
        if "Ping-Pong Işık Tüneli" in active:result=self.feedback.apply(result)
        else:self.feedback.buffer=None
        if "GPU Bloom" in active:result=bloom(result)
        return result
