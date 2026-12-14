import numpy as np

def apply_pixel_sort(frame_rgb,beat_level,threshold=140):
    frame=np.asarray(frame_rgb)
    if frame.ndim!=3 or frame.shape[2]<3:raise ValueError("frame_rgb must be HxWxRGB")
    if float(beat_level)<.25:return frame
    out=np.ascontiguousarray(frame[...,:3]).copy()
    lum=.299*out[...,0]+.587*out[...,1]+.114*out[...,2]
    mask=lum>float(threshold)
    shift=int(max(0,float(beat_level))*28)
    if shift>1:out[mask]=np.roll(out,shift,axis=0)[mask]
    return out
