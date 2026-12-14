import io
import json
import queue
import re
import shutil
import subprocess
import threading
from pathlib import Path

import numpy as np
import pygame
from core.ffmpeg_utils import get_ffmpeg_exe
from PIL import Image, ImageOps

class WallpaperPublisher:
    def __init__(self, output_root="wallpaper_release", width=1920, height=1080, fps=60, duration=12.0, crossfade_seconds=1.5):
        self.output_root=Path(output_root)
        self.width=int(width)
        self.height=int(height)
        self.fps=int(fps)
        self.duration=float(duration)
        self.crossfade_seconds=float(crossfade_seconds)
        if min(self.width,self.height,self.fps)<=0 or self.duration<=0 or self.crossfade_seconds<=0:
            raise ValueError("invalid wallpaper export profile")
        if self.crossfade_seconds*2>=self.duration:
            raise ValueError("crossfade must be shorter than half the clip")
        self.state="idle"
        self.status="Ready"
        self.error=None
        self.release_path=None
        self.frames=[]
        self.elapsed=0.0
        self.capture_accumulator=0.0
        self._thread=None
        self._capture_queue=None
        self._lock=threading.Lock()
        self.manual=False

    @staticmethod
    def slugify(value):
        value=re.sub(r"(?<!^)(?=[A-Z])","_",str(value).strip())
        text=re.sub(r"[^a-zA-Z0-9_-]+","_",value).strip("_").lower()
        text=re.sub(r"_+","_",text)
        return text or "creative_scene"

    @staticmethod
    def crossfade_frames(frames, blend_count):
        source=[np.asarray(frame,dtype=np.uint8) for frame in frames]
        if len(source)<3:
            raise ValueError("at least three frames are required")
        count=int(blend_count)
        if count<1 or count*2>=len(source):
            raise ValueError("invalid crossfade frame count")
        tail=source[-count:]
        head=source[:count]
        blend=[]
        for index,(last_frame,first_frame) in enumerate(zip(tail,head)):
            amount=index/max(1,count-1)
            blend.append(np.rint(last_frame.astype(np.float32)*(1.0-amount)+first_frame.astype(np.float32)*amount).clip(0,255).astype(np.uint8))
        return source[count:-count]+blend

    @staticmethod
    def project_metadata(title, filename="wallpaper.mp4"):
        return {
            "file":filename,
            "title":str(title),
            "type":"video",
            "tags":["Cyberpunk","Retro","Audio Responsive","Abstract"],
            "general":{"properties":{"schemecolor":{"order":0,"text":"ui_browse_properties_scheme_color","type":"color","value":"0.0 0.0 0.0"}}},
            "preview":"preview.gif",
            "description":"Created with Phlox Visual Studio.",
            "author":"Phlox"
        }

    def start(self, scene_name, manual=False):
        with self._lock:
            if self.state in ("capturing","processing"):
                raise RuntimeError("wallpaper publication is already active")
            self.frames=[]
            self.manual=bool(manual)
            self.elapsed=0.0
            self.capture_accumulator=0.0
            self.error=None
            self.release_path=None
            self.scene_name=str(scene_name)
            self.state="capturing"
            self.status=f"Capturing {self.duration:.0f}s at {self.fps} FPS"
            self._capture_queue=queue.Queue(maxsize=12)
            self._thread=threading.Thread(target=self._capture_worker,args=(self.scene_name,),name="wallpaper-publisher",daemon=True)
            self._thread.start()
        return True

    def _encode_capture(self, raw, size):
        image=Image.frombytes("RGB",size,raw)
        image=ImageOps.fit(image,(self.width,self.height),method=Image.Resampling.LANCZOS)
        buffer=io.BytesIO()
        image.save(buffer,format="JPEG",quality=78,optimize=False)
        return buffer.getvalue()

    def _capture_worker(self, scene_name):
        while True:
            item=self._capture_queue.get()
            if item is None:
                break
            raw,size=item
            payload=self._encode_capture(raw,size)
            with self._lock:
                self.frames.append(payload)
        with self._lock:
            if self.state=="cancelled":
                self.frames.clear()
                return
            if not self.frames:
                self.error="No frames were captured"
                self.state="error"
                self.status=self.error
                return
            expected=max(3,len(self.frames)) if self.manual else max(3,int(round(self.duration*self.fps)))
            while len(self.frames)<expected:
                self.frames.append(self.frames[-1])
            frames=self.frames[:expected]
            self.frames=frames
            self.status="Encoding seamless MP4 and preview GIF"
        self._build_release(scene_name,frames)

    def capture(self, surface, dt):
        with self._lock:
            if self.state!="capturing":
                return False
            self.elapsed+=max(0.0,float(dt))
            self.capture_accumulator+=max(0.0,float(dt))
            interval=1.0/self.fps
            captures=0
            while self.capture_accumulator>=interval and self.elapsed<=self.duration+interval and captures<4:
                raw=pygame.image.tostring(surface,"RGB")
                try:
                    self._capture_queue.put_nowait((raw,surface.get_size()))
                except queue.Full:
                    pass
                self.capture_accumulator-=interval
                captures+=1
            if not self.manual and self.elapsed>=self.duration:
                self.state="processing"
                self.status="Finishing frame queue and encoding"
                self._capture_queue.put(None)
        return True

    def stop(self):
        with self._lock:
            if self.state!="capturing":
                return False
            self.state="processing"
            self.status="Finishing manual capture"
            queue_ref=self._capture_queue
        queue_ref.put(None)
        return True

    def _decode(self, payload):
        with Image.open(io.BytesIO(payload)) as image:
            image=image.convert("RGB").resize((self.width,self.height),Image.Resampling.LANCZOS)
            return np.asarray(image,dtype=np.uint8)

    def _loop_frames(self, payloads):
        count=min(int(round(self.crossfade_seconds*self.fps)),max(1,(len(payloads)-1)//2))
        first=[self._decode(payloads[i]) for i in range(count)]
        last=[self._decode(payloads[len(payloads)-count+i]) for i in range(count)]
        for index in range(count,len(payloads)-count):
            yield self._decode(payloads[index])
        for index,(tail,head) in enumerate(zip(last,first)):
            alpha=index/max(1,count-1)
            yield np.rint(tail.astype(np.float32)*(1.0-alpha)+head.astype(np.float32)*alpha).clip(0,255).astype(np.uint8)

    def _write_mp4(self, path, frames):
        ffmpeg=get_ffmpeg_exe()
        if ffmpeg:
            command=[ffmpeg,"-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{self.width}x{self.height}","-r",str(self.fps),"-i","-","-an","-c:v","libx264","-preset","medium","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(path)]
            process=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            try:
                for frame in frames:
                    process.stdin.write(np.ascontiguousarray(frame).tobytes())
                process.stdin.close()
                code=process.wait()
            except Exception:
                process.kill()
                process.wait()
                raise
            if code:
                raise RuntimeError(f"FFmpeg video encode failed ({code})")
            return
        import cv2
        writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*"mp4v"),self.fps,(self.width,self.height))
        if not writer.isOpened():
            raise RuntimeError("MP4 encoder unavailable; install FFmpeg or OpenCV codecs")
        try:
            for frame in frames:
                writer.write(cv2.cvtColor(frame,cv2.COLOR_RGB2BGR))
        finally:
            writer.release()

    def _write_preview(self, path, payloads):
        sample_step=max(1,int(round(self.fps/12)))
        images=[]
        for index in range(0,len(payloads),sample_step):
            frame=self._decode(payloads[index])
            image=Image.fromarray(frame).resize((480,270),Image.Resampling.LANCZOS)
            images.append(image.quantize(colors=128,method=Image.Quantize.MEDIANCUT))
        if not images:
            raise RuntimeError("preview frame extraction failed")
        images[0].save(path,save_all=True,append_images=images[1:],duration=max(40,int(1000*sample_step/self.fps)),loop=0,optimize=True)
        if path.stat().st_size>20*1024*1024:
            smaller=[image.resize((320,180),Image.Resampling.LANCZOS) for image in images]
            smaller[0].save(path,save_all=True,append_images=smaller[1:],duration=max(40,int(1000*sample_step/self.fps)),loop=0,optimize=True)
        if path.stat().st_size>20*1024*1024:
            raise RuntimeError("preview.gif exceeds the 20 MB Workshop limit")

    def _build_release(self, scene_name, payloads):
        try:
            folder=self.output_root/self.slugify(scene_name)
            folder.mkdir(parents=True,exist_ok=True)
            video_path=folder/"wallpaper.mp4"
            preview_path=folder/"preview.gif"
            metadata_path=folder/"project.json"
            self._write_mp4(video_path,self._loop_frames(payloads))
            self._write_preview(preview_path,payloads)
            title=re.sub(r"(?<!^)(?=[A-Z])"," ",str(scene_name)).replace("_"," ").replace("."," ").strip().title()
            metadata=self.project_metadata(title,video_path.name)
            metadata_path.write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding="utf-8")
            if __import__("os").name=="nt":
                try: __import__("os").startfile(str(folder.resolve()))
                except OSError: pass
            with self._lock:
                self.release_path=folder
                self.state="complete"
                self.status=f"Ready: {folder}"
        except Exception as exc:
            with self._lock:
                self.error=f"{type(exc).__name__}: {exc}"
                self.state="error"
                self.status=self.error

    def poll(self):
        with self._lock:
            progress=min(100,int(self.elapsed/max(0.001,self.duration)*100)) if self.duration else 0
            return {"state":self.state,"status":self.status,"error":self.error,"release_path":str(self.release_path) if self.release_path else None,"captured_frames":len(self.frames),"progress":progress}

    def close(self, wait=False):
        queue_ref=None
        with self._lock:
            if self.state=="capturing":
                self.state="cancelled"
                self.status="Capture cancelled"
                self.frames.clear()
                queue_ref=self._capture_queue
            thread=self._thread
        if queue_ref is not None:
            queue_ref.put(None)
        if wait and thread and thread.is_alive():
            thread.join()
