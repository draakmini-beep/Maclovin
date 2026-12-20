"""Fisica do MCLOVIN: estruturas e objetos caem, sao erguidos e arremessados com a gravidade,
batem uns nos outros, quebram e viram detritos e poeira."""
import math
import random
import world as W
import estruturas as ES
from engine import pose
from models import MB

GRAVIDADE = 26.0
VOO_PROPULSAO = 0.9      # segundos em que o arremesso segue reto (gravidade invertida)
VIDA_DETRITO = 7.0
VIDA_POEIRA = 1.0
MAX_DETRITOS = 160
MIN_IMPACTO_DANO = 12.0  # velocidade de queda que comeca a causar dano
ALTURA_SEGURAR = 2.5     # altura (base do objeto) acima do chao enquanto e erguido


class Objeto:
    def __init__(self, eng, verts, idx, info, x, y, z, yaw=0.0):
        self.raio = info["raio"]
        self.altura = info["altura"]
        self.massa = info["massa"]
        self.hp = float(info["vida"])
        self.cor = info["cor"]
        self.x, self.y, self.z = x, y, z
        self.vx = self.vy = self.vz = 0.0
        self.yaw = yaw
        self.pitch = 0.0
        self.roll = 0.0
        self.giro = 0.0
        self.estado = "parado"   # parado | segurado | voando | detrito
        self.voo_t = 0.0
        self.vida = None         # so para detritos e poeira
        self.kind = info.get("nome", "")
        self.handle = eng.objeto(verts, idx, self.modelo)

    def modelo(self):
        return pose(self.x, self.y, self.z, yaw=self.yaw, pitch=self.pitch, roll=self.roll)

    def velocidade(self):
        return math.sqrt(self.vx * self.vx + self.vy * self.vy + self.vz * self.vz)


def criar(eng, kind, x, y, z, s, salt, yaw=0.0):
    verts, idx, info = ES.construir(kind, s, salt)
    info["nome"] = kind
    return Objeto(eng, verts, idx, info, x, y, z, yaw)


NOMES = {"casa": "Casa", "predio": "Prédio", "torre": "Torre", "ruina": "Ruína",
         "chamine": "Chaminé", "tanque": "Tanque", "moinho": "Moinho", "cristal": "Cristal",
         "caixa": "Caixa", "barril": "Barril", "pedra": "Pedra"}


class Fisica:
    def __init__(self, eng, ilhas):
        self.eng = eng
        self.ilhas = ilhas
        self.objetos = []
        self.detritos = []
        self.segurado = None
        self.rng = random.Random(7)
        self.eventos = []        # textos para os avisos da tela (ex.: "Prédio destruído!")

    def adicionar(self, o):
        self.objetos.append(o)
        return o

    def chao(self, x, z):
        return W.ground_height(self.ilhas, x, z)

    def update(self, dt):
        dt = min(dt, 1.0 / 20.0)
        for o in list(self.objetos):
            self._mover(o, dt, True)
        for d in list(self.detritos):
            self._mover(d, dt, False)
            d.vida -= dt
            if d.vida <= 0:
                self._tirar(d)
        self._colisoes()
        for o in list(self.objetos):
            if o.hp <= 0:
                self.destruir(o)

    def _mover(self, o, dt, fisico):
        if o.estado == "segurado":
            return
        if o.estado == "parado" and o.vx == 0.0 and o.vy == 0.0 and o.vz == 0.0:
            return  # repouso
        if o.voo_t > 0.0:
            o.voo_t -= dt
        else:
            o.vy -= GRAVIDADE * dt
        o.x += o.vx * dt
        o.y += o.vy * dt
        o.z += o.vz * dt
        if o.giro:
            o.yaw += o.giro * dt
        g = self.chao(o.x, o.z)
        if g is None:
            if o.y < -30.0:
                self._tirar(o)
            return
        if o.y <= g:
            impacto = -o.vy
            o.y = g
            if fisico and impacto > MIN_IMPACTO_DANO:
                o.hp -= (impacto - MIN_IMPACTO_DANO) * 1.2 * (1.0 + o.massa / 150.0)
                self.poeira(o.x, o.y, o.z, 4)
            o.vy = -o.vy * 0.25 if o.vy < -3.0 else 0.0
            k = math.exp(-6.0 * dt)
            o.vx *= k
            o.vz *= k
            o.giro *= k
            if o.vy == 0.0 and abs(o.vx) + abs(o.vz) < 0.3:
                o.vx = o.vz = 0.0
                o.giro = 0.0
                if o.estado == "voando":
                    o.estado = "parado"

    def _colisoes(self):
        objs = self.objetos
        for a in objs:
            if a.estado != "voando" or a.hp <= 0:
                continue
            va = a.velocidade()
            if va < 6.0:
                continue
            for b in objs:
                if b is a or b.hp <= 0 or b.estado == "segurado":
                    continue
                dx, dz = b.x - a.x, b.z - a.z
                if dx * dx + dz * dz > (a.raio + b.raio) ** 2:
                    continue
                if a.y > b.y + b.altura or b.y > a.y + a.altura:
                    continue
                f = a.massa / (a.massa + b.massa)
                b.hp -= va * 1.1
                a.hp -= va * 0.35
                b.vx += a.vx * f * 1.2
                b.vy += max(a.vy, 0.0) * f * 0.6 + 2.0
                b.vz += a.vz * f * 1.2
                if b.estado == "parado":
                    b.estado = "voando"
                a.vx *= 0.35
                a.vy *= 0.35
                a.vz *= 0.35
                self.poeira(a.x, a.y + a.altura * 0.5, a.z, 8)
                break

    def _tirar(self, o):
        if o in self.objetos:
            self.objetos.remove(o)
        if o in self.detritos:
            self.detritos.remove(o)
        if self.segurado is o:
            self.segurado = None
        self.eng.remover(o.handle)

    def destruir(self, o):
        if o not in self.objetos:
            return
        self._tirar(o)
        self.eventos.append("%s destruído!" % NOMES.get(o.kind, "Objeto"))
        n = int(min(16, 4 + o.massa ** 0.45 * 0.6))
        for _ in range(n):
            tam = max(0.35, o.raio * 0.5 * (0.5 + self.rng.random()))
            px = o.x + (self.rng.random() - 0.5) * o.raio * 1.5
            py = o.y + self.rng.random() * o.altura * 0.9 + 0.3
            pz = o.z + (self.rng.random() - 0.5) * o.raio * 1.5
            d = self.detrito(px, py, pz, tam, o.cor, VIDA_DETRITO)
            d.vx = (px - o.x) * 1.1 + (self.rng.random() - 0.5) * 5.0
            d.vz = (pz - o.z) * 1.1 + (self.rng.random() - 0.5) * 5.0
            d.vy = 5.0 + self.rng.random() * 10.0
            d.giro = (self.rng.random() - 0.5) * 8.0
            d.estado = "voando"
        self.poeira(o.x, o.y + o.altura * 0.5, o.z, 10)

    def detrito(self, x, y, z, tam, cor, vida):
        mb = MB()
        mb.box(0.0, tam * 0.5, 0.0, tam, tam * 0.8, tam * 0.9, cor)
        verts, idx = mb.finish()
        info = dict(raio=tam * 0.6, altura=tam, massa=1.0, vida=1, cor=cor)
        d = Objeto(self.eng, verts, idx, info, x, y, z, self.rng.random() * 6.28)
        d.estado = "detrito"
        d.vida = vida
        self.detritos.append(d)
        while len(self.detritos) > MAX_DETRITOS:
            self._tirar(self.detritos[0])
        return d

    def poeira(self, x, y, z, n):
        for _ in range(n):
            tam = 0.5 + self.rng.random() * 0.7
            d = self.detrito(x + (self.rng.random() - 0.5) * 2.0, y + self.rng.random() * 2.0,
                             z + (self.rng.random() - 0.5) * 2.0, tam, (0.84, 0.82, 0.78), VIDA_POEIRA)
            d.vx = (self.rng.random() - 0.5) * 4.0
            d.vz = (self.rng.random() - 0.5) * 4.0
            d.vy = 2.0 + self.rng.random() * 3.0
            d.estado = "voando"

    def mirar(self, origem, direcao, alcance=24.0, cone=0.30):
        """Objeto mais alinhado com a mira, dentro do alcance e do cone. None se nenhum."""
        ox, oy, oz = origem
        dx, dy, dz = direcao
        limite = math.cos(cone)
        melhor, melhor_dist = None, None
        for o in self.objetos:
            if o.estado == "segurado" or o.hp <= 0:
                continue
            vx = o.x - ox
            vy = o.y + o.altura * 0.5 - oy
            vz = o.z - oz
            dist = math.sqrt(vx * vx + vy * vy + vz * vz)
            if dist < 1e-3 or dist > alcance:
                continue
            c = (vx * dx + vy * dy + vz * dz) / dist
            # dentro do cone, pega o MAIS PROXIMO (nao o mais alinhado)
            if c > limite and (melhor_dist is None or dist < melhor_dist):
                melhor, melhor_dist = o, dist
        return melhor

    def pegar(self, o):
        if self.segurado is not None or o is None:
            return False
        self.segurado = o
        o.estado = "segurado"
        o.vx = o.vy = o.vz = 0.0
        o.voo_t = 0.0
        return True

    def segurar_em(self, alvo, dt):
        o = self.segurado
        if o is None:
            return
        k = min(1.0, dt * 9.0 / (1.0 + o.massa / 120.0))  # objetos pesados seguem mais devagar
        o.x += (alvo[0] - o.x) * k
        o.z += (alvo[2] - o.z) * k
        # flutua ALTURA_SEGURAR acima do chao do ponto mirado (acompanha o relevo)
        g_alvo = self.chao(alvo[0], alvo[2])
        if g_alvo is None:
            g_alvo = self.chao(o.x, o.z) or 0.0
        o.y += (g_alvo + ALTURA_SEGURAR - o.y) * k
        g = self.chao(o.x, o.z)
        if g is not None and o.y < g + 0.2:
            o.y = g + 0.2
        o.yaw += dt * 0.6

    def soltar(self, direcao=None, forca=0.0):
        o = self.segurado
        if o is None:
            return
        self.segurado = None
        o.estado = "voando"
        o.voo_t = 0.0
        if direcao is not None and forca > 0.0:
            dx, dy, dz = direcao
            f = forca / (1.0 + o.massa / 250.0)
            o.vx, o.vy, o.vz = dx * f, dy * f, dz * f
            o.voo_t = VOO_PROPULSAO
            o.giro = (self.rng.random() - 0.5) * 3.0
        else:
            o.vx = o.vy = o.vz = 0.0

    def pulso(self, origem, direcao, alcance=16.0, forca=34.0):
        """Pulso de gravidade: empurra tudo em volta, mais forte para quem esta na direcao da mira."""
        ox, oy, oz = origem
        dx, dy, dz = direcao
        for o in self.objetos + self.detritos:
            if o.estado == "segurado":
                continue
            vx = o.x - ox
            vy = o.y + o.altura * 0.5 - oy
            vz = o.z - oz
            dist = math.sqrt(vx * vx + vy * vy + vz * vz)
            if dist < 1e-3 or dist > alcance:
                continue
            f = 1.0 - dist / alcance
            ux, uy, uz = vx / dist, vy / dist, vz / dist
            if ux * dx + uy * dy + uz * dz > 0.5:
                f *= 1.5
            imp = forca * f / (1.0 + o.massa / 150.0)
            o.vx += ux * imp
            o.vy += uy * imp + 3.0 * f
            o.vz += uz * imp
            if o.estado == "parado":
                o.estado = "voando"
            if o in self.objetos and f > 0.5:
                o.hp -= 3.0 * f
        self.poeira(ox + dx * 2.0, oy + dy * 2.0, oz + dz * 2.0, 4)
