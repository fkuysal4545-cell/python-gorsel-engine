VERTEX_SHADER="""#version 330
in vec2 in_position;out vec2 uv;void main(){uv=in_position*.5+.5;gl_Position=vec4(in_position,0,1);}
"""
FRAGMENT_SHADER="""#version 330
uniform sampler2D source_texture;uniform float curvature;uniform float bloom_strength;in vec2 uv;out vec4 fragColor;
void main(){vec2 p=uv*2.-1.;p*=1.+curvature*dot(p,p);vec2 q=p*.5+.5;if(any(lessThan(q,vec2(0)))||any(greaterThan(q,vec2(1)))){fragColor=vec4(0,0,0,1);return;}vec3 c=texture(source_texture,q).rgb;vec3 b=texture(source_texture,clamp(q+vec2(.002,0),0.,1.)).rgb;fragColor=vec4(c+b*bloom_strength*.18,1);}
"""
class ShaderPipeline:
 def __init__(self):
  self.ctx=None;self.available=False;self.error=None
  try:
   import moderngl
   self.ctx=moderngl.create_standalone_context();self.available=True
  except Exception as e:self.error=str(e)
 def close(self):
  if self.ctx:self.ctx.release();self.ctx=None
  self.available=False
