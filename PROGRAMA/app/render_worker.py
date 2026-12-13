# -*- coding: utf-8 -*-
"""render_worker.py - processo auxiliar que desenha quadros de video em paralelo
(cada nucleo da CPU monta quadros inteiros; o processo principal so junta)."""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

_comp = None
_fps = 30


def iniciar(sessao, w, h, segs, fps, dur_total=None):
    global _comp, _fps
    import telas_transe as TT
    _comp = TT.Compositor(sessao, w, h, segs, dur_total)
    _fps = fps


def quadro(f):
    return _comp.quadro(f / float(_fps)).tobytes()
