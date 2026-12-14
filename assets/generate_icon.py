import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

def create_icon(path=None):
    target=Path(path) if path else Path(__file__).resolve().parent/"phlox_icon.ico"
    target.parent.mkdir(parents=True,exist_ok=True)
    size=512
    image=Image.new("RGBA",(size,size),(5,9,20,255))
    glow=Image.new("RGBA",(size,size),(0,0,0,0))
    draw=ImageDraw.Draw(glow)
    center=size//2
    draw.ellipse((center-172,center-172,center+172,center+172),outline=(0,245,220,90),width=24)
    draw.ellipse((center-118,center-118,center+118,center+118),outline=(150,70,255,90),width=16)
    image=Image.alpha_composite(image,glow.filter(ImageFilter.GaussianBlur(20)))
    draw=ImageDraw.Draw(image)
    points=[]
    for index in range(8):
        angle=-math.pi/2+index*math.pi/4
        radius=178 if index%2==0 else 72
        points.append((center+math.cos(angle)*radius,center+math.sin(angle)*radius))
    draw.polygon(points,fill=(8,24,42,255),outline=(72,255,230,255))
    draw.line(points+[points[0]],fill=(72,255,230,255),width=9,joint="curve")
    draw.ellipse((center-24,center-24,center+24,center+24),fill=(235,255,252,255))
    draw.ellipse((center-11,center-11,center+11,center+11),fill=(20,245,215,255))
    image.save(target,format="ICO",sizes=[(256,256),(64,64),(32,32),(16,16)])
    return target

if __name__=="__main__":
    print(create_icon())
