import math
import threading
import numpy as np
import pygame

class SynthEngine:
 PENTATONIC=(0,2,4,7,9)
 MINOR=(0,2,3,5,7,8,10)
 def __init__(self,sample_rate=44100,duration=.22,volume=.28,scale="pentatonic",root_midi=60,channels=16):
  self.sample_rate=int(sample_rate);self.duration=float(duration);self.volume=float(volume);self.root_midi=int(root_midi)
  if self.sample_rate<=0 or not math.isfinite(self.duration) or self.duration<=0:raise ValueError("invalid sample rate or duration")
  if not math.isfinite(self.volume) or self.volume<0:raise ValueError("invalid volume")
  self.scale=self.PENTATONIC if scale=="pentatonic" else self.MINOR;self.enabled=False;self.sounds={};self._lock=threading.RLock();self._next_channel=0;self._channel_count=max(1,int(channels));self._owned_channels=[]
  try:
   if pygame.mixer.get_init() is None:pygame.mixer.init(frequency=self.sample_rate,size=-16,channels=1,buffer=512)
   info=pygame.mixer.get_init()
   if info is None:raise pygame.error("Mixer unavailable")
   self.sample_rate=int(info[0]);pygame.mixer.set_num_channels(max(self._channel_count,8));self._channel_count=pygame.mixer.get_num_channels();self.enabled=True
  except pygame.error:self.enabled=False
 def midi_frequency(self,note):return 440.*(2.**((int(note)-69)/12.))
 def scale_note(self,index,octave=0):
  shift,degree=divmod(int(index),len(self.scale));return self.root_midi+self.scale[degree]+12*(int(octave)+shift)
 def _build_sound(self,midi_note,energy=1.):
  f=self.midi_frequency(midi_note);n=max(32,int(self.sample_rate*self.duration));t=np.arange(n,dtype=np.float32)/self.sample_rate;phase=2*np.pi*f*t;sine=np.sin(phase);tri=(2/np.pi)*np.arcsin(np.sin(phase));wave=.78*sine+.22*tri
  attack=min(.018,self.duration*.2);release=min(.09,self.duration*.45);env=np.ones(n,np.float32);ac=max(1,int(attack*self.sample_rate));rc=max(1,int(release*self.sample_rate));env[:ac]=np.linspace(0,1,ac,dtype=np.float32);env[-rc:]=np.linspace(1,0,rc,dtype=np.float32)
  pcm=np.asarray(np.clip(wave*env*self.volume*np.clip(energy,.15,1.8),-1,1)*32767,np.int16);info=pygame.mixer.get_init();channels=info[2] if info else 1
  if channels>1:pcm=np.repeat(pcm[:,None],channels,axis=1)
  return pygame.sndarray.make_sound(pcm.copy())
 def play_note(self,midi_note,energy=1.):
  if not self.enabled:return False
  energy=float(energy)
  if not math.isfinite(energy):return False
  key=(int(midi_note),round(energy,1))
  with self._lock:
   try:
    sound=self.sounds.get(key)
    if sound is None:sound=self._build_sound(key[0],key[1]);self.sounds[key]=sound
    channel=pygame.mixer.Channel(self._next_channel%self._channel_count)
    if channel not in self._owned_channels:self._owned_channels.append(channel)
    self._next_channel+=1;channel.play(sound);return True
   except pygame.error:return False
 def play(self,midi_note,duration=None):return self.play_note(midi_note,1.)
 def play_collision(self,collision_index=0,energy=1.):
  note=self.scale_note(collision_index);played=self.play_note(note,energy);self.play_note(note+12,float(energy)*.22);return played
 def render_note(self,midi_note,duration=None):
  old=self.duration
  if duration is not None:self.duration=float(duration)
  try:return self._build_sound(midi_note,1.)
  finally:self.duration=old
 def close(self):
  with self._lock:
   for channel in self._owned_channels:
    try:channel.stop()
    except pygame.error:pass
   self._owned_channels.clear();self.sounds.clear();self.enabled=False
