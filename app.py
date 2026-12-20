"""App do MCLOVIN: monta o mundo 3D e a HUD e roda o laco do jogo a cada quadro.

Erros de um quadro sao gravados em mclovin_erros.log e aparecem como aviso; se repetirem
muitas vezes seguidas, o jogo para e mostra o erro na tela (em vez de fechar sozinho).
"""
import os
import time
import traceback
from kivy.app import App
from kivy.clock import Clock
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget
import jogo as J
import fisica as F
import controles as C

SPAWN = (-12.0, 14.0)          # perto do farol, Ilha do Farol
LOG_NOME = "mclovin_erros.log"
ERROS_PARA_PARAR = 30


def caminho_log():
    try:
        pasta = App.get_running_app().user_data_dir
    except Exception:
        pasta = None
    if not pasta:
        pasta = os.path.dirname(os.path.abspath(__file__))
    try:
        os.makedirs(pasta, exist_ok=True)
    except Exception:
        pass
    return os.path.join(pasta, LOG_NOME)


def registra_erro(texto):
    try:
        with open(caminho_log(), "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S") + "\n" + texto + "\n\n")
    except Exception:
        pass


class MclovinApp(App):
    title = "MCLOVIN"

    def build(self):
        self.jogo = None
        self._erros = 0
        self.raiz = FloatLayout()
        self.cena = Widget(size_hint=(1, 1))          # o 3D desenha aqui
        self.controles = C.Controles(size_hint=(1, 1))  # HUD por cima
        self.raiz.add_widget(self.cena)
        self.raiz.add_widget(self.controles)
        Clock.schedule_once(self._inicia, 0.1)
        Clock.schedule_interval(self._quadro, 1.0 / 30.0)
        return self.raiz

    def on_pause(self):
        # Android: continuar 'vivo' ao sair do app (o jogo fica parado porque o quadro pausa)
        return True

    def _inicia(self, dt):
        try:
            self.jogo = J.Jogo(self.cena.canvas, spawn=SPAWN)
            self.controles.mostrar_aviso("Bem-vindo, McLovin! Toque na tela para começar.", 6.0)
        except Exception:
            texto = traceback.format_exc()
            registra_erro(texto)
            self.controles.mostrar_erro("ERRO AO MONTAR O MUNDO:\n\n" + texto)

    def _avisa(self, texto, tempo=3.2):
        self.controles.mostrar_aviso(texto, tempo)

    def _quadro(self, dt):
        if self.jogo is None:
            return True
        try:
            e = self.controles.ler()
            jogo = self.jogo
            if e["voar"]:
                jogo.alternar_voo()
            if e["gravidade"]:
                msg = jogo.acao_gravidade()
                if msg.startswith("pegou "):
                    nome = F.NOMES.get(msg[len("pegou "):], "objeto")
                    self._avisa("Pegou: %s. Toque de novo para arremessar." % nome.lower())
                elif msg == "arremessou":
                    self._avisa("Arremessado!")
                else:
                    self._avisa("Nada na mira.", 1.8)
            if e["pulso"]:
                jogo.acao_pulso()
                self._avisa("Pulso de gravidade!", 2.0)
            if e["olhar"][0] or e["olhar"][1]:
                dx, dy = e["olhar"]
                jogo.girar(-dx * 0.008)           # arrastar para a direita = olhar para a direita
                jogo.olhar(-dy * 0.006)           # arrastar para cima = olhar para cima
            w, h = max(1.0, self.cena.width), max(1.0, self.cena.height)
            jogo.update(dt, aspect=w / h, jx=e["jx"], jy=e["jy"],
                        pular=e["pular"], descer=e["descer"])
            for texto in jogo.drenar_eventos():
                self._avisa(texto, 3.5)
            a, t = jogo.objetivo()
            if t == 0 and a == 0:
                self.controles.definir_objetivo("OBJETIVO: nenhum cristal restante")
            else:
                self.controles.definir_objetivo(
                    "OBJETIVO: ative os cristais de gravidade (%d/%d)" % (a, t))
            self.controles.definir_energia(jogo.jog.energia / J.ENERGIA_MAX)
            self.controles.atualizar(dt)
            self._erros = 0
            return True
        except Exception:
            self._erros += 1
            texto = traceback.format_exc()
            registra_erro(texto)
            if self._erros == 1:
                self._avisa("Erro registrado em %s" % LOG_NOME, 4.0)
            if self._erros >= ERROS_PARA_PARAR:
                self.controles.mostrar_erro("O JOGO PAROU POR ERRO REPETIDO:\n\n" + texto)
                return False
            return True
