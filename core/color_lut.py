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
("Midnight Synth",(.10,.08,.32),(.58,.40,1.0),1.15,1.1),
("Oppenheimer IMAX",(.24,.12,.06),(.92,.68,.38),1.22,.92),
("Sin City Noir",(.06,.06,.06),(.88,.88,.88),1.35,.82),
)

@lru_cache(maxsize=20)
def build_channel_luts(name):
    entry=next((x for x in THEMES if x[0]==name),None)
    if entry is None:
        raise KeyError(name)
    values=np.arange(256,dtype=np.float32)/255.0
    if entry[1] is None:
        identity=np.arange(256,dtype=np.uint8)
        return identity,identity,identity
    shadow=np.asarray(entry[1],dtype=np.float32)
    highlight=np.asarray(entry[2],dtype=np.float32)
    channels=[]
    for channel in range(3):
        value=values
        contrast=np.clip((value-.5)*entry[3]+.5,0,1)
        filmic=(contrast*(2.51*contrast+.03))/(contrast*(2.43*contrast+.59)+.14)
        filmic=np.clip(filmic,0,1)
        shadow_weight=np.clip((.58-value)/.58,0,1)**1.35
        high_weight=np.clip((value-.42)/.58,0,1)**1.25
        graded=filmic*(1-shadow_weight*.38-high_weight*.12)
        graded+=shadow[channel]*shadow_weight*.34+highlight[channel]*high_weight*.22
        channels.append(np.clip(graded,0,1)np.clip(graded*255,0,255).round().astype(np.uint8))
    return tuple(channels)


def build_lut(name,size=33):
    if int(size)!=256:
        raise ValueError("The fast cinematic LUT is fixed at 256 entries per channel")
    return build_channel_luts(name)


def apply_lut(frame,name):
    src=np.asarray(frame)
    if src.ndim!=3 or src.shape[2]<3:
        raise ValueError("frame must be HxWxRGB")
    if name=="Orijinal (Temasız)":
        return np.ascontiguousarray(src[...,:3],dtype=np.uint8)
    lut_r,lut_g,lut_b=build_channel_luts(name)
    out=np.empty(src.shape[:2]+(3,),dtype=np.uint8)
    out[...,0]=lut_r[src[...,0]]
    out[...,1]=lut_g[src[...,1]]
    out[...,2]=lut_b[src[...,2]]
    return out
