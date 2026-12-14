"""Cache PCM real; síntese de voz simulada, sem modelos ou dispositivos."""
import os
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
import exportar_video as E
import estudio_voz as V
import estudio_audio as EA


def wav(p, nch=1, sw=2, n=128, valor=1200):
    p.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p), 'wb') as w:
        w.setparams((nch, sw, E.SR, 0, 'NONE', 'not compressed'))
        w.writeframes(np.full((n, nch), valor, dtype='<i2').tobytes() if sw == 2 else bytes(n*nch*sw))


class CacheVoz(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = patch.dict(os.environ, AUTOHIPNOSE_RAIZ=str(self.root), AUTOHIPNOSE_CACHE=str(self.root/'cache'))
        self.env.start(); self.addCleanup(self.env.stop)
        self.s = {'voz': {'ativa': True, 'modelo':'teste', 'eco':0}, 'frases':[{'texto':'Olá'}]}
        vel, tom, vol = V.params_da_frase(self.s['voz'], 0, 1)
        key = V.chave_fala('Olá', 'teste', vel, vol, tom)
        self.c = self.root/'cache'/'voz_v2'/'piper'/(key+'.wav')
        self.b = self.root/'dados'/'falas_verificadas'/'teste'/(key+'.wav')
        self.calls = []
        self.pastas = []
        def synth(textos, modelo, vel, vol, pasta, tom_extra=0, motores=None):
            self.calls.append(textos); self.pastas.append(Path(pasta).parent)
            p = Path(pasta)/'out.wav'; wav(p)
            if motores is not None: motores.append('piper')
            return [str(p)]
        self.tts = SimpleNamespace(TEM_TTS=True, PERFIS={}, texto_limpo=lambda x:x, sintetizar_lote=synth, motor_preferido=lambda _: 'piper')
        p = patch.object(E, 'TTS', self.tts); p.start(); self.addCleanup(p.stop)

    def render(self):
        return E._sintetizar_frases(self.s, lambda *a:None)

    def test_pcm_e_truncamento(self):
        p=self.root/'a.wav'
        for nch,sw,n,ok in [(1,2,128,True),(2,2,128,True),(3,2,128,False),(1,1,128,False),(1,2,0,False)]:
            wav(p,nch,sw,n)
            self.assertEqual(E._wav_cache_valido(str(p)),ok)
            self.assertEqual(E._wav_para_stereo(str(p)) is not None,ok)
        wav(p); p.write_bytes(p.read_bytes()[:-2])
        self.assertFalse(E._wav_cache_valido(str(p)))
        self.assertIsNone(E._wav_para_stereo(str(p)))

    def test_cache_corrompido_regenerado(self):
        wav(self.c); self.c.write_bytes(self.c.read_bytes()[:-2])
        self.assertIn(0,self.render()); self.assertEqual(len(self.calls),1)
        self.assertTrue(E._wav_cache_valido(str(self.c)))
        self.assertFalse(self.pastas[0].exists())
        self.assertIn(0,self.render()); self.assertEqual(len(self.calls),1)

    def test_banco_invalido_cache_valido(self):
        wav(self.b,nch=3); original=self.b.read_bytes(); wav(self.c)
        self.assertIn(0,self.render()); self.assertEqual(self.calls,[])
        self.assertEqual(self.b.read_bytes(),original)

    def test_banco_valido_prioritario(self):
        wav(self.b); self.assertIn(0,self.render()); self.assertEqual(self.calls,[])
        self.assertFalse(self.c.exists())

    def test_publicacao_falha_preserva(self):
        wav(self.c); original=self.c.read_bytes(); p=self.root/'orig.wav'; wav(p,valor=500)
        with patch.object(E.os,'replace',side_effect=OSError('simulado')):
            with self.assertRaises(OSError): E._publicar_cache(str(p),str(self.c))
        self.assertEqual(self.c.read_bytes(),original)
        self.assertEqual(list(self.c.parent.glob('.hem-cache-*')),[])
        p.write_bytes(b'invalido')
        self.assertIsNone(E._publicar_cache(str(p),str(self.c)))
        self.assertEqual(self.c.read_bytes(),original)

    def test_sintese_falha_limpa_temporarios(self):
        def falhar(textos,modelo,vel,vol,pasta,tom_extra=0,motores=None):
            self.pastas.append(Path(pasta).parent)
            raise RuntimeError('simulado')
        self.tts.sintetizar_lote=falhar
        with self.assertRaises(RuntimeError): self.render()
        self.assertFalse(self.pastas[0].exists())

    def test_resultado_invalido_nao_publicado(self):
        def falhar(textos,modelo,vel,vol,pasta,tom_extra=0,motores=None):
            p=Path(pasta)/'out.wav'; p.write_bytes(b'invalido'); return [str(p)]
        self.tts.sintetizar_lote=falhar
        self.assertEqual(self.render(),{})
        self.assertFalse(self.c.exists())


if __name__=='__main__':
    unittest.main(verbosity=2)
