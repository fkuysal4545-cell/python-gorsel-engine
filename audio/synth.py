import numpy as np,pygame
class SynthEngine:
 def __init__(self,sample_rate=44100,volume=.22):
  self.sample_rate=int(sample_rate);self.volume=float(volume);self.channels=[];self.enabled=True
  try:
   if not pygame.mixer.get_init():pygame.mixer.init(frequency=self.sample_rate,size=-16,channels=2)
   if pygame.mixer.get_init():self.sample_rate=pygame.mixer.get_init()[0]
  except pygame.error:self.enabled=False
 def render_note(self,midi_note,duration=.22):
  n=max(1,int(self.sample_rate*duration));t=np.arange(n,dtype=np.float32)/self.sample_rate;f=440*2**((midi_note-69)/12);wave=np.sin(2*np.pi*f*t);env=np.minimum(np.minimum(np.minimum(1,t/.015),np.maximum(0,(duration-t)/.045)),1);pcm=np.asarray(wave*env*self.volume*32767,np.int16);return pygame.sndarray.make_sound(np.ascontiguousarray(np.column_stack((pcm,pcm))))
 def play(self,midi_note,duration=.22):
  if not self.enabled:return None
  try:
   ch=pygame.mixer.find_channel(True);ch.play(self.render_note(midi_note,duration));self.channels.append(ch);return ch
  except pygame.error:self.enabled=False;return None
 def close(self):
  for c in self.channels:c.stop()
  self.channels.clear()
