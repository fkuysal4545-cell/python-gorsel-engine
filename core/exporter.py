import shutil,subprocess
from pathlib import Path
import numpy as np
class VideoExporter:
 def __init__(self,width=1080,height=1920,fps=60,output_dir="renders"):
  self.width=int(width);self.height=int(height);self.fps=int(fps);self.output_dir=Path(output_dir);self.process=None;self.writer=None;self.path=None;self.frames=0
  if min(self.width,self.height,self.fps)<=0:raise ValueError("invalid export profile")
 def start(self,filename="showcase.mp4"):
  self.output_dir.mkdir(parents=True,exist_ok=True);self.path=self.output_dir/filename;ff=shutil.which("ffmpeg")
  if ff:self.process=subprocess.Popen([ff,"-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{self.width}x{self.height}","-r",str(self.fps),"-i","-","-an","-c:v","libx264","-preset","medium","-crf","18","-pix_fmt","yuv420p",str(self.path)],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);self.backend="ffmpeg"
  else:
   import cv2
   self.writer=cv2.VideoWriter(str(self.path),cv2.VideoWriter_fourcc(*"mp4v"),self.fps,(self.width,self.height))
   if not self.writer.isOpened():raise RuntimeError("OpenCV MP4 writer unavailable")
   self.backend="opencv"
  return self.path
 def write(self,surface):
  import pygame
  if self.path is None:raise RuntimeError("exporter not started")
  im=pygame.transform.smoothscale(surface,(self.width,self.height));frame=np.ascontiguousarray(np.transpose(pygame.surfarray.array3d(im),(1,0,2)))
  if self.backend=="ffmpeg":self.process.stdin.write(frame.tobytes())
  else:
   import cv2
   self.writer.write(cv2.cvtColor(frame,cv2.COLOR_RGB2BGR))
  self.frames+=1
 def close(self):
  if self.process:
   self.process.stdin.close();code=self.process.wait();self.process=None
   if code:raise RuntimeError(f"FFmpeg exit {code}")
  if self.writer:self.writer.release();self.writer=None
  p=self.path;self.path=None;return p
