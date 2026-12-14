from functools import lru_cache
import numpy as np

THEMES=(
("Orijinal (Temasız)",None,None,1.0,1.0),
("Blade Runner 2049",(0.08,0.42,0.62),(0.95,0.47,0.18),1.08,1.05),
("The Batman Noir",(0.10,0.13,0.20),(0.82,0.78,0.68),1.28,.78),
("John Wick Neon",(0.08,0.34,0.52),(0.72,0.18,0.48),1.16,1.12),
("Dune (Arrakis)",(0.42,0.24,0.10),(0.95,0.70,0.38),1.12,.94),
("Cyberpunk Edgerunners",(0.12,0.18,0.72),(0.92,0.20,0.42),1.18,1.2),
("Matrix Reloaded",(0.02,0.20,0.08),(0.38,0.92,0.34),1.18,.82),
("Ghost of Tsushima",(0.20,0.30,0.24),(0.90,0.52,0.26),1.12,.96),
("Amber CRT",(0.22,0.10,0.02),(1.0,.62,.20),1.12,.78),
("Blood Moon",(.18,.015,.035),(.92,.18,.20),1.2,.96),
("Vaporwave Sunset",(.22,.10,.52),(.98,.40,.72),1.1,1.12),
("Arctic Frost",(.08,.22,.42),(.72,.92,1.0),1.12,.9),
("Retro GameBoy",(.05,.20,.12),(.66,.82,.30),1.05,.75),
("Solar Flare",(.28,.08,.015),(1.0,.68,.18),1.15,1.08),
("Midnight Synth",(.10,.08,.32),(.58,.40,1.0),1.15,1.1),\n("Oppenheimer IMAX",(.24,.12,.06),(.92,.68,.38),1.22,.92),\n("Sin City Noir",(.06,.06,.06),(.88,.88,.88),1.35,.82),
)

@lru_cache(maxsize=20)
def build_lut(name,size=33):
    entry=next((x for x in THEMES if x[0]==name),None)
    if entry is None:raise KeyError(name)
    axis=np.linspace(0,1,int(size),dtype=np.float32);r,g,b=np.meshgrid(axis,axis,axis,indexing="ij")
    rgb=np.stack((r,g,b),axis=-1)
    if entry[1] is None:return rgb
    shadow=np.asarray(entry[1],np.float32);highlight=np.asarray(entry[2],np.float32)
    lum=rgb.mean(axis=-1)
    contrast=np.clip((rgb-.5)*entry[3]+.5,0,1)
    filmic=(contrast*(2.51*contrast+.03))/(contrast*(2.43*contrast+.59)+.14)
    filmic=np.clip(filmic,0,1)
    shadow_weight=np.clip((.58-lum)/.58,0,1)**1.35
    high_weight=np.clip((lum-.42)/.58,0,1)**1.25
    graded=filmic*(1-shadow_weight[...,None]*.38-high_weight[...,None]*.12)
    graded+=shadow*shadow_weight[...,None]*.34+highlight*high_weight[...,None]*.22
    gray=graded.mean(axis=-1,keepdims=True)
    graded=gray+(graded-gray)*entry[4]
    return np.clip(graded,0,1).astype(np.float32)

def apply_lut(frame,name):
    src=np.asarray(frame)
    if src.ndim!=3 or src.shape[2]<3:raise ValueError("frame must be HxWxRGB")
    if name=="Orijinal (Temasız)":return np.ascontiguousarray(src[...,:3],dtype=np.uint8)
    lut=build_lut(name,33);p=np.asarray(src[...,:3],np.float32)/255*32
    low=np.floor(p).astype(np.int16);high=np.minimum(low+1,32);f=p-low
    out=np.zeros_like(p)
    for ri,wr in ((0,1-f[:,:,0]),(1,f[:,:,0])):
        for gi,wg in ((0,1-f[:,:,1]),(1,f[:,:,1])):
            for bi,wb in ((0,1-f[:,:,2]),(1,f[:,:,2])):
                out+=lut[low[:,:,0] if ri==0 else high[:,:,0],low[:,:,1] if gi==0 else high[:,:,1],low[:,:,2] if bi==0 else high[:,:,2]]*(wr*wg*wb)[:,:,None]
    return np.clip(out*255,0,255).astype(np.uint8)
