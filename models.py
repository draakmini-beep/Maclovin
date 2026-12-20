"""Formas basicas (caixa, cone, prisma, octaedro) em triangulos.

Cada vertice guarda posicao (3), normal (3) e cor com alpha (4): 10 floats.
Alpha 1.0 = opaco, 0.5 = vidro/metal (reflete o ceu). A luz e feita no shader.
"""
import math


class MB:
    def __init__(self, k=1.0):
        self.v = []
        self.i = []
        self.k = k  # escala aplicada a todos os pontos

    def _tri(self, p0, p1, p2, col, c):
        k = self.k
        a = (p0[0] * k, p0[1] * k, p0[2] * k)
        b = (p1[0] * k, p1[1] * k, p1[2] * k)
        q = (p2[0] * k, p2[1] * k, p2[2] * k)
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = q[0] - a[0], q[1] - a[1], q[2] - a[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        nx, ny, nz = nx / ln, ny / ln, nz / ln
        if c is not None:  # normal para fora, a partir do centro da forma
            mx = (a[0] + b[0] + q[0]) / 3.0 - c[0] * k
            my = (a[1] + b[1] + q[1]) / 3.0 - c[1] * k
            mz = (a[2] + b[2] + q[2]) / 3.0 - c[2] * k
            if nx * mx + ny * my + nz * mz < 0:
                nx, ny, nz = -nx, -ny, -nz
        alpha = col[3] if len(col) > 3 else 1.0
        n0 = len(self.v) // 10
        for p in (a, b, q):
            self.v.extend((p[0], p[1], p[2], nx, ny, nz, col[0], col[1], col[2], alpha))
        self.i.extend((n0, n0 + 1, n0 + 2))

    def box(self, cx, cy, cz, sx, sy, sz, col):
        x0, x1 = cx - sx / 2.0, cx + sx / 2.0
        y0, y1 = cy - sy / 2.0, cy + sy / 2.0
        z0, z1 = cz - sz / 2.0, cz + sz / 2.0
        c = (cx, cy, cz)
        p = {
            "a": (x0, y0, z0), "b": (x1, y0, z0), "c": (x1, y0, z1), "d": (x0, y0, z1),
            "e": (x0, y1, z0), "f": (x1, y1, z0), "g": (x1, y1, z1), "h": (x0, y1, z1),
        }
        for face in ("efgh", "adcb", "abfe", "dhgc", "aehd", "bcgf"):
            q = [p[k] for k in face]
            self._tri(q[0], q[1], q[2], col, c)
            self._tri(q[0], q[2], q[3], col, c)
        return self

    def cone(self, cx, cy, cz, rad, h, col, n=8):
        apex = (cx, cy + h, cz)
        c = (cx, cy + h * 0.35, cz)
        ring = [(cx + rad * math.cos(2 * math.pi * k / n), cy, cz + rad * math.sin(2 * math.pi * k / n))
                for k in range(n)]
        for k in range(n):
            self._tri(apex, ring[k], ring[(k + 1) % n], col, c)
        return self

    def prism(self, cx, cy, cz, rad, h, col, n=8, top=True):
        c = (cx, cy + h / 2.0, cz)
        r0 = [(cx + rad * math.cos(2 * math.pi * k / n), cy, cz + rad * math.sin(2 * math.pi * k / n))
              for k in range(n)]
        r1 = [(p[0], cy + h, p[2]) for p in r0]
        for k in range(n):
            k2 = (k + 1) % n
            self._tri(r0[k], r0[k2], r1[k2], col, c)
            self._tri(r0[k], r1[k2], r1[k], col, c)
        if top:
            t = (cx, cy + h, cz)
            for k in range(n):
                self._tri(t, r1[k], r1[(k + 1) % n], col, c)
        return self

    def octa(self, cx, cy, cz, rx, ry, rz, col):
        c = (cx, cy, cz)
        top = (cx, cy + ry, cz)
        bot = (cx, cy - ry, cz)
        eq = [(cx + rx, cy, cz), (cx, cy, cz + rz), (cx - rx, cy, cz), (cx, cy, cz - rz)]
        for k in range(4):
            self._tri(top, eq[k], eq[(k + 1) % 4], col, c)
            self._tri(bot, eq[(k + 1) % 4], eq[k], col, c)
        return self

    def finish(self):
        return self.v, self.i
