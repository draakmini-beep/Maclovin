"""Nucleo do MCLOVIN: jogador, camera em terceira pessoa, arma de gravidade e mundo fisico."""
import math
import engine as E
import scene as S
import fisica as F
import world as W
from models import MB
from engine import pose

VEL_ANDAR = 7.5
VEL_VOO = 13.0
PULO = 9.5
ALTURA = 2.1
RAIO_JOG = 0.7
ALCANCE_GRAV = 24.0
DIST_SEGURAR = 6.0
FORCA_ARREMESSO = 42.0
DIST_CAMERA = 10.0
PITCH_CAMERA = 0.30
# voo com limitacao: a energia gasta ao voar e recarrega no chao (VOO_LIMITADO=False = voo sem limite)
VOO_LIMITADO = True
ENERGIA_MAX = 100.0
CONSUMO_VOO = 22.0      # energia por segundo voando
RECARGA_VOO = 14.0      # energia por segundo no chao
DIST_CRISTAL = 7.0      # distancia para ativar um cristal de gravidade


class Jogador:
    def __init__(self, x, z, yaw=0.0):
        self.x, self.y, self.z = x, 0.0, z
        self.yaw = yaw
        self.vx = self.vy = self.vz = 0.0
        self.no_chao = False
        self.voando = False
        self.vida = 100.0
        self.energia = ENERGIA_MAX


class Jogo:
    def __init__(self, canvas, spawn=(0.0, 0.0), voar=False):
        self.eng = E.Engine()
        self.eng.attach(canvas)
        self.fis = F.Fisica(self.eng, W.ISLANDS)
        self.mundo = S.Mundo(self.eng, self.fis)
        self.spawn = spawn
        self.jog = Jogador(spawn[0], spawn[1])
        self.jog.voando = voar
        self.jog.y = self.fis.chao(spawn[0], spawn[1]) or 0.0
        self._monta_jogador()
        self.tempo = 0.0
        self.pitch = PITCH_CAMERA   # + olha para baixo, - olha para cima
        self.eventos = []           # textos para os avisos da tela
        self.cristais = [o for o in self.fis.objetos if o.kind == "cristal"]
        for c in self.cristais:
            c.ativado = False

    def olhar(self, dp):
        """Inclina a camera e a mira para cima (dp<0) ou para baixo (dp>0)."""
        self.pitch = max(-0.6, min(0.9, self.pitch + dp))

    def mirar_no_ponto(self, px, py, pz):
        """Ajusta a inclinacao para a mira apontar ao ponto (usado pelos botoes e testes)."""
        origem, _ = self.mira()
        dh = math.hypot(px - origem[0], pz - origem[2]) or 1e-3
        self.pitch = max(-0.6, min(0.9, -math.atan2(py - origem[1], dh)))

    def _monta_jogador(self):
        mb = MB()
        pele, jaqueta = (0.95, 0.80, 0.65), (0.18, 0.42, 0.80)
        calca, cabelo, oculos = (0.15, 0.18, 0.30), (0.22, 0.16, 0.10), (0.08, 0.08, 0.10)
        mb.box(-0.2, 0.45, 0.0, 0.34, 0.9, 0.4, calca)
        mb.box(0.2, 0.45, 0.0, 0.34, 0.9, 0.4, calca)
        mb.box(0.0, 1.25, 0.0, 0.9, 0.85, 0.5, jaqueta)
        mb.box(-0.62, 1.22, 0.0, 0.26, 0.85, 0.26, jaqueta)
        mb.box(0.62, 1.22, 0.0, 0.26, 0.85, 0.26, jaqueta)
        mb.box(0.0, 2.0, 0.0, 0.62, 0.62, 0.62, pele)
        mb.box(0.0, 2.36, -0.02, 0.66, 0.2, 0.66, cabelo)
        mb.box(0.0, 2.05, 0.32, 0.56, 0.14, 0.06, oculos)
        verts, idx = mb.finish()
        j = self.jog
        self.handle_jog = self.eng.objeto(verts, idx,
                                          lambda: pose(j.x, j.y, j.z, yaw=j.yaw + math.pi))

    def _chao(self, x, z):
        return self.fis.chao(x, z)

    def update(self, dt, aspect=16.0 / 9.0, jx=0.0, jy=0.0, pular=False, descer=False):
        dt = min(dt, 1.0 / 20.0)
        self.tempo += dt
        self._mover_jogador(dt, jx, jy, pular, descer)
        origem, direcao = self.mira()
        if self.fis.segurado is not None:
            # objeto erguido DIST_SEGURAR a frente, na direcao horizontal da mira
            hx, hz = direcao[0], direcao[2]
            n = math.sqrt(hx * hx + hz * hz) or 1.0
            alvo = (origem[0] + hx / n * DIST_SEGURAR, 0.0,
                    origem[2] + hz / n * DIST_SEGURAR)
            self.fis.segurar_em(alvo, dt)
        self.fis.update(dt)
        self.eventos.extend(self.fis.eventos)
        self.fis.eventos = []
        self._checa_cristais()
        self.mundo.update(dt)
        self._camera(aspect)

    # --- avisos, cristais e voo -------------------------------------------
    def drenar_eventos(self):
        """Textos novos desde a ultima chamada (para os avisos da tela)."""
        ev, self.eventos = self.eventos, []
        return ev

    def objetivo(self):
        """(cristais ativados, total de cristais que ainda existem ou ja foram ativados)."""
        ativados = sum(1 for c in self.cristais if c.ativado)
        total = sum(1 for c in self.cristais if c.ativado or c in self.fis.objetos)
        return ativados, total

    def _checa_cristais(self):
        j = self.jog
        ativou = False
        for c in self.cristais:
            if c.ativado or c not in self.fis.objetos:
                continue
            dx, dz = c.x - j.x, c.z - j.z
            dy = (c.y + c.altura * 0.5) - (j.y + 1.0)
            if dx * dx + dz * dz <= DIST_CRISTAL * DIST_CRISTAL and abs(dy) < 6.0:
                c.ativado = True
                ativou = True
                a, t = self.objetivo()
                self.eventos.append("Cristal ativado! (%d/%d)" % (a, t))
        if ativou:
            a, t = self.objetivo()
            if a >= t and t > 0:
                self.eventos.append("Todos os cristais ativados! Volte à Ilha do Farol.")

    def girar(self, dyaw):
        """Gira o jogador (e a camera) em torno do eixo vertical."""
        self.jog.yaw += dyaw

    def alternar_voo(self):
        """Liga/desliga o voo. Devolve o novo estado."""
        j = self.jog
        if not j.voando and VOO_LIMITADO and j.energia <= 0.0:
            self.eventos.append("Sem energia para voar! Espere recarregar no chão.")
            return False
        j.voando = not j.voando
        j.vy = 0.0
        j.no_chao = False
        self.eventos.append("Voo ligado" if j.voando else "Voo desligado")
        return j.voando

    def _mover_jogador(self, dt, jx, jy, pular, descer):
        j = self.jog
        fx, fz = -math.sin(j.yaw), -math.cos(j.yaw)
        rx, rz = math.cos(j.yaw), -math.sin(j.yaw)
        mx = rx * jx + fx * jy
        mz = rz * jx + fz * jy
        m = math.hypot(mx, mz)
        if m > 1.0:
            mx, mz = mx / m, mz / m
        if j.voando:
            if VOO_LIMITADO:
                j.energia -= CONSUMO_VOO * dt
                if j.energia <= 0.0:
                    j.energia = 0.0
                    j.voando = False
                    j.vy = 0.0
                    self.eventos.append("Sem energia para voar! Espere recarregar no chão.")
            j.vx, j.vz = mx * VEL_VOO, mz * VEL_VOO
            j.vy = (VEL_VOO * 0.8 if pular else 0.0) - (VEL_VOO * 0.8 if descer else 0.0)
            j.x += j.vx * dt
            j.y += j.vy * dt
            j.z += j.vz * dt
            g = self._chao(j.x, j.z)
            if g is not None and j.y < g + 1.0:
                j.y = g + 1.0
        else:
            if j.no_chao:
                j.energia = min(ENERGIA_MAX, j.energia + RECARGA_VOO * dt)
            j.vx, j.vz = mx * VEL_ANDAR, mz * VEL_ANDAR
            j.vy -= F.GRAVIDADE * dt
            if pular and j.no_chao:
                j.vy = PULO
            j.x += j.vx * dt
            j.y += j.vy * dt
            j.z += j.vz * dt
            g = self._chao(j.x, j.z)
            if g is not None and j.y <= g:
                j.y = g
                j.vy = 0.0
                j.no_chao = True
            else:
                j.no_chao = False
            if j.y < -30.0:
                self._renascer()
        self._empurra_objetos()

    def _empurra_objetos(self):
        j = self.jog
        for o in self.fis.objetos:
            if o.estado == "segurado" or o.hp <= 0:
                continue
            if j.y > o.y + o.altura or j.y + ALTURA < o.y:
                continue
            dx, dz = j.x - o.x, j.z - o.z
            d = math.hypot(dx, dz)
            minimo = o.raio + RAIO_JOG
            if d < minimo:
                if d < 1e-4:
                    dx, dz, d = 1.0, 0.0, 1.0
                j.x = o.x + dx / d * minimo
                j.z = o.z + dz / d * minimo

    def _renascer(self):
        j = self.jog
        j.x, j.z = self.spawn
        j.y = self._chao(j.x, j.z) or 0.0
        j.vy = 0.0

    def mira(self):
        """Origem (cabeca do jogador) e direcao da mira, que segue a camera."""
        j = self.jog
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        origem = (j.x, j.y + 1.6, j.z)
        direcao = (-math.sin(j.yaw) * cp, -sp, -math.cos(j.yaw) * cp)
        return origem, direcao

    def _camera(self, aspect):
        j = self.jog
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        alvo = (j.x, j.y + 2.0, j.z)
        olho = (alvo[0] + math.sin(j.yaw) * cp * DIST_CAMERA,
                alvo[1] + sp * DIST_CAMERA,
                alvo[2] + math.cos(j.yaw) * cp * DIST_CAMERA)
        chao = self._chao(olho[0], olho[2]) or 0.0
        if olho[1] < chao + 1.0:
            olho = (olho[0], chao + 1.0, olho[2])
        self.eng.set_camera(aspect, olho, alvo)

    # --- acoes do botao GRAVIDADE, PULSO e SOLTAR ----------------------
    def acao_gravidade(self):
        """Pega o objeto mirado; se ja estiver segurando, arremessa."""
        origem, direcao = self.mira()
        if self.fis.segurado is not None:
            # arremessa do objeto em direcao ao PONTO DO RETICULO (alvo na mira ou 24 unidades a frente)
            o = self.fis.segurado
            alvo = self.fis.mirar(origem, direcao, ALCANCE_GRAV)
            if alvo is not None:
                px, py, pz = alvo.x, alvo.y + alvo.altura * 0.5, alvo.z
            else:
                px = origem[0] + direcao[0] * ALCANCE_GRAV
                py = origem[1] + direcao[1] * ALCANCE_GRAV
                pz = origem[2] + direcao[2] * ALCANCE_GRAV
            vx, vy, vz = px - o.x, py - (o.y + o.altura * 0.5), pz - o.z
            n = math.sqrt(vx * vx + vy * vy + vz * vz) or 1.0
            self.fis.soltar((vx / n, vy / n, vz / n), FORCA_ARREMESSO)
            return "arremessou"
        o = self.fis.mirar(origem, direcao, ALCANCE_GRAV)
        if o is not None and self.fis.pegar(o):
            return "pegou " + o.kind
        return "nada na mira"

    def acao_soltar(self):
        self.fis.soltar()

    def acao_pulso(self):
        origem, direcao = self.mira()
        self.fis.pulso(origem, direcao)
