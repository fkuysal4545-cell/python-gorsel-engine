import shutil
import subprocess
import wave
import os
from pathlib import Path
import numpy as np
from core.ffmpeg_utils import get_ffmpeg_exe

class VideoExporter:
    def __init__(self, width=1080, height=1920, fps=60, output_dir="renders"):
        self.width=int(width); self.height=int(height); self.fps=int(fps)
        self.output_dir=Path(output_dir); self.process=None; self.writer=None
        self.path=None; self.video_path=None; self.audio_path=None; self.frames=0
        self.backend=None; self.ffmpeg=get_ffmpeg_exe(); self.audio_file=None
        self._export_surface=None
        self._scaled_surface=None
        self._frame_buffer=np.empty((self.height,self.width,3),dtype=np.uint8)
        if min(self.width,self.height,self.fps)<=0: raise ValueError("invalid export profile")

    def start(self, filename="showcase.mp4", audio_capture=None):
        import pygame
        if self._export_surface is None:
            self._export_surface=pygame.Surface((self.width,self.height)).convert()
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.path=self.output_dir/filename
        self.video_path=self.output_dir/(self.path.stem+".video.mp4")
        self.audio_path=self.output_dir/(self.path.stem+".audio.wav")
        if self.ffmpeg:
            self.process=subprocess.Popen([self.ffmpeg,"-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{self.width}x{self.height}","-r",str(self.fps),"-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","19","-threads","0","-pix_fmt","yuv420p",str(self.video_path)],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            self.backend="ffmpeg"
        else:
            import cv2
            self.writer=cv2.VideoWriter(str(self.video_path),cv2.VideoWriter_fourcc(*"mp4v"),self.fps,(self.width,self.height))
            if not self.writer.isOpened(): raise RuntimeError("OpenCV MP4 writer unavailable")
            self.backend="opencv"
        self.audio_file=wave.open(str(self.audio_path),"wb")
        self.audio_file.setnchannels(1); self.audio_file.setsampwidth(2); self.audio_file.setframerate(44100)
        self.audio_capture=audio_capture
        self._audio_was_running=False
        self._previous_audio_callback=None
        if audio_capture is not None:
            self._audio_was_running=bool(getattr(audio_capture,"running",False))
            self._previous_audio_callback=getattr(audio_capture,"callback",None)
            def combined(samples,rate):
                if self._previous_audio_callback is not None:
                    self._previous_audio_callback(samples,rate)
                self._write_audio(samples,rate)
            audio_capture.callback=combined
            if not self._audio_was_running:
                audio_capture.start()
        return self.path

    def _write_audio(self, samples, samplerate):
        if self.audio_file is None or int(samplerate)!=44100: return
        data=np.clip(np.asarray(samples,dtype=np.float32),-1,1)
        pcm=(data*32767).astype("<i2").tobytes()
        try: self.audio_file.writeframesraw(pcm)
        except Exception: pass

    def write(self, surface):
        import pygame
        if self.path is None: raise RuntimeError("exporter not started")
        image=self._export_surface
        image.fill((0,0,0))
        scale=min(self.width/surface.get_width(),self.height/surface.get_height())
        size=(max(1,round(surface.get_width()*scale)),max(1,round(surface.get_height()*scale)))
        if self._scaled_surface is None or self._scaled_surface.get_size()!=size:
            self._scaled_surface=pygame.Surface(size).convert()
        pygame.transform.smoothscale(surface,size,self._scaled_surface)
        image.blit(self._scaled_surface,self._scaled_surface.get_rect(center=image.get_rect().center))
        pixels=pygame.surfarray.pixels3d(image)
        np.copyto(self._frame_buffer,pixels.transpose(1,0,2))
        del pixels
        frame=self._frame_buffer
        if self.backend=="ffmpeg":
            if self.process.poll() is not None: raise RuntimeError("FFmpeg video process exited")
            self.process.stdin.write(frame.tobytes())
        else:
            import cv2
            self.writer.write(cv2.cvtColor(frame,cv2.COLOR_RGB2BGR))
        self.frames+=1

    def close(self):
        if self.path is None: return None
        if self.audio_capture is not None:
            if not self._audio_was_running:
                self.audio_capture.stop()
            self.audio_capture.callback=self._previous_audio_callback
            self.audio_capture=None
        if self.audio_file is not None:
            self.audio_file.close(); self.audio_file=None
        if self.process is not None:
            self.process.stdin.close()
            code=self.process.wait(); self.process=None
            if code: raise RuntimeError(f"FFmpeg video encode failed with exit code {code}")
        if self.writer is not None:
            self.writer.release(); self.writer=None
        result=self.path
        if self.ffmpeg and self.frames:
            duration=self.frames/self.fps
            command=[self.ffmpeg,"-y","-i",str(self.video_path),"-i",str(self.audio_path),"-t",f"{duration:.6f}","-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","192k","-af","aresample=async=1:first_pts=0","-shortest",str(self.path)]
            mux=subprocess.run(command,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            if mux.returncode:
                shutil.copy2(self.video_path,self.path)
                self.mux_error=mux.stderr.decode("utf-8","replace")[-1200:]
            else:
                self.mux_error=None
            try: self.video_path.unlink()
            except OSError: pass
            if mux.returncode==0:
                try: self.audio_path.unlink()
                except OSError: pass
        else:
            self.mux_error="FFmpeg unavailable; audio remains as WAV sidecar"
            result=self.video_path
        self.path=None
        if os.name=="nt":
            try: os.startfile(str(self.output_dir.resolve()))
            except OSError: pass
        return result
