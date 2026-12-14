import sys
import pygame

class MediaHUD:
    def __init__(self):
        self.title="MEDIA SESSION UNAVAILABLE"
        self.artist="Optional Windows integration"
        self.source="No active session"
        self.available=False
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

    def draw(self,surface,font=None):
        font=font or pygame.font.Font(None,18)
        width=max(120,min(330,surface.get_width()-24))
        rect=pygame.Rect(surface.get_width()-width-12,surface.get_height()-72,width,60)
        panel=pygame.Surface(rect.size,pygame.SRCALPHA)
        panel.fill((12,16,30,190))
        surface.blit(panel,rect)
        status="SPOTIFY / MEDIA" if self.available else "MEDIA SESSION OFFLINE"
        surface.blit(self._text(font,status,(100,220,190)),(rect.x+10,rect.y+5))
        surface.blit(self._text(font,self.title[:40],(235,245,255)),(rect.x+10,rect.y+24))
        surface.blit(self._text(font,self.artist[:42],(120,210,235)),(rect.x+10,rect.y+42))
