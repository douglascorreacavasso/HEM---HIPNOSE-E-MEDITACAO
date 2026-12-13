# -*- coding: utf-8 -*-
"""
player_audio.py - Toca um WAV em segundo plano, sem travar a interface.

Ordem de preferencia (tudo offline):
  1) simpleaudio  (multiplataforma, pip install simpleaudio)
  2) winsound     (Windows nativo, ZERO dependencia)
  3) sem audio    (o visual continua funcionando)
"""
import os, threading

_BACKEND = None
try:
    import simpleaudio as _sa
    _BACKEND = "simpleaudio"
except Exception:
    try:
        import winsound as _ws
        _BACKEND = "winsound"
    except Exception:
        _BACKEND = None


class TocadorWav:
    def __init__(self):
        self._play_obj = None
        self._caminho = None

    @property
    def backend(self):
        return _BACKEND

    def tocar(self, caminho_wav, loop=False):
        self.parar()
        self._caminho = caminho_wav
        if _BACKEND == "simpleaudio":
            try:
                wave_obj = _sa.WaveObject.from_wave_file(caminho_wav)
                self._play_obj = wave_obj.play()
                if loop:
                    self._loop_thread(wave_obj)
                return True
            except Exception as e:
                print("[audio] simpleaudio falhou:", e)
        if _BACKEND == "winsound":
            try:
                flags = _ws.SND_FILENAME | _ws.SND_ASYNC
                if loop:
                    flags |= _ws.SND_LOOP
                _ws.PlaySound(caminho_wav, flags)
                self._play_obj = "winsound"
                return True
            except Exception as e:
                print("[audio] winsound falhou:", e)
        return False

    def _loop_thread(self, wave_obj):
        def run():
            while self._caminho is not None:
                if self._play_obj and not self._play_obj.is_playing():
                    self._play_obj = wave_obj.play()
                threading.Event().wait(0.2)
        threading.Thread(target=run, daemon=True).start()

    def parar(self):
        cam = self._caminho
        self._caminho = None
        try:
            if _BACKEND == "simpleaudio" and self._play_obj not in (None, "winsound"):
                self._play_obj.stop()
            elif _BACKEND == "winsound":
                _ws.PlaySound(None, _ws.SND_PURGE)
        except Exception:
            pass
        self._play_obj = None
