import sys,pygame
class MediaHUD:
 def __init__(self):self.title="MEDIA SESSION UNAVAILABLE";self.artist="Optional Windows integration";self.available=False
 async def refresh_windows(self):
  if sys.platform!="win32":return False
  try:
   from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager
   m=await GlobalSystemMediaTransportControlsSessionManager.request_async();s=m.get_current_session()
   if s is None:return False
   p=await s.try_get_media_properties_async();self.title=p.title or "Unknown";self.artist=p.artist or "Unknown";self.available=True;return True
  except Exception:self.available=False;return False
 def draw(self,surface,font=None):
  font=font or pygame.font.Font(None,18);w=min(330,surface.get_width()-24);r=pygame.Rect(surface.get_width()-w-12,surface.get_height()-62,w,50);panel=pygame.Surface(r.size,pygame.SRCALPHA);panel.fill((12,16,30,190));surface.blit(panel,r);surface.blit(font.render(self.title[:42],True,(235,245,255)),(r.x+10,r.y+7));surface.blit(font.render(self.artist[:46],True,(120,210,235)),(r.x+10,r.y+27))
