import numpy as np

_PIPELINE = None


class ModernGLUpscaler:
    def __init__(self):
        import moderngl
        self.gl = moderngl
        self.ctx = moderngl.create_standalone_context(require=330)
        vertex = '#version 330\nin vec2 in_pos; out vec2 uv; void main(){uv=vec2(in_pos.x*0.5+0.5,1.0-(in_pos.y*0.5+0.5));gl_Position=vec4(in_pos,0.0,1.0);}'
        fragment = '#version 330\nuniform sampler2D sourceTex; in vec2 uv; out vec4 fragColor; void main(){fragColor=vec4(texture(sourceTex,uv).rgb,1.0);}'
        self.program = self.ctx.program(vertex_shader=vertex, fragment_shader=fragment)
        self.program['sourceTex'].value = 0
        self.buffer = self.ctx.buffer(np.array([-1,-1,1,-1,-1,1,1,1], dtype='f4').tobytes())
        self.vao = self.ctx.vertex_array(self.program, [(self.buffer, '2f', 'in_pos')])
        self.texture = None
        self.framebuffer = None
        self.input_size = None
        self.output_size = None

    def apply(self, frame, output_size):
        height, width = frame.shape[:2]
        output_size = tuple(map(int, output_size))
        if self.input_size != (width, height):
            if self.texture is not None:
                self.texture.release()
            self.texture = self.ctx.texture((width, height), 3, frame.tobytes())
            self.texture.filter = (self.gl.LINEAR, self.gl.LINEAR)
            self.input_size = (width, height)
        else:
            self.texture.write(frame.tobytes())
        if self.output_size != output_size:
            if self.framebuffer is not None:
                self.framebuffer.release()
            self.framebuffer = self.ctx.simple_framebuffer(output_size, components=3)
            self.output_size = output_size
        self.texture.use(location=0)
        self.framebuffer.use()
        self.vao.render(mode=self.gl.TRIANGLE_STRIP)
        raw = self.framebuffer.read(components=3)
        return np.frombuffer(raw, dtype=np.uint8).reshape(output_size[1], output_size[0], 3)[::-1].copy()


def upscale_rgb(frame, output_size):
    global _PIPELINE
    try:
        if _PIPELINE is None:
            _PIPELINE = ModernGLUpscaler()
        return _PIPELINE.apply(np.ascontiguousarray(frame, dtype=np.uint8), output_size)
    except Exception:
        return None