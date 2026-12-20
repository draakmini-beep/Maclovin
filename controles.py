"""HUD do MCLOVIN: joystick, arrastar para olhar, botoes, avisos, objetivo e introducao.

Os toques sao tratados aqui direto (sem despachar para filhos), entao um widget
Label filho nunca 'rouba' um toque. Cada quadro, o app chama ler() para pegar a entrada.
"""
import math
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.graphics import Color, Ellipse, Rectangle
from kivy.metrics import dp

HISTORIA = (
    "MCLOVIN\n\n"
    "Você é McLovin, um mecânico de rádios que caiu de avião no arquipélago.\n\n"
    "O farol da Ilha do Farol está apagado, e as Sombras tomaram as ilhas.\n"
    "Os Cristais de Gravidade seguram o arquipélago no lugar. Quando eles "
    "se apagam, as ilhas começam a cair.\n\n"
    "Use a ARMA DE GRAVIDADE para erguer, arremessar e quebrar o que estiver na mira. "
    "Voe com a energia que você tiver.\n\n"
    "Ative os cristais, e descubra o que aconteceu com o cientista Otávio Vaz."
)


class Botao:
    """Botao circular. 'segura' = fica ativo enquanto o dedo estiver nele;
    'toque' = gera um evento (apertou) a cada toque."""

    def __init__(self, nome, texto, dx, dy, r, modo, cor):
        self.nome = nome
        self.texto = texto
        self.dx = dx          # distancia da borda direita
        self.dy = dy          # distancia da borda inferior
        self.r = r
        self.modo = modo
        self.cor = cor
        self.pressionado = False
        self.apertou = False
        self.cx = self.cy = 0.0
        self.rotulo = None


class Controles(Widget):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.toques = {}                  # uid -> 'joy' | 'olhar' | nome do botao
        self.joy_vetor = [0.0, 0.0]       # x (direita+), y (frente+), em -1..1
        self.joy_knob = None
        self.olhar_dx = 0.0
        self.olhar_dy = 0.0
        self.intro = True
        self.avisos = []                  # [texto, tempo restante]
        self.objetivo_texto = ""
        self.energia = 1.0
        self.erro_texto = ""

        self.botoes = {
            "GRAVIDADE": Botao("GRAVIDADE", "GRAVIDADE", 100, 100, 54, "toque", (0.25, 0.75, 1.0)),
            "PULSO": Botao("PULSO", "PULSO", 220, 78, 36, "toque", (1.0, 0.55, 0.20)),
            "PULAR": Botao("PULAR", "PULAR", 100, 218, 40, "segura", (0.35, 0.90, 0.45)),
            "DESCER": Botao("DESCER", "DESCER", 220, 186, 34, "segura", (0.70, 0.70, 0.75)),
            "VOAR": Botao("VOAR", "VOAR", 340, 96, 34, "toque", (0.85, 0.45, 1.0)),
        }
        self.joy_r = dp(72)
        self.joy_dx = dp(118)            # centro do joystick a partir da borda esquerda/inferior
        self.joy_dy = dp(118)

        self.lbl_objetivo = Label(text="", font_size=dp(13), halign="left", valign="top",
                                  color=(1, 1, 1, 1), size_hint=(None, None))
        self.lbl_avisos = Label(text="", font_size=dp(15), halign="center", valign="top",
                                color=(1, 1, 1, 1), size_hint=(None, None))
        self.lbl_intro = Label(text=HISTORIA, font_size=dp(15), halign="center", valign="middle",
                               color=(1, 1, 1, 1), size_hint=(None, None))
        self.lbl_intro_dica = Label(text="Toque na tela para começar", font_size=dp(14),
                                    halign="center", valign="middle",
                                    color=(1, 0.9, 0.5, 1), size_hint=(None, None))
        self.lbl_erro = Label(text="", font_size=dp(12), halign="left", valign="top",
                              color=(1, 0.5, 0.5, 1), size_hint=(None, None))
        for b in self.botoes.values():
            b.rotulo = Label(text=b.texto, font_size=dp(11), halign="center", valign="middle",
                             color=(1, 1, 1, 1), size_hint=(None, None))
            self.add_widget(b.rotulo)
        for lbl in (self.lbl_objetivo, self.lbl_avisos, self.lbl_intro,
                    self.lbl_intro_dica, self.lbl_erro):
            self.add_widget(lbl)

        self.bind(pos=self._layout, size=self._layout)
        self._layout()

    # --- layout -----------------------------------------------------------
    def _layout(self, *a):
        x0, y0, w, h = self.x, self.y, self.width, self.height
        for b in self.botoes.values():
            b.cx = x0 + w - dp(b.dx)
            b.cy = y0 + dp(b.dy)
            if b.rotulo is not None:
                b.rotulo.size = (dp(96), dp(20))
                b.rotulo.text_size = b.rotulo.size
                b.rotulo.center = (b.cx, b.cy)
        self.lbl_objetivo.size = (w * 0.6, dp(60))
        self.lbl_objetivo.text_size = self.lbl_objetivo.size
        self.lbl_objetivo.pos = (x0 + dp(14), y0 + h - dp(64))
        self.lbl_avisos.size = (min(w * 0.7, dp(620)), dp(150))
        self.lbl_avisos.text_size = self.lbl_avisos.size
        self.lbl_avisos.pos = (x0 + (w - self.lbl_avisos.width) / 2.0, y0 + h - dp(170))
        self.lbl_intro.size = (w * 0.82, h * 0.72)
        self.lbl_intro.text_size = self.lbl_intro.size
        self.lbl_intro.pos = (x0 + (w - self.lbl_intro.width) / 2.0, y0 + h * 0.22)
        self.lbl_intro_dica.size = (w, dp(30))
        self.lbl_intro_dica.text_size = self.lbl_intro_dica.size
        self.lbl_intro_dica.pos = (x0, y0 + dp(18))
        self.lbl_erro.size = (w * 0.9, h * 0.8)
        self.lbl_erro.text_size = self.lbl_erro.size
        self.lbl_erro.pos = (x0 + dp(16), y0 + dp(16))
        self._redesenha()

    def _joy_centro(self):
        return self.x + self.joy_dx, self.y + self.joy_dy

    # --- toques -----------------------------------------------------------
    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return False
        if self.intro:
            self.intro = False
            self._redesenha()
            return True
        for nome, b in self.botoes.items():
            if math.hypot(touch.x - b.cx, touch.y - b.cy) <= b.r + dp(6):
                b.pressionado = True
                if b.modo == "toque":
                    b.apertou = True
                self.toques[touch.uid] = nome
                self._redesenha()
                return True
        cx, cy = self._joy_centro()
        if math.hypot(touch.x - cx, touch.y - cy) <= self.joy_r * 1.4:
            self.toques[touch.uid] = "joy"
            self._atualiza_joy(touch.x, touch.y)
            return True
        self.toques[touch.uid] = "olhar"
        return True

    def on_touch_move(self, touch):
        t = self.toques.get(touch.uid)
        if t is None:
            return False
        if t == "joy":
            self._atualiza_joy(touch.x, touch.y)
        elif t == "olhar":
            self.olhar_dx += touch.dx
            self.olhar_dy += touch.dy
        return True

    def on_touch_up(self, touch):
        t = self.toques.pop(touch.uid, None)
        if t is None:
            return False
        if t == "joy":
            self.joy_vetor = [0.0, 0.0]
            self.joy_knob = None
        elif t in self.botoes:
            self.botoes[t].pressionado = False
        self._redesenha()
        return True

    def _atualiza_joy(self, px, py):
        cx, cy = self._joy_centro()
        dx, dy = px - cx, py - cy
        d = math.hypot(dx, dy)
        if d > self.joy_r:
            dx, dy = dx / d * self.joy_r, dy / d * self.joy_r
        self.joy_vetor = [dx / self.joy_r, dy / self.joy_r]
        self.joy_knob = (cx + dx, cy + dy)

    # --- api para o app -----------------------------------------------------
    def ler(self):
        """Entrada deste quadro. Eventos de toque ('apertou') e olhar sao zerados ao ler."""
        apertou = {n: b.apertou for n, b in self.botoes.items()}
        for b in self.botoes.values():
            b.apertou = False
        dx, dy = self.olhar_dx, self.olhar_dy
        self.olhar_dx = self.olhar_dy = 0.0
        return {
            "jx": 0.0 if self.intro else self.joy_vetor[0],
            "jy": 0.0 if self.intro else self.joy_vetor[1],
            "pular": (not self.intro) and self.botoes["PULAR"].pressionado,
            "descer": (not self.intro) and self.botoes["DESCER"].pressionado,
            "gravidade": (not self.intro) and apertou["GRAVIDADE"],
            "pulso": (not self.intro) and apertou["PULSO"],
            "voar": (not self.intro) and apertou["VOAR"],
            "olhar": (0.0, 0.0) if self.intro else (dx, dy),
        }

    def mostrar_aviso(self, texto, tempo=3.2):
        self.avisos.append([texto, tempo])
        del self.avisos[:-4]           # so os 4 mais recentes
        self._redesenha()

    def definir_objetivo(self, texto):
        if texto != self.objetivo_texto:
            self.objetivo_texto = texto
            self.lbl_objetivo.text = texto

    def definir_energia(self, valor):
        self.energia = max(0.0, min(1.0, valor))

    def mostrar_erro(self, texto):
        self.erro_texto = texto
        self.lbl_erro.text = texto
        self._redesenha()

    def atualizar(self, dt):
        mudou = False
        for a in self.avisos:
            a[1] -= dt
        if any(a[1] <= 0 for a in self.avisos):
            self.avisos = [a for a in self.avisos if a[1] > 0]
            mudou = True
        if self.avisos:
            self.lbl_avisos.text = "\n".join(a[0] for a in self.avisos)
        elif self.lbl_avisos.text:
            self.lbl_avisos.text = ""
        if mudou or self.joy_knob is not None or self.toques or self.intro is False:
            self._redesenha()

    # --- desenho ------------------------------------------------------------
    def _redesenha(self, *a):
        # canvas.before: desenhado ANTES dos filhos (rotulos). canvas.clear() no canvas
        # principal apagaria os canvas dos rotulos, porque o Kivy os guarda la dentro.
        self.canvas.before.clear()
        x0, y0, w, h = self.x, self.y, self.width, self.height
        # filhos nao sao escondidos pelo canvas: controla a opacidade deles aqui
        em_intro = 1.0 if self.intro else 0.0
        self.lbl_intro.opacity = em_intro
        self.lbl_intro_dica.opacity = em_intro
        self.lbl_erro.opacity = 1.0 if self.erro_texto else 0.0
        for b in self.botoes.values():
            b.rotulo.opacity = 0.0 if self.intro else 1.0
        self.lbl_objetivo.opacity = 0.0 if self.intro else 1.0
        self.lbl_avisos.opacity = 0.0 if self.intro else 1.0
        if w <= 0 or h <= 0:
            return
        with self.canvas.before:
            if self.intro:
                Color(0.02, 0.03, 0.06, 0.86)
                Rectangle(pos=(x0, y0), size=(w, h))
                return
            # joystick
            cx, cy = self._joy_centro()
            Color(1, 1, 1, 0.16)
            Ellipse(pos=(cx - self.joy_r, cy - self.joy_r), size=(2 * self.joy_r, 2 * self.joy_r))
            kx, ky = self.joy_knob if self.joy_knob else (cx, cy)
            kr = self.joy_r * 0.42
            Color(1, 1, 1, 0.42 if self.joy_knob else 0.25)
            Ellipse(pos=(kx - kr, ky - kr), size=(2 * kr, 2 * kr))
            # botoes
            for b in self.botoes.values():
                r, g, bl = b.cor
                a = 0.85 if b.pressionado else 0.38
                Color(r, g, bl, a)
                Ellipse(pos=(b.cx - b.r, b.cy - b.r), size=(2 * b.r, 2 * b.r))
                # contorno leve
                Color(1, 1, 1, 0.20)
                Ellipse(pos=(b.cx - b.r - dp(2), b.cy - b.r - dp(2)),
                        size=(2 * b.r + dp(4), 2 * b.r + dp(4)))
            # barra de energia (voo)
            bw, bh = dp(160), dp(10)
            bx, by = x0 + dp(14), y0 + h - dp(84)
            Color(0, 0, 0, 0.45)
            Rectangle(pos=(bx, by), size=(bw, bh))
            Color(0.30, 0.90, 1.0, 0.9)
            Rectangle(pos=(bx, by), size=(bw * self.energia, bh))
            # avisos: fundo leve atras do texto
            if self.avisos:
                Color(0, 0, 0, 0.35)
                aw = self.lbl_avisos.width
                Rectangle(pos=(self.lbl_avisos.x, self.lbl_avisos.top - dp(72)),
                          size=(aw, dp(72)))
