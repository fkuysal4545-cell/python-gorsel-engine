import re
import threading
import time
import math
import pygame

_TIMESTAMP=re.compile(r"\[(\d{1,2}):(\d{2})(?:[.:](\d{1,3}))?\](.*)")

def parse_lrc(text):
    rows=[]
    for line in str(text).splitlines():
        match=_TIMESTAMP.search(line)
        if match:
            minutes,seconds,fraction,lyric=match.groups()
            rows.append((int(minutes)*60+int(seconds)+(float("0."+fraction) if fraction else 0.0),lyric.strip()))
    return sorted(rows,key=lambda item:item[0])

class LyricsHUD:
    def __init__(self):
        self.enabled=False;self.track="";self.lines=[];self.current="";self.error=None;self._thread=None;self._lock=threading.Lock();self._stop=threading.Event();self._started=time.monotonic();self._particles=[];self._last_index=-1;self._render_cache={}
    def set_track(self,title,artist=""):
        key=f"{artist} {title}".strip()
        if not key or key==self.track:return
        self.track=key;self.lines=[];self.current="";self._started=time.monotonic();self._last_index=-1
        if self._thread and self._thread.is_alive():self._stop.set()
        self._stop=threading.Event();self._thread=threading.Thread(target=self._fetch,args=(key,),daemon=True,name="lyrics-fetch");self._thread.start()
    def _fetch(self,key):
        try:
            import syncedlyrics
            parsed=parse_lrc(syncedlyrics.search(key) or "")
            with self._lock:self.lines=parsed;self.error=None if parsed else "Senkronize söz bulunamadı"
        except Exception as exc:
            with self._lock:self.lines=[];self.error=f"{type(exc).__name__}: {exc}"
    def update(self,dt,energy=0.0,playback_seconds=None):
        if not self.enabled:return
        now=float(playback_seconds) if playback_seconds is not None else time.monotonic()-self._started
        with self._lock:lines=list(self.lines)
        index=-1
        for i,(stamp,_) in enumerate(lines):
            if stamp<=now:index=i
            else:break
        if index>=0 and index!=self._last_index:
            self.current=lines[index][1];self._last_index=index
            for i in range(min(90,max(18,len(self.current)*2))):
                angle=i*2.399963;self._particles.append([0.0,0.0,math.cos(angle)*(.5+i%5),math.sin(angle)*(.5+i%5),1.0])
        for p in self._particles:p[0]+=p[2]*dt*24;p[1]+=p[3]*dt*24;p[4]-=dt*(.45+energy*.9)
        self._particles=[p for p in self._particles if p[4]>0][-240:]
    def draw(self,surface,font=None,energy=0.0):
        if not self.enabled:return
        font=font or pygame.font.Font(None,34);center=(surface.get_width()//2,surface.get_height()-100)
        for x,y,vx,vy,life in self._particles:pygame.draw.circle(surface,(75,220,230),(int(center[0]+x),int(center[1]+y)),max(1,int(2+life*2)))
        if self.current:
            key=(self.current,32)
            if key not in self._render_cache:
                f=pygame.font.Font(None,32)
                image=f.render(self.current,True,(225,250,255))
                shadow=f.render(self.current,True,(15,90,110))
                self._render_cache[key]=(image,shadow)
                if len(self._render_cache)>64:
                    self._render_cache.clear()
                    self._render_cache[key]=(image,shadow)
            image,shadow=self._render_cache[key]
            rect=image.get_rect(center=center)
            surface.blit(shadow,(rect.x+3,rect.y+3))
            surface.blit(image,rect)
        elif self.error:
            key=("LYRICS: "+self.error[:60],22)
            if key not in self._render_cache:
                self._render_cache[key]=pygame.font.Font(None,22).render(key[0],True,(130,180,190))
            surface.blit(self._render_cache[key],(24,surface.get_height()-100))
    def close(self):
        self._stop.set()
        if self._thread and self._thread.is_alive():self._thread.join(.2)
