import queue

THEMES=("Orijinal (Temasız)","Blade Runner 2049","The Batman Noir","John Wick Neon","Dune (Arrakis)","Cyberpunk Edgerunners","Matrix Reloaded","Ghost of Tsushima","Amber CRT","Blood Moon","Vaporwave Sunset","Arctic Frost","Retro GameBoy","Solar Flare","Midnight Synth")
ATMOSPHERES=("Kapalı","Derinlik Algılı Sinematik Kar","Gece Yağmuru & Su Sıçraması","Matrix Dijital Kod Yağmuru","Sıcak Köz & Ateş Kıvılcımları","Kozmik Yıldızlar & Meteorlar","Büyülü Ateşböcekleri & Bokeh","Hacimsel Işık Hüzmeleri (God Rays)","Rüzgarda Savrulan Sakura Yaprakları","Şimşekli Fırtına","Yüzen Kül Sisi (Ash)","Tron Siberpunk Izgara")
SCENES=("Crimson Eye Bloom","Event Horizon","Cyber Crawler","Liquid Chrome","Contour Reveal")
EFFECTS=("Yağmurlu Pencere Camı","3D Derinlik Paralaksı","Bas Şok Dalgası","Sinematik VHS","Kavisli CRT","Renkli ASCII","Bayer Dithering","Ping-Pong Işık Tüneli","GPU Shader","Otomatik Müzik Yönetmeni","Kinetik Şarkı Sözleri","Phlox Filigranı")

class DearPyGuiStudio:
    def __init__(self,engine):
        self.engine=engine;self.commands=queue.SimpleQueue();self.created=False;self.visible=False;self.error=None
    def _send(self,kind,value):self.commands.put((kind,value))
    def _scene(self,sender,data,user):self._send("scene",user)
    def _theme(self,sender,data,user):self._send("theme",data)
    def _atmosphere(self,sender,data,user):self._send("atmosphere",data)
    def _effect(self,sender,data,user):self._send("effect",(user,bool(data)))
    def _action(self,sender,data,user):self._send("action",user)
    def create(self):
        if self.created:return True
        try:
            import dearpygui.dearpygui as dpg
            self.dpg=dpg;dpg.create_context()
            with dpg.theme() as theme:
                with dpg.theme_component(dpg.mvAll):
                    dpg.add_theme_color(dpg.mvThemeCol_WindowBg,(12,15,24,250));dpg.add_theme_color(dpg.mvThemeCol_ChildBg,(18,23,35,245))
                    dpg.add_theme_color(dpg.mvThemeCol_FrameBg,(29,38,55,255));dpg.add_theme_color(dpg.mvThemeCol_Button,(40,62,83,255))
                    dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered,(40,130,150,255));dpg.add_theme_color(dpg.mvThemeCol_Text,(225,235,245,255))
                    dpg.add_theme_style(dpg.mvStyleVar_WindowRounding,10);dpg.add_theme_style(dpg.mvStyleVar_FrameRounding,6)
            dpg.create_viewport(title="PHLOX // ULTIMATE STUDIO",width=520,height=820,resizable=True,min_width=440,min_height=540)
            with dpg.window(label="Moonlight Studio",tag="studio_root",width=500,height=780):
                dpg.add_text("PHLOX  /  ULTIMATE VISUAL STUDIO")
                dpg.add_text("RENDER CONTROL DECK",color=(105,205,220))
                with dpg.tab_bar():
                    with dpg.tab(label="Sahneler"):
                        for i,name in enumerate(SCENES):dpg.add_button(label=name,width=-1,callback=self._scene,user_data=i)
                        dpg.add_button(label="[ Ana Ekrana Dön ]",width=-1,callback=self._scene,user_data=5)
                    with dpg.tab(label="Temalar"):dpg.add_combo(THEMES,default_value=self.engine.settings.values.get("color_theme",THEMES[0]),width=-1,callback=self._theme)
                    with dpg.tab(label="Atmosfer"):dpg.add_combo(ATMOSPHERES,default_value=self.engine.settings.values.get("atmosphere",ATMOSPHERES[0]),width=-1,callback=self._atmosphere)
                    with dpg.tab(label="Efektler"):
                        for name in EFFECTS:
                            default=bool(self.engine.settings.values.get("effects",{}).get(name,self.engine.settings.values.get("watermark",True) if name=="Phlox Filigranı" else False))
                            dpg.add_checkbox(label=name,default_value=default,callback=self._effect,user_data=name)
                    with dpg.tab(label="Kayıt"):
                        dpg.add_button(label="F10  /  Wallpaper Kaydı",width=-1,callback=self._action,user_data="wallpaper")
                        dpg.add_button(label="F12  /  MP4 Kaydı",width=-1,callback=self._action,user_data="mp4")
                        dpg.add_button(label="Görsel Seç",width=-1,callback=self._action,user_data="file")
            dpg.bind_theme(theme);dpg.setup_dearpygui();dpg.show_viewport();dpg.set_primary_window("studio_root",True)
            self.created=True;self.visible=True;return True
        except Exception as exc:
            self.error=f"{type(exc).__name__}: {exc}"
            try:dpg.destroy_context()
            except Exception:pass
            self.created=False;self.visible=False
            return False
    def toggle(self):
        if self.created and not self.dpg.is_dearpygui_running():self.close()
        if not self.created and not self.create():return False
        self.visible=not self.visible
        (self.dpg.show_viewport if self.visible else self.dpg.hide_viewport)()
        return self.visible
    def poll(self):
        result=[]
        while not self.commands.empty():result.append(self.commands.get())
        return result
    def render(self):
        if self.created and self.dpg.is_dearpygui_running():self.dpg.render_dearpygui_frame()
    def close(self):
        if self.created:
            try:self.dpg.destroy_context()
            except Exception:pass
        self.created=False;self.visible=False
