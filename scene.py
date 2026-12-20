"""Monta o arquipelago: mar, ilhas, grama, arvores e farol (fixos), objetos quebraveis (fisica) e animais.

Os animais sao funcoes do tempo: cada quadro so calcula a posicao, nao ha estado para atualizar.
"""
import math
from kivy.graphics.transformation import Matrix
import world as W
import estruturas as ES
import fisica as F
from models import MB

ANIMAL_K = 1.5
GRASS_COLS = [(0.22, 0.58, 0.22), (0.30, 0.66, 0.24), (0.46, 0.64, 0.28)]
FLOWERS = [(0.95, 0.30, 0.35), (0.98, 0.85, 0.25), (0.95, 0.95, 0.97), (0.75, 0.45, 0.95)]
GREENS = [(0.20, 0.50, 0.22), (0.24, 0.58, 0.26), (0.16, 0.42, 0.20)]
ESTATICOS_NATURAIS = ("pinheiro", "arbusto", "flor")


def _mat(x, y, z, yaw=0.0, roll=0.0):
    m = Matrix()
    m.translate(x, y, z)
    if yaw:
        ry = Matrix()
        ry.rotate(yaw, 0, 1, 0)
        m = m.multiply(ry)
    if roll:
        rz = Matrix()
        rz.rotate(roll, 0, 0, 1)
        m = m.multiply(rz)
    return m


def _grama(mb, x, y, z, s, salt):
    h = W._hash
    g = GRASS_COLS[int(h(salt, 4.0) * 3) % 3]
    mb.cone(x, y, z, 0.22 * s, 0.9 * s, g, n=3)
    if h(salt, 7.0) < 0.35:
        mb.cone(x + 0.25 * s, y, z - 0.1 * s, 0.18 * s, 1.4 * s, g, n=3)


def _prop(mb, kind, x, y, z, s, salt):
    """Objetos naturais fixos: pinheiros, arbustos e flores."""
    h = W._hash
    if kind == "pinheiro":
        g = GREENS[int(h(salt, 2.2) * 3) % 3]
        mb.box(x, y + 1.2 * s, z, 0.5 * s, 2.4 * s, 0.5 * s, (0.42, 0.28, 0.16))
        mb.cone(x, y + 2.0 * s, z, 1.9 * s, 3.2 * s, g, n=8)
        mb.cone(x, y + 3.6 * s, z, 1.3 * s, 2.6 * s, g, n=8)
    elif kind == "arbusto":
        mb.octa(x, y + 0.6 * s, z, 1.2 * s, 0.9 * s, 1.2 * s, (0.18, 0.44, 0.20))
    elif kind == "flor":
        for k in range(3):
            ox = (h(salt, k + 5) - 0.5) * 1.2
            oz = (h(salt, k + 9) - 0.5) * 1.2
            mb.box(x + ox, y + 0.3, z + oz, 0.22, 0.6, 0.22, (0.22, 0.50, 0.20))
            mb.box(x + ox, y + 0.7, z + oz, 0.4, 0.3, 0.4, FLOWERS[int(h(salt, k + 13) * 4) % 4])


def _farol(mb, x, y, z):
    mb.prism(x, y, z, 1.8, 9.0, (0.95, 0.95, 0.93), n=10, top=False)
    mb.prism(x, y + 3.5, z, 1.86, 1.4, (0.85, 0.20, 0.18), n=10, top=False)
    mb.prism(x, y + 9.0, z, 2.3, 0.5, (0.25, 0.25, 0.30), n=10, top=True)
    mb.prism(x, y + 9.5, z, 1.3, 1.5, (1.00, 0.90, 0.40), n=8, top=True)
    mb.cone(x, y + 11.0, z, 1.9, 1.8, (0.75, 0.20, 0.18), n=10)


def _crab_mesh():
    mb = MB(ANIMAL_K)
    mb.octa(0.0, 0.25, 0.0, 0.7, 0.28, 0.55, (0.86, 0.28, 0.16))
    mb.octa(-0.55, 0.20, 0.45, 0.22, 0.20, 0.30, (0.92, 0.36, 0.20))
    mb.octa(0.55, 0.20, 0.45, 0.22, 0.20, 0.30, (0.92, 0.36, 0.20))
    mb.box(-0.18, 0.50, 0.40, 0.12, 0.12, 0.12, (0.05, 0.05, 0.05))
    mb.box(0.18, 0.50, 0.40, 0.12, 0.12, 0.12, (0.05, 0.05, 0.05))
    return mb.finish()


def _gull_body():
    mb = MB(ANIMAL_K)
    white = (0.96, 0.96, 0.97)
    mb.box(0.0, 0.0, 0.0, 0.5, 0.45, 1.6, white)
    mb.box(0.0, 0.25, 0.85, 0.42, 0.42, 0.42, white)
    mb.octa(0.0, 0.20, 1.22, 0.10, 0.07, 0.20, (0.98, 0.75, 0.20))
    mb.box(0.0, 0.05, -1.0, 0.30, 0.10, 0.60, (0.70, 0.72, 0.78))
    return mb.finish()


def _wing(side):
    mb = MB(ANIMAL_K)
    mb.box(side * 0.8, 0.05, 0.0, 1.6, 0.08, 0.5, (0.85, 0.87, 0.92))
    return mb.finish()


def _fish_mesh():
    mb = MB(ANIMAL_K)
    mb.box(0.0, 0.0, 0.0, 0.45, 0.42, 1.3, (0.98, 0.52, 0.18))
    mb.box(0.0, 0.0, -1.0, 0.15, 0.55, 0.45, (0.95, 0.40, 0.15))
    return mb.finish()


class Mundo:
    def __init__(self, eng, fis):
        self.eng = eng
        self.fis = fis
        self.t = 0.0
        self._beam_base = None
        v, i = W.build_sea()
        eng.static_mesh(v, i)
        for k, isl in enumerate(W.ISLANDS):
            v, i = W.build_island_geometry(isl)
            eng.static_mesh(v, i)
            gm = MB()
            for x, y, z, s, salt in W.grass_spots(isl):
                _grama(gm, x, y, z, s, salt)
            if gm.i:
                v, i = gm.finish()
                eng.static_mesh(v, i)
            self._monta_ilha(k, isl)
        self._luz_farol()

    def _monta_ilha(self, k, isl):
        eng, fis = self.eng, self.fis
        mb = MB()
        if isl.get("cidade"):
            ES.cidade_ruas(mb, isl)
            for x, y, z, s, salt in ES.cidade_predios(isl):
                fis.adicionar(F.criar(eng, "predio", x, y, z, s, salt))
        for kind, x, y, z, s, salt in W.scatter(isl):
            if kind in ESTATICOS_NATURAIS:
                _prop(mb, kind, x, y, z, s, salt)
            else:
                fis.adicionar(F.criar(eng, kind, x, y, z, s, salt, yaw=salt * 0.7))
        for kind, x, y, z, s, salt, dx, dz in W.structures(isl):
            if kind in ES.DINAMICOS:
                fis.adicionar(F.criar(eng, kind, x, y, z, s, salt))
            else:
                ES.desenha_estatico(mb, kind, x, y, z, s, salt, dx, dz)
        if isl["nome"] == "Ilha do Farol":
            fx, fz = isl["cx"] + 6.0, isl["cz"] - 6.0
            fy = W.island_height(isl, fx, fz)
            _farol(mb, fx, fy, fz)
            self._beam_base = (fx, fy + 10.0, fz)
        v, i = mb.finish()
        if i:
            eng.static_mesh(v, i)
        self._animais(k, isl)

    def update(self, dt):
        self.t += dt
        self.eng.set_time(self.t)

    def _luz_farol(self):
        if self._beam_base is None:
            return
        bx, by, bz = self._beam_base
        mb = MB()
        mb.box(0.0, 0.0, 22.0, 0.5, 0.5, 44.0, (1.0, 0.95, 0.60))
        v, i = mb.finish()
        self.eng.objeto(v, i, lambda: _mat(bx, by, bz, yaw=self.t * 0.9))

    def _animais(self, k, isl):
        eng = self.eng
        cx, cz, r = isl["cx"], isl["cz"], isl["r"]
        crab_v, crab_i = _crab_mesh()
        for c in range(2):
            th0 = math.pi * c + k * 0.9
            om = 0.10 + 0.03 * c
            rho = 0.74 * r

            def crab_model(th0=th0, om=om, rho=rho, isl=isl):
                th = th0 + om * self.t
                x = cx + rho * math.cos(th)
                z = cz + rho * math.sin(th)
                y = W.island_height(isl, x, z)
                if y is None:
                    y = 0.5
                return _mat(x, y + 0.2, z, yaw=-th)

            eng.objeto(crab_v, crab_i, crab_model)
        body_v, body_i = _gull_body()
        wl_v, wl_i = _wing(-1)
        wr_v, wr_i = _wing(1)
        for g in range(2):
            th0 = math.pi * g + k * 1.3 + 0.7
            om = 0.22 + 0.05 * g
            R = r * 1.12 + 8.0 + 5.0 * g
            h0 = 18.0 + 4.0 * g

            def gull_pose(th0=th0, om=om, R=R, h0=h0, g=g):
                th = th0 + om * self.t
                x = cx + R * math.cos(th)
                z = cz + R * math.sin(th)
                y = h0 + 2.0 * math.sin(0.8 * self.t + g)
                return x, y, z, -th

            def gull_body(gp=gull_pose):
                x, y, z, yaw = gp()
                return _mat(x, y, z, yaw=yaw)

            def gull_wing(side, gp=gull_pose, g=g, k=k):
                def f():
                    x, y, z, yaw = gp()
                    flap = 0.6 * math.sin(10.0 * self.t + g + k)
                    return _mat(x, y, z, yaw=yaw, roll=side * flap)
                return f

            eng.objeto(body_v, body_i, gull_body)
            eng.objeto(wl_v, wl_i, gull_wing(-1))
            eng.objeto(wr_v, wr_i, gull_wing(1))
        fish_v, fish_i = _fish_mesh()
        for f in range(3):
            th0 = 2.0 * math.pi * f / 3.0 + k * 0.7
            P = 6.0 + 1.7 * f
            J = 1.4
            t_off = f * 2.3 + k
            rr = 1.3 * r + 8.0 + 2.0 * f

            def fish_model(th0=th0, P=P, J=J, t_off=t_off, rr=rr):
                th = th0 + 0.12 * self.t
                ph = (self.t + t_off) % P
                x = cx + rr * math.cos(th)
                z = cz + rr * math.sin(th)
                y = 0.2 + 3.2 * math.sin(math.pi * ph / J) if ph < J else -4.0
                return _mat(x, y, z, yaw=-th)

            eng.objeto(fish_v, fish_i, fish_model)
