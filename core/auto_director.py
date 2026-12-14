import math

class AutoDirector:
    def __init__(self):
        self.enabled=False;self.zoom=1.0;self.camera_angle=0.0;self.glitch=0.0;self.tunnel=0.0;self.particle_speed=1.0;self._drop=0.0
    def update(self,dt,stems):
        drums=float(stems.get("drums",0));bass=float(stems.get("bass",0));vocals=float(stems.get("vocals",0));melody=float(stems.get("melody",0))
        if not self.enabled:targets=(1.0,0.0,0.0,1.0)
        else:
            intensity=min(1.0,drums*.65+bass*.55);self._drop=max(0.0,self._drop-dt*1.8)
            if intensity>.72:self._drop=1.0
            targets=(1+.08*(1-intensity)+.16*self._drop,min(1.0,drums*.8+self._drop*.9),min(1.0,intensity),.7+melody*1.9)
            self.camera_angle+=dt*(.12+vocals*.4+intensity*.8)
        smooth=1-math.exp(-dt*3.5)
        self.zoom+=(targets[0]-self.zoom)*smooth;self.glitch+=(targets[1]-self.glitch)*smooth;self.tunnel+=(targets[2]-self.tunnel)*smooth;self.particle_speed+=(targets[3]-self.particle_speed)*smooth
        return self.snapshot()
    def snapshot(self):
        return {"zoom":self.zoom,"camera_angle":self.camera_angle,"glitch":self.glitch,"tunnel":self.tunnel,"particle_speed":self.particle_speed}
