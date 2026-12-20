"""Estruturas e objetos do arquipelago: casas, predios de vidro, torres, ruinas, industria, cristais, caixas.

Cada peca e desenhada com a base em (0, 0, 0); a fisica coloca ela no mundo.
"""
import math
import world as W
from models import MB

ROAD = (0.30, 0.30, 0.33)
VIDRO = [(0.50, 0.72, 0.86, 0.5), (0.58, 0.78, 0.82, 0.5), (0.40, 0.54, 0.68, 0.5), (0.70, 0.80, 0.88, 0.5)]
CONCRETO = (0.80, 0.80, 0.82)
BASE_ESCURA = (0.22, 0.22, 0.25)


def casa(mb, x, y, z, s, salt):
    h = W._hash
    cores = [(0.95, 0.92, 0.85), (0.86, 0.78, 0.64), (0.70, 0.82, 0.92), (0.96, 0.76, 0.80)]
    wc = cores[int(h(salt, 1.0) * 4) % 4]
    mb.box(x, y + 0.3 * s, z, 2.8 * s, 0.6 * s, 2.8 * s, BASE_ESCURA)
    mb.box(x, y + 1.4 * s, z, 2.6 * s, 2.2 * s, 2.6 * s, wc)
    mb.cone(x, y + 2.5 * s, z, 2.2 * s, 1.6 * s, (0.62, 0.22, 0.18), n=4)
    mb.box(x, y + 0.5 * s, z + 1.31 * s, 0.6 * s, 1.0 * s, 0.1 * s, (0.35, 0.22, 0.12))
    for sx in (-0.8, 0.8):
        mb.box(x + sx * s, y + 1.5 * s, z + 1.31 * s, 0.5 * s, 0.5 * s, 0.1 * s, (0.55, 0.75, 0.90, 0.5))
    return 2.3 * s, 4.1 * s


def predio(mb, x, y, z, s, salt):
    h = W._hash
    H = (10.0 + 20.0 * h(salt, 2.0)) * s
    w = (3.2 + 2.2 * h(salt, 3.0)) * s
    d = (3.2 + 2.2 * h(salt, 4.0)) * s
    vid = VIDRO[int(h(salt, 5.0) * 4) % 4]
    mb.box(x, y + 0.6 * s, z, w * 1.04, 1.2 * s, d * 1.04, BASE_ESCURA)
    mb.box(x, y + H / 2.0, z, w, H, d, vid)  # corpo de vidro: reflete o ceu
    for k in range(1, int(H / (3.0 * s))):  # lajes de concreto entre os andares
        mb.box(x, y + k * 3.0 * s, z, w * 1.03, 0.4 * s, d * 1.03, CONCRETO)
    mb.box(x, y + H + 0.25 * s, z, w * 0.6, 0.5 * s, d * 0.6, (0.30, 0.32, 0.36))
    antena = H > 22.0 * s
    if antena:
        mb.box(x, y + H + 2.0 * s, z, 0.25 * s, 4.0 * s, 0.25 * s, (0.25, 0.25, 0.28))
    raio = 0.5 * math.sqrt(w * w + d * d) * 1.05
    return raio, H + (4.0 * s if antena else 0.5 * s)


def cidade_predios(isl):
    """Posicoes (x, y, z, escala, semente) dos predios da cidade, num planalto plano."""
    pl = isl["plano"]
    y = isl["y0"] + pl["dh"]
    cx = isl["cx"] + pl["u"] * isl["r"]
    cz = isl["cz"] + pl["v"] * isl["r"]
    out = []
    for i in range(-3, 4):
        for j in range(-3, 4):
            if math.hypot(i, j) > 3.0:
                continue
            if W._hash(i * 1.7 + 3.1, j * 2.3 + 0.9) < 0.2:  # quarteirao vazio
                continue
            s = 0.8 + 0.5 * W._hash(i + 0.5, j + 7.1)
            out.append((cx + i * 10.0, y, cz + j * 10.0, s, 3000 + i * 17 + j * 31))
    return out


def cidade_ruas(mb, isl):
    """Ruas cinzas em grade, desenhadas como parte fixa do planalto."""
    pl = isl["plano"]
    y = isl["y0"] + pl["dh"]
    cx = isl["cx"] + pl["u"] * isl["r"]
    cz = isl["cz"] + pl["v"] * isl["r"]
    for k in range(-3, 4):
        mb.box(cx, y + 0.05, cz + k * 10.0 + 5.0, 72.0, 0.1, 1.6, ROAD)
        mb.box(cx + k * 10.0 + 5.0, y + 0.05, cz, 1.6, 0.1, 72.0, ROAD)
    return mb


def ruina(mb, x, y, z, s, salt):
    h = W._hash
    cor = (0.56, 0.54, 0.50)
    for k in range(4):
        a = h(salt, k + 1.0) * 2.0 * math.pi
        dist = 2.5 * s * h(salt, k + 6.0)
        hh = (1.5 + 3.5 * h(salt, k + 11.0)) * s
        mb.box(x + math.cos(a) * dist, y + hh / 2.0, z + math.sin(a) * dist, 4.0 * s, hh, 0.8 * s, cor)
    for k in range(3):  # entulho
        a = h(salt, k + 20.0) * 2.0 * math.pi
        dist = 3.5 * s * h(salt, k + 25.0)
        mb.octa(x + math.cos(a) * dist, y + 0.3 * s, z + math.sin(a) * dist, 0.9 * s, 0.5 * s, 0.7 * s,
                (0.46, 0.45, 0.42))
    return 3.5 * s, 5.0 * s


def torre(mb, x, y, z, s, salt):
    mb.prism(x, y, z, 1.7 * s, 13.0 * s, (0.62, 0.60, 0.56), n=8, top=True)
    mb.prism(x, y + 13.0 * s, z, 2.2 * s, 1.2 * s, (0.50, 0.48, 0.46), n=8, top=False)
    mb.cone(x, y + 14.2 * s, z, 2.4 * s, 2.6 * s, (0.30, 0.22, 0.32), n=8)
    return 2.4 * s, 16.8 * s


def chamine(mb, x, y, z, s, salt):
    mb.prism(x, y, z, 0.9 * s, 10.0 * s, (0.52, 0.32, 0.22), n=8, top=True)
    mb.prism(x, y + 7.0 * s, z, 1.05 * s, 0.9 * s, (0.75, 0.25, 0.18), n=8, top=False)
    return 1.1 * s, 10.5 * s


def tanque(mb, x, y, z, s, salt):
    mb.prism(x, y, z, 2.5 * s, 3.5 * s, (0.62, 0.64, 0.68, 0.5), n=12, top=True)
    mb.prism(x, y + 3.5 * s, z, 2.6 * s, 0.4 * s, (0.50, 0.52, 0.56, 0.5), n=12, top=True)
    return 2.6 * s, 3.9 * s


def moinho(mb, x, y, z, s, salt):
    mb.prism(x, y, z, 1.3 * s, 6.0 * s, (0.95, 0.93, 0.88), n=8, top=True)
    mb.cone(x, y + 6.0 * s, z, 1.7 * s, 2.0 * s, (0.60, 0.25, 0.20), n=8)
    bl = (0.90, 0.85, 0.75)
    mb.box(x, y + 5.0 * s, z + 1.6 * s, 0.6 * s, 8.0 * s, 0.2 * s, bl)
    mb.box(x, y + 5.0 * s, z + 1.6 * s, 8.0 * s, 0.6 * s, 0.2 * s, bl)
    return 2.0 * s, 8.0 * s


def cristal(mb, x, y, z, s, salt):
    mb.octa(x, y + 2.0 * s, z, 0.7 * s, 2.2 * s, 0.7 * s, (0.65, 0.45, 0.95, 0.5))
    mb.octa(x + 0.9 * s, y + 1.2 * s, z - 0.6 * s, 0.4 * s, 1.3 * s, 0.4 * s, (0.45, 0.85, 0.95, 0.5))
    mb.octa(x - 0.8 * s, y + 0.9 * s, z + 0.5 * s, 0.35 * s, 1.0 * s, 0.35 * s, (0.90, 0.50, 0.90, 0.5))
    return 1.2 * s, 4.4 * s


def caixa(mb, x, y, z, s, salt):
    mb.box(x, y + 0.6 * s, z, 1.2 * s, 1.2 * s, 1.2 * s, (0.62, 0.42, 0.22))
    mb.box(x, y + 0.6 * s, z, 1.26 * s, 0.14 * s, 1.26 * s, (0.45, 0.30, 0.16))
    return 0.85 * s, 1.2 * s


def barril(mb, x, y, z, s, salt):
    mb.prism(x, y, z, 0.6 * s, 1.2 * s, (0.55, 0.30, 0.18), n=8, top=True)
    mb.prism(x, y + 0.5 * s, z, 0.64 * s, 0.1 * s, (0.30, 0.30, 0.32), n=8, top=False)
    return 0.7 * s, 1.2 * s


def pedra(mb, x, y, z, s, salt):
    mb.octa(x, y + 0.4 * s, z, 1.1 * s, 0.8 * s, 0.9 * s, (0.45, 0.45, 0.49))
    return 1.2 * s, 0.9 * s


def nucleo(mb, x, y, z, s, salt):
    """Nucleo de gravidade (fixo): pilar de cristal com cristais menores em volta."""
    mb.prism(x, y, z, 9.0 * s, 2.5 * s, (0.34, 0.35, 0.46), n=12, top=True)
    mb.octa(x, y + 14.0 * s, z, 4.5 * s, 12.0 * s, 4.5 * s, (0.55, 0.42, 0.98, 0.5))
    for k in range(6):
        a = 2.0 * math.pi * k / 6.0
        mb.octa(x + math.cos(a) * 10.0 * s, y + 4.0 * s, z + math.sin(a) * 10.0 * s,
                1.2 * s, 3.0 * s, 1.2 * s, (0.40, 0.80, 0.98, 0.5))


def doca(mb, x, y, z, s, salt, dx, dz):
    """Doca de madeira saindo da praia na direcao (dx, dz). Fixa."""
    L = 14.0 * s
    larg = 2.2 * s
    madeira = (0.52, 0.36, 0.22)
    estaca = (0.35, 0.25, 0.15)
    if abs(dx) > 0:
        mb.box(x + dx * L / 2.0, 1.2, z, L, 0.35, larg, madeira)
        for k in range(5):
            mb.box(x + dx * (L * (k + 0.5) / 5.0), -1.4, z, 0.4, 5.2, 0.4, estaca)
    else:
        mb.box(x, 1.2, z + dz * L / 2.0, larg, 0.35, L, madeira)
        for k in range(5):
            mb.box(x, -1.4, z + dz * (L * (k + 0.5) / 5.0), 0.4, 5.2, 0.4, estaca)


FABRICAS = {
    "casa": casa, "predio": predio, "torre": torre, "ruina": ruina, "chamine": chamine,
    "tanque": tanque, "moinho": moinho, "cristal": cristal, "caixa": caixa, "barril": barril,
    "pedra": pedra,
}
# massa (quanto pesa), vida (quanto aguenta) e cor dos detritos
MASSA = {"casa": 4, "predio": 400, "torre": 250, "ruina": 150, "chamine": 80, "tanque": 120,
         "moinho": 90, "cristal": 30, "caixa": 8, "barril": 10, "pedra": 15}
VIDA = {"casa": 5, "predio": 60, "torre": 45, "ruina": 25, "chamine": 30, "tanque": 40,
        "moinho": 25, "cristal": 12, "caixa": 4, "barril": 4, "pedra": 10}
COR_DET = {"casa": (0.90, 0.86, 0.78), "predio": (0.70, 0.76, 0.82), "torre": (0.60, 0.58, 0.54),
           "ruina": (0.55, 0.53, 0.50), "chamine": (0.50, 0.30, 0.20), "tanque": (0.60, 0.62, 0.66),
           "moinho": (0.92, 0.90, 0.85), "cristal": (0.70, 0.50, 0.95), "caixa": (0.60, 0.40, 0.20),
           "barril": (0.50, 0.30, 0.18), "pedra": (0.45, 0.45, 0.48)}
DINAMICOS = set(FABRICAS.keys())


def construir(kind, s, salt):
    """Geometria local (base em 0,0,0) e propriedades fisicas de um objeto dinamico."""
    mb = MB()
    raio, altura = FABRICAS[kind](mb, 0.0, 0.0, 0.0, s, salt)
    verts, idx = mb.finish()
    info = dict(raio=raio, altura=altura, massa=MASSA[kind], vida=VIDA[kind], cor=COR_DET[kind])
    return verts, idx, info


def desenha_estatico(mb, kind, x, y, z, s, salt, dx, dz):
    if kind == "doca":
        doca(mb, x, y, z, s, salt, dx, dz)
    elif kind == "nucleo":
        nucleo(mb, x, y, z, s, salt)
