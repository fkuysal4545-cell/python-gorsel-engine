import sys
import pygame

class MediaHUD:
    def __init__(self):
        self.title="MEDIA SESSION UNAVAILABLE"
        self.artist="Optional Windows integration"
        self.source="No active session"
        self.available=False
        self.position=0.0
        self.duration=0.0
        self._text_cache={}

    async def refresh_windows(self):
        if sys.platform!="win32":
            return False
        try:
            from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager
            manager=await GlobalSystemMediaTransportControlsSessionManager.request_async()
            sessions=list(manager.get_sessions())
            selected=None
            for session in sessions:
                app_id=str(getattr(session,"source_app_user_model_id","")).lower()
                if "spotify" in app_id:
                    selected=session
                    break
            if selected is None:
                selected=manager.get_current_session()
            if selected is None:
                self.available=False
                self.source="No active session"
                return False
            properties=await selected.try_get_media_properties_async()
            self.title=properties.title or "Unknown title"
            self.artist=properties.artist or "Unknown artist"
            self.source=str(getattr(selected,"source_app_user_model_id","Media session"))
            try:
                timeline=selected.get_timeline_properties()
                self.position=max(0.0,float(timeline.position.total_seconds()))
                self.duration=max(0.0,float(timeline.end_time.total_seconds()))
            except Exception:
                self.position=0.0
                self.duration=0.0
            self.available=True
            return True
        except Exception:
            self.available=False
            return False

    def _text(self,font,text,color):
        key=(font.get_height(),str(text),tuple(color))
        if key not in self._text_cache:
            self._text_cache[key]=font.render(str(text),True,color)
            if len(self._text_cache)>32:self._text_cache.clear();self._text_cache[key]=font.render(str(text),True,color)
        return self._text_cache[key]

    def draw(self,surface,font=None,lyric=""):
        try:
            from assets.download_fonts import pygame_font
            font=font or pygame_font("Inter-Medium.ttf",16)
            mono=pygame_font("JetBrainsMono-Regular.ttf",11)
        except Exception:
            font=font or pygame.font.Font(None,18)
            mono=pygame.font.Font(None,13)
        width=max(230,min(340,surface.get_width()-28))
        height=112
        rect=pygame.Rect(surface.get_width()-width-14,surface.get_height()-height-14,width,height)
        try:
            import cv2
            frame=pygame.surfarray.array3d(surface).transpose(1,0,2)
            crop=frame[rect.top:rect.bottom,rect.left:rect.right]
            blurred=cv2.GaussianBlur(crop,(0,0),12.0)
            pygame.surfarray.blit_array(surface.subsurface(rect),blurred.transpose(1,0,2))
        except Exception:
            pass
        panel=pygame.Surface(rect.size,pygame.SRCALPHA)
        panel.fill((7,12,24,190))
        pygame.draw.rect(panel,(80,190,205,95),panel.get_rect(),1,border_radius=12)
        pygame.draw.line(panel,(90,225,220,160),(12,1),(width-12,1),1)
        surface.blit(panel,rect)
        status="SPOTIFY  /  NOW PLAYING" if self.available else "MEDIA SESSION OFFLINE"
        surface.blit(self._text(mono,status,(100,220,205)),(rect.x+14,rect.y+9))
        title_surface=self._text(font,self.title,(240,246,252))
        artist_surface=self._text(mono,self.artist,(155,185,205))
        max_text=width-28
        if title_surface.get_width()>max_text:
            title_surface=pygame.transform.smoothscale(title_surface,(max_text,title_surface.get_height()))
        if artist_surface.get_width()>max_text:
            artist_surface=pygame.transform.smoothscale(artist_surface,(max_text,artist_surface.get_height()))
        surface.blit(title_surface,(rect.x+14,rect.y+29))
        surface.blit(artist_surface,(rect.x+14,rect.y+52))
        lyric_text=str(lyric or "Senkronize söz bekleniyor")[:58]
        lyric_surface=self._text(font,lyric_text,(120,238,226) if lyric else (125,150,168))
        if lyric_surface.get_width()>max_text:
            lyric_surface=pygame.transform.smoothscale(lyric_surface,(max_text,lyric_surface.get_height()))
        surface.blit(lyric_surface,(rect.x+14,rect.y+75))
        bar=pygame.Rect(rect.x+14,rect.bottom-9,width-28,3)
        pygame.draw.rect(surface,(45,62,78),bar,border_radius=2)
        if self.duration>0:
            progress=max(0.0,min(1.0,self.position/self.duration))
            fill=bar.copy()
            fill.width=int(bar.width*progress)
            if fill.width>0:
                pygame.draw.rect(surface,(70,220,205),fill,border_radius=2)
        else:
            pygame.draw.rect(surface,(70,220,205),pygame.Rect(bar.x,bar.y,max(18,bar.width//5),3),border_radius=2)
