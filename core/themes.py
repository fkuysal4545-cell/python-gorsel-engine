THEMES={
"CYBERPUNK":{"label":"Cyberpunk Neon","background":(5,4,18),"primary":(0,238,255),"secondary":(190,35,255),"accent":(245,245,255),"palette":[(5,4,18),(0,238,255),(190,35,255),(245,245,255)]},
"GOTHIC_NOIR":{"label":"Gothic Noir","background":(8,8,12),"primary":(220,220,228),"secondary":(125,20,45),"accent":(255,235,220),"palette":[(8,8,12),(60,60,72),(125,20,45),(230,220,220)]},
"MATRIX":{"label":"Matrix Terminal","background":(0,8,2),"primary":(35,255,70),"secondary":(0,130,35),"accent":(220,255,220),"palette":[(0,8,2),(0,70,20),(0,180,45),(220,255,220)]},
"AMBER_CRT":{"label":"Amber CRT","background":(20,9,3),"primary":(255,166,73),"secondary":(166,77,24),"accent":(255,224,166),"palette":[(20,9,3),(105,42,12),(220,110,32),(255,224,166)]},
"VAPORWAVE":{"label":"Vaporwave Sunset","background":(18,8,42),"primary":(255,120,225),"secondary":(80,220,255),"accent":(255,245,255),"palette":[(18,8,42),(80,40,130),(80,220,255),(255,120,225),(255,245,255)]},
"ARCTIC_FROST":{"label":"Arctic Frost","background":(4,16,30),"primary":(126,221,255),"secondary":(34,103,165),"accent":(239,251,255),"palette":[(4,16,30),(34,103,165),(126,221,255),(239,251,255)]},
"BLOOD_MOON":{"label":"Blood Moon","background":(18,5,9),"primary":(235,48,66),"secondary":(100,15,32),"accent":(255,203,188),"palette":[(18,5,9),(65,10,24),(170,25,43),(255,203,188)]},
"GAMEBOY":{"label":"Retro GameBoy","background":(15,35,25),"primary":(155,188,15),"secondary":(48,98,48),"accent":(202,220,159),"palette":[(15,35,25),(48,98,48),(139,172,15),(202,220,159)]},
"SOLAR_FLARE":{"label":"Solar Flare","background":(26,10,3),"primary":(255,202,54),"secondary":(230,92,25),"accent":(255,238,170),"palette":[(26,10,3),(120,39,12),(230,92,25),(255,202,54),(255,238,170)]},
"MIDNIGHT_SYNTH":{"label":"Midnight Synth","background":(8,8,34),"primary":(160,95,255),"secondary":(55,65,190),"accent":(230,220,255),"palette":[(8,8,34),(35,31,100),(95,70,210),(160,95,255),(230,220,255)]}
}
THEMES["ORIGINAL"]={"label":"Orijinal (Temasız)","background":(8,10,15),"primary":(190,205,218),"secondary":(100,120,140),"accent":(245,248,252),"palette":[(8,10,15),(70,85,100),(160,175,190),(245,248,252)]}
CINEMATIC_THEME_KEYS={
    "Orijinal (Temasız)":"ORIGINAL","Blade Runner 2049":"CYBERPUNK","The Batman Noir":"GOTHIC_NOIR",
    "John Wick Neon":"CYBERPUNK","Dune (Arrakis)":"AMBER_CRT","Matrix Reloaded":"MATRIX",
    "Cyberpunk Edgerunners":"VAPORWAVE","Oppenheimer IMAX":"AMBER_CRT","Sin City Noir":"GOTHIC_NOIR",
    "Ghost of Tsushima":"GOTHIC_NOIR","Amber CRT":"AMBER_CRT","Blood Moon":"BLOOD_MOON",
    "Vaporwave Sunset":"VAPORWAVE","Arctic Frost":"ARCTIC_FROST","Retro GameBoy":"GAMEBOY",
    "Solar Flare":"SOLAR_FLARE","Midnight Synth":"MIDNIGHT_SYNTH"
}
def cinematic_theme_key(name):
    return CINEMATIC_THEME_KEYS.get(str(name),"ORIGINAL")


class ThemeManager:
    def __init__(self,name="CYBERPUNK"):
        self.names=tuple(THEMES)
        self.index=self.names.index(name) if name in THEMES else 0
        self.current=THEMES[self.names[self.index]]
    def select(self,name):
        if name not in THEMES:return self.current
        self.index=self.names.index(name)
        self.current=THEMES[name]
        return self.current
    def next(self):
        self.index=(self.index+1)%len(self.names)
        self.current=THEMES[self.names[self.index]]
        return self.current


from core.color_lut import THEMES as CINEMATIC_THEME_DEFINITIONS, apply_lut as apply_cinematic_lut
CINEMATIC_THEMES={entry[0]:entry for entry in CINEMATIC_THEME_DEFINITIONS}

def apply_cinematic_theme(frame_rgb,theme_name):
    return apply_cinematic_lut(frame_rgb,theme_name)
