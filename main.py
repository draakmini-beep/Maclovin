"""Entrada do MCLOVIN (o buildozer usa este arquivo). Se algo quebrar ao abrir,
o erro aparece na tela e tambem vai para mclovin_erros.log."""
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kivy.app import App
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.metrics import dp


def mostrar_erro(texto):
    class ErroApp(App):
        def build(self):
            sv = ScrollView()
            lb = Label(text=texto, size_hint_y=None, halign="left", valign="top",
                       font_size=dp(12))
            lb.bind(width=lambda w, s: setattr(w, "text_size", (s, None)))
            lb.bind(texture_size=lambda w, s: setattr(w, "height", s[1]))
            sv.add_widget(lb)
            return sv
    ErroApp().run()


try:
    from app import MclovinApp, registra_erro
    MclovinApp().run()
except Exception:
    _texto = traceback.format_exc()
    try:
        from app import registra_erro as _registra
        _registra(_texto)
    except Exception:
        pass
    mostrar_erro("ERRO AO ABRIR O MCLOVIN:\n\n" + _texto)
