"""Motor 3D do MCLOVIN: luz do sol, reflexo do ceu no vidro e na agua, ondas, nevoa e objetos que se mexem.

Material pelo alpha do vertice: 1.0 = opaco, 0.5 = vidro/metal (reflete o ceu), 0.0 = agua.
"""
import math
from kivy.graphics import RenderContext, Mesh, Callback
from kivy.graphics.transformation import Matrix
from kivy.graphics.opengl import glEnable, glDisable, glClear, GL_DEPTH_TEST, GL_DEPTH_BUFFER_BIT

SOL = (0.42, 0.84, 0.34)
FOG = (0.55, 0.78, 0.98)

VS = """
#ifdef GL_ES
precision highp float;
#endif
attribute vec3 v_pos;
attribute vec3 v_nrm;
attribute vec4 v_col;
uniform mat4 u_proj;
uniform mat4 u_view;
uniform mat4 u_model;
uniform float u_time;
varying vec4 frag_color;
varying vec2 tex_coord0;
varying float f_dist;
varying vec3 w_pos;
varying vec3 w_nrm;
void main(void){
    vec3 p = v_pos;
    vec3 n = v_nrm;
    if (v_col.a < 0.25) {
        float ph1 = p.x * 0.040 + u_time * 1.3;
        float ph2 = p.z * 0.055 - u_time * 1.0;
        float ph3 = (p.x + p.z) * 0.110 + u_time * 2.1;
        p.y += 0.30 * sin(ph1) + 0.22 * cos(ph2) + 0.12 * sin(ph3);
        float dhx = 0.30 * 0.040 * cos(ph1) + 0.12 * 0.110 * cos(ph3);
        float dhz = -0.22 * 0.055 * sin(ph2) + 0.12 * 0.110 * cos(ph3);
        n = normalize(vec3(-dhx, 1.0, -dhz));
    }
    vec4 wp = u_model * vec4(p, 1.0);
    vec4 eye = u_view * wp;
    f_dist = length(eye.xyz);
    w_pos = wp.xyz;
    w_nrm = mat3(u_model[0].xyz, u_model[1].xyz, u_model[2].xyz) * n;
    frag_color = v_col;
    tex_coord0 = vec2(0.0);
    gl_Position = u_proj * eye;
}
"""

FS = """
#ifdef GL_ES
precision highp float;
#endif
uniform vec3 u_fog;
uniform float u_fog_near;
uniform float u_fog_far;
uniform float u_time;
uniform vec3 u_eye;
uniform vec3 u_sol;
varying vec4 frag_color;
varying vec2 tex_coord0;
varying float f_dist;
varying vec3 w_pos;
varying vec3 w_nrm;
void main(void){
    vec3 n = normalize(w_nrm);
    vec3 L = normalize(u_sol);
    vec3 V = normalize(u_eye - w_pos);
    vec3 R = reflect(-V, n);
    float ndl = max(dot(n, L), 0.0);
    float ceu = 0.5 + 0.5 * n.y;
    vec3 luz_amb = mix(vec3(0.34, 0.30, 0.28), vec3(0.46, 0.60, 0.80), ceu);
    vec3 sol = vec3(1.0, 0.96, 0.86) * ndl * 0.78;
    vec3 base = frag_color.rgb;
    float material = frag_color.a;
    vec3 cor = base * (luz_amb * 0.62 + sol);
    vec3 reflexo_ceu = mix(vec3(0.62, 0.80, 0.98), vec3(0.90, 0.95, 1.0), clamp(R.y, 0.0, 1.0));
    if (material < 0.25) {
        float fres = pow(1.0 - clamp(dot(n, V), 0.0, 1.0), 3.0);
        vec3 fundo = base * (luz_amb * 0.5 + sol * 0.5);
        cor = mix(fundo, reflexo_ceu, 0.18 + 0.7 * fres);
        float brilho = pow(max(dot(R, L), 0.0), 180.0);
        cor += vec3(1.0, 0.97, 0.9) * brilho * 1.4;
        vec2 cel = floor(w_pos.xz * 0.9);
        float s = fract(sin(dot(cel, vec2(12.9898, 78.233)) + floor(u_time * 4.0) * 3.7) * 43758.5453);
        cor += vec3(0.5) * smoothstep(0.985, 1.0, s) * 0.5;
    } else if (material < 0.75) {
        float fres = pow(1.0 - clamp(dot(n, V), 0.0, 1.0), 2.0);
        cor = mix(base * (luz_amb * 0.55 + sol * 0.6), reflexo_ceu, 0.42 + 0.45 * fres);
    }
    float fog = clamp((f_dist - u_fog_near) / (u_fog_far - u_fog_near), 0.0, 1.0);
    gl_FragColor = vec4(mix(cor, u_fog, fog), 1.0);
}
"""

FMT = [(b'v_pos', 3, 'float'), (b'v_nrm', 3, 'float'), (b'v_col', 4, 'float')]


def pose(x, y, z, yaw=0.0, pitch=0.0, roll=0.0):
    """Matriz de modelo = T * Ry * Rx * Rz. Angulos em radianos."""
    m = Matrix()
    m.translate(x, y, z)
    if yaw:
        r = Matrix()
        r.rotate(yaw, 0, 1, 0)
        m = m.multiply(r)
    if pitch:
        r = Matrix()
        r.rotate(pitch, 1, 0, 0)
        m = m.multiply(r)
    if roll:
        r = Matrix()
        r.rotate(roll, 0, 0, 1)
        m = m.multiply(r)
    return m


def make_view(eye, target):
    """Visao = Rx(pitch) * Ry(yaw) * T(-eye). Matrix.look_at do Kivy deixava a cena invisivel."""
    ex, ey, ez = eye
    dx, dy, dz = target[0] - ex, target[1] - ey, target[2] - ez
    r = math.hypot(dx, dz)
    yaw = math.atan2(dx, -dz)
    pitch = math.atan2(-dy, r)
    t = Matrix()
    t.translate(-ex, -ey, -ez)
    ry = Matrix()
    ry.rotate(yaw, 0, 1, 0)
    rx = Matrix()
    rx.rotate(pitch, 1, 0, 0)
    return rx.multiply(ry).multiply(t)


MAX_INDICES = 65535  # OpenGL ES 2 só aceita índices de 16 bits
VERT_FLOATS = 10     # posição 3 + normal 3 + cor 4


def _divide(verts, idx):
    """Divide uma malha em pedaços com no máximo 65535 vértices e 65535 índices.
    Devolve uma lista de (verts, idx) prontos para Mesh. Malhas pequenas voltam inteiras."""
    if len(idx) <= MAX_INDICES:
        return [(verts, idx)]
    partes = []
    vmap = {}   # índice global -> índice local no pedaço atual
    nv = []
    ni = []
    for t in range(0, len(idx), 3):
        tri = idx[t:t + 3]
        novos = sum(1 for g in tri if g not in vmap)
        if len(vmap) + novos > MAX_INDICES or len(ni) + 3 > MAX_INDICES:
            partes.append((nv, ni))
            vmap, nv, ni = {}, [], []
        for g in tri:
            if g not in vmap:
                vmap[g] = len(vmap)
                o = g * VERT_FLOATS
                nv.extend(verts[o:o + VERT_FLOATS])
        ni.extend(vmap[g] for g in tri)
    if ni:
        partes.append((nv, ni))
    return partes


class Engine:
    def __init__(self):
        self.rc = RenderContext(use_parent_projection=False, use_parent_modelview=False)
        self.rc.shader.vs = VS
        self.rc.shader.fs = FS
        self.identidade = Matrix()
        self.proj = Matrix()
        self.view = Matrix()
        self.rc['u_proj'] = self.proj
        self.rc['u_view'] = self.view
        self.rc['u_model'] = self.identidade
        self.rc['u_fog'] = FOG
        self.rc['u_fog_near'] = 300.0
        self.rc['u_fog_far'] = 1100.0
        self.rc['u_time'] = 0.0
        self.rc['u_eye'] = (0.0, 0.0, 0.0)
        self.rc['u_sol'] = SOL
        self.cb_depth_on = Callback(lambda i: glEnable(GL_DEPTH_TEST))
        self.cb_depth_off = Callback(lambda i: glDisable(GL_DEPTH_TEST))
        self.cb_clear = Callback(lambda i: glClear(GL_DEPTH_BUFFER_BIT))

    def attach(self, canvas):
        from kivy.core.window import Window
        Window.clearcolor = (0.55, 0.78, 0.98, 1.0)   # cor do ceu = cor da nevoa
        canvas.add(self.cb_clear)
        canvas.add(self.cb_depth_on)
        canvas.add(self.rc)
        canvas.add(self.cb_depth_off)

    def set_time(self, t):
        self.rc['u_time'] = float(t)

    def set_camera(self, aspect, eye, target):
        proj = Matrix()
        proj.perspective(55.0, aspect, 0.5, 1500.0)
        self.proj = proj
        self.view = make_view(eye, target)
        self.rc['u_proj'] = self.proj
        self.rc['u_view'] = self.view
        self.rc['u_eye'] = (float(eye[0]), float(eye[1]), float(eye[2]))

    def static_mesh(self, verts, idx):
        """Malha fixa no mundo (modelo identidade). Malhas grandes viram vários Mesh."""
        with self.rc:
            return [Mesh(vertices=v, indices=i, fmt=FMT, mode='triangles')
                    for v, i in _divide(verts, idx)]

    def objeto(self, verts, idx, get_model):
        """Malha que se mexe. get_model() devolve a Matrix do objeto neste quadro.
        Devolve um identificador para poder remover depois com remover()."""
        with self.rc:
            a = Callback(lambda i: self._set_model(get_model()))
            ms = [Mesh(vertices=v, indices=i, fmt=FMT, mode='triangles')
                  for v, i in _divide(verts, idx)]
            b = Callback(lambda i: self._reset_model())
        return (a, *ms, b)

    def remover(self, handle):
        for ins in handle:
            self.rc.remove(ins)

    def _set_model(self, m):
        self.rc['u_model'] = m

    def _reset_model(self):
        self.rc['u_model'] = self.identidade
