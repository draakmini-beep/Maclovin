"""Arquipelago do MCLOVIN: ilhas com relevo irregular, grama, mar com cor por profundidade e consulta de altura."""
import math

GRID = 48          # pontos por lado do terreno de cada ilha
SEA_Y = 0.0
UNDERWATER = -2.0  # altura do terreno fora da ilha (abaixo do mar)
SEA_SIZE = 1600.0  # lado do mar
SEA_CELLS = 120    # subdivisoes do mar (cor e espuma precisam de vertices perto da costa)
GRASS_N = 420      # tufos de grama tentados por ilha

# nome, centro x, centro z, raio, altura da base, semente, tema, pico no centro (opcional),
# planalto (opcional), cidade (opcional) e estruturas: (tipo, quantidade, raio maximo da ilha)
ISLANDS = [
    dict(nome="Ilha do Farol", cx=0.0, cz=0.0, r=75.0, y0=1.6, seed=1.3, tema="verde", pico=7.0,
         estr=[("casa", 6, 0.45), ("moinho", 1, 0.40), ("doca", 1, 0.9)]),
    dict(nome="Ilha dos Cristais", cx=300.0, cz=-150.0, r=70.0, y0=2.2, seed=4.1, tema="cristal",
         plano=dict(u=0.0, v=0.0, pr=0.70, dh=4.0), cidade=True,
         estr=[("cristal", 5, 0.45), ("doca", 1, 0.9)]),
    dict(nome="Ilha da Ferrugem", cx=-290.0, cz=-180.0, r=72.0, y0=1.8, seed=7.7, tema="ferrugem", pico=3.0,
         estr=[("chamine", 4, 0.5), ("tanque", 3, 0.6), ("ruina", 3, 0.7), ("doca", 1, 0.9)]),
    dict(nome="Ilha das Nuvens", cx=330.0, cz=250.0, r=80.0, y0=6.0, seed=2.9, tema="verde", pico=5.0,
         estr=[("casa", 4, 0.5), ("torre", 2, 0.6), ("moinho", 1, 0.4), ("doca", 1, 0.9)]),
    dict(nome="Ilha Sombria", cx=-310.0, cz=230.0, r=76.0, y0=1.4, seed=9.5, tema="sombra", pico=6.0,
         estr=[("ruina", 7, 0.8), ("torre", 3, 0.6), ("cristal", 4, 0.7)]),
    dict(nome="Ilha do Nucleo", cx=10.0, cz=-440.0, r=90.0, y0=3.0, seed=5.2, tema="nucleo", pico=4.0,
         estr=[("nucleo", 1, 0.0), ("torre", 4, 0.6), ("ruina", 3, 0.7), ("doca", 1, 0.9)]),
]

THEMES = {
    "verde":    ((0.30, 0.62, 0.26), (0.93, 0.86, 0.58), (0.46, 0.43, 0.40)),
    "cristal":  ((0.42, 0.66, 0.46), (0.86, 0.90, 0.98), (0.56, 0.72, 0.86)),
    "ferrugem": ((0.48, 0.40, 0.22), (0.78, 0.60, 0.38), (0.42, 0.28, 0.20)),
    "sombra":   ((0.20, 0.27, 0.22), (0.36, 0.36, 0.40), (0.22, 0.20, 0.26)),
    "nucleo":   ((0.36, 0.38, 0.50), (0.60, 0.62, 0.72), (0.30, 0.32, 0.42)),
}


def _hash(a, b):
    s = math.sin(a * 127.1 + b * 311.7) * 43758.5453
    return s - math.floor(s)


def _uv(isl, x, z):
    return (x - isl["cx"]) / isl["r"], (z - isl["cz"]) / isl["r"]


def _dnorm(isl, u, v):
    """Distancia normalizada da borda irregular: 1.0 = costa."""
    a = math.atan2(v, u)
    s = isl["seed"]
    k = 1.0 + 0.13 * math.sin(3.0 * a + s) + 0.07 * math.cos(5.0 * a - 0.7 * s)
    return math.hypot(u, v) / k


def island_edge(isl, x, z):
    """1 no centro, 0 na costa, None fora da ilha."""
    u, v = _uv(isl, x, z)
    d = _dnorm(isl, u, v)
    return None if d > 1.0 else 1.0 - d


def in_plano(isl, x, z):
    pl = isl.get("plano")
    if not pl:
        return False
    u, v = _uv(isl, x, z)
    return math.hypot(u - pl["u"], v - pl["v"]) / pl["pr"] < 1.05


def island_height(isl, x, z):
    """Altura do terreno da ilha em (x, z). Fora da ilha devolve None."""
    u, v = _uv(isl, x, z)
    d = _dnorm(isl, u, v)
    if d > 1.0:
        return None
    edge = 1.0 - d
    s = isl["seed"]
    n1 = math.sin(u * 3.1 + s) * math.cos(v * 2.7 - s) * 0.5 + 0.5
    n2 = math.sin(u * 7.9 - v * 5.3 + s * 1.7) * 0.5 + 0.5
    # praia baixa na costa, colinas e cristas que sobem para o interior
    h = isl["y0"] - 2.5 + 8.0 * edge ** 1.25 + (3.5 * n1 + 1.8 * n2 * n2) * edge ** 0.6
    pico = isl.get("pico", 0.0)
    if pico:
        h += pico * max(0.0, 1.0 - d * 1.5) ** 2
    pl = isl.get("plano")
    if pl:
        dd = math.hypot(u - pl["u"], v - pl["v"]) / pl["pr"]
        f = min(1.0, max(0.0, (1.0 - dd) / 0.25))  # 1 no miolo do planalto, 0 na borda
        h = h * (1.0 - f) + (isl["y0"] + pl["dh"]) * f
    return h


def ground_height(islands, x, z):
    """Altura do chao no ponto, ou None se estiver no mar."""
    best = None
    for isl in islands:
        h = island_height(isl, x, z)
        if h is not None and (best is None or h > best):
            best = h
    return best


def build_island_geometry(isl):
    """Vertices (x, y, z, r, g, b, a) e indices de uma ilha, com cor por tema, faixa de areia e pedra."""
    r = isl["r"]
    cx, cz = isl["cx"], isl["cz"]
    grass, sand, rock = THEMES[isl["tema"]]
    n = GRID
    half = r * 1.25
    step = 2.0 * half / (n - 1)
    verts = []
    heights = []
    for j in range(n):
        for i in range(n):
            x = cx - half + i * step
            z = cz - half + j * step
            h = island_height(isl, x, z)
            if h is None:
                h = UNDERWATER  # fora da ilha: fica debaixo do mar, nao aparece como placa
            heights.append(h)
    for j in range(n):
        for i in range(n):
            k = j * n + i
            x = cx - half + i * step
            z = cz - half + j * step
            h = heights[k]
            # inclinacao aproximada para escolher pedra nas encostas
            hx1 = heights[j * n + min(i + 1, n - 1)]
            hx0 = heights[j * n + max(i - 1, 0)]
            hz1 = heights[min(j + 1, n - 1) * n + i]
            hz0 = heights[max(j - 1, 0) * n + i]
            slope = math.hypot((hx1 - hx0) / (2 * step), (hz1 - hz0) / (2 * step))
            edge = island_edge(isl, x, z)
            tint = 0.92 + 0.16 * _hash(i, j)
            if edge is None or edge < 0.14:
                base = sand
            elif slope > 0.55:
                base = rock
            else:
                base = grass
            col = (min(1.0, base[0] * tint), min(1.0, base[1] * tint), min(1.0, base[2] * tint), 1.0)
            dhx = (hx1 - hx0) / (2 * step)
            dhz = (hz1 - hz0) / (2 * step)
            nl = math.sqrt(dhx * dhx + 1.0 + dhz * dhz)
            verts.extend((x, h, z, -dhx / nl, 1.0 / nl, -dhz / nl, col[0], col[1], col[2], col[3]))
    idx = []
    for j in range(n - 1):
        for i in range(n - 1):
            a = j * n + i
            b = a + 1
            c = a + n
            d = c + 1
            idx.extend((a, c, b, b, c, d))
    return verts, idx


def grass_spots(isl):
    """Tufos de grama: (x, y, z, escala, semente). So no gramado, fora da praia e do planalto."""
    out = []
    base = int(isl["seed"] * 1000)
    for k in range(GRASS_N):
        salt = base + 5000 + k * 3
        a = _hash(salt * 0.37, isl["seed"] + k * 0.11) * 2.0 * math.pi
        d = math.sqrt(_hash(k * 1.7 + 0.2, salt * 0.13))
        x = isl["cx"] + math.cos(a) * d * isl["r"]
        z = isl["cz"] + math.sin(a) * d * isl["r"]
        y = island_height(isl, x, z)
        if y is None or y < 0.6:
            continue
        edge = island_edge(isl, x, z)
        if edge is None or edge < 0.16:
            continue
        if in_plano(isl, x, z):
            continue
        s = 0.7 + 0.6 * _hash(salt, 2.9)
        out.append((x, y, z, s, salt))
    return out


def build_sea():
    """Mar plano em grade. Alpha 0.0 marca a agua para o shader pintar ondas e brilho."""
    size = SEA_SIZE / 2.0
    n = SEA_CELLS + 1
    step = SEA_SIZE / SEA_CELLS
    verts = []
    for j in range(n):
        for i in range(n):
            x = -size + i * step
            z = -size + j * step
            r, g, b = _sea_color(x, z)
            verts.extend((x, SEA_Y, z, 0.0, 1.0, 0.0, r, g, b, 0.0))
    idx = []
    for j in range(n - 1):
        for i in range(n - 1):
            a = j * n + i
            b = a + 1
            c = a + n
            d = c + 1
            idx.extend((a, c, b, b, c, d))
    return verts, idx


def _sea_color(x, z):
    """Cor da agua pela distancia da costa mais proxima: espuma, raso, meio e fundo."""
    dmin = min(math.hypot(x - i["cx"], z - i["cz"]) - i["r"] for i in ISLANDS)
    stops = [
        (0.0, (0.93, 0.98, 1.00)),    # espuma na praia
        (3.0, (0.55, 0.92, 0.90)),    # turquesa raso
        (14.0, (0.14, 0.72, 0.78)),   # azul-verde
        (45.0, (0.07, 0.46, 0.70)),   # azul
        (120.0, (0.04, 0.26, 0.56)),  # azul-escuro fundo
    ]
    if dmin <= stops[0][0]:
        return stops[0][1]
    for (d0, c0), (d1, c1) in zip(stops, stops[1:]):
        if dmin <= d1:
            f = (dmin - d0) / (d1 - d0)
            return tuple(c0[k] + (c1[k] - c0[k]) * f for k in range(3))
    return stops[-1][1]


def _spot(isl, salt, dmax):
    """Ponto aleatorio (fixo pela semente) dentro da ilha, ate dmax do raio. None se nao houver chao."""
    a = _hash(isl["seed"] * 7.3 + salt, salt * 0.61 + 1.7) * 2.0 * math.pi
    d = math.sqrt(_hash(salt * 1.3 + 0.4, isl["seed"] * 2.1 + salt)) * dmax
    x = isl["cx"] + math.cos(a) * d * isl["r"]
    z = isl["cz"] + math.sin(a) * d * isl["r"]
    y = island_height(isl, x, z)
    return None if y is None else (x, y, z)


# tipo, quantidade, raio maximo (fracao da ilha), escala base
_SCATTER = [
    ("pinheiro", 9, 0.70, 1.0),
    ("pedra", 7, 0.88, 1.0),
    ("arbusto", 10, 0.72, 0.9),
    ("flor", 22, 0.66, 0.6),
    ("caixa", 3, 0.50, 1.0),
    ("barril", 2, 0.50, 1.0),
]


def scatter(isl):
    """Objetos naturais da ilha: (tipo, x, y, z, escala, semente_local)."""
    out = []
    salt = int(isl["seed"] * 1000)
    for kind, n, dmax, sc in _SCATTER:
        for _ in range(n):
            salt += 1
            p = _spot(isl, salt, dmax)
            if p is None or in_plano(isl, p[0], p[2]):
                continue
            s = sc * (0.8 + 0.5 * _hash(salt, 3.3))
            out.append((kind, p[0], p[1], p[2], s, salt))
    return out


def structures(isl):
    """Estruturas da ilha: (tipo, x, y, z, escala, semente, dir_x, dir_z). dir so vale para docas."""
    out = []
    salt = int(isl["seed"] * 5000) + 900
    for kind, n, dmax in isl.get("estr", []):
        for _ in range(n):
            salt += 1
            s = 0.9 + 0.35 * _hash(salt, 5.5)
            if kind == "cristal" and isl.get("plano"):
                # ilha com platao plano (cidade): os cristais ficam num anel logo fora do platao,
                # senao todos cairiam dentro do platao e seriam descartados
                p = None
                for tent in range(8):
                    a = _hash(salt * 1.7 + tent, 3.1) * 2.0 * math.pi
                    rr = isl["r"] * (0.75 + 0.04 * _hash(salt * 0.9 + tent, 4.4))
                    x = isl["cx"] + math.cos(a) * rr
                    z = isl["cz"] + math.sin(a) * rr
                    y = island_height(isl, x, z)
                    if y is not None and not in_plano(isl, x, z):
                        p = (x, y, z)
                        break
                if p is not None:
                    out.append((kind, p[0], p[1], p[2], s, salt, 0.0, 0.0))
                continue
            if kind == "doca":
                # doca na beira da ilha, apontando para fora (para o mar)
                a = _hash(salt * 0.9, 2.2) * 2.0 * math.pi
                ca, sa = math.cos(a), math.sin(a)
                x = isl["cx"] + ca * 0.9 * isl["r"]
                z = isl["cz"] + sa * 0.9 * isl["r"]
                y = island_height(isl, x, z)
                if y is None:
                    continue
                if abs(ca) > abs(sa):
                    dx, dz = (1.0 if ca > 0 else -1.0), 0.0
                else:
                    dx, dz = 0.0, (1.0 if sa > 0 else -1.0)
                out.append((kind, x, y, z, s, salt, dx, dz))
                continue
            p = _spot(isl, salt, dmax)
            if p is None or in_plano(isl, p[0], p[2]):
                continue
            out.append((kind, p[0], p[1], p[2], s, salt, 0.0, 0.0))
    return out
