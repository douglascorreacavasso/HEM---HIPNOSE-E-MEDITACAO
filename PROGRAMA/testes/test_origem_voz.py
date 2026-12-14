"""Proveniência do motor: trabalhadores simulados, PCM real."""
import os
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
import tts_voz as T
import exportar_video as E


class OrigemVoz(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.root = Path(pasta.name)
        env = patch.dict(os.environ, AUTOHIPNOSE_RAIZ=str(self.root), AUTOHIPNOSE_CACHE=str(self.root/'cache'))
        env.start(); self.addCleanup(env.stop)
        perfil = patch.dict(T.PERFIS, xtts_ana={'motor':'xtts','genero':'female'})
        perfil.start(); self.addCleanup(perfil.stop)
        self.sessao = {'voz':{'ativa':True,'modelo':'xtts_ana','eco':0},'frases':[{'texto':'Olá'}]}

    def test_lote_misto(self):
        with patch.object(T,'_lote_xtts',return_value=['neural.wav',None,None,None]), \
             patch.object(T,'TEM_ONECORE',True), \
             patch.object(T,'_lote_onecore',return_value=['reserva.wav',None,None]) as one, \
             patch.object(T,'_sapi5_para_wav',side_effect=['sapi.wav',None]):
            motores=['antigo']
            res=T.sintetizar_lote(['a','b','c','d'],'xtts_ana',pasta=str(self.root),motores=motores)
            self.assertEqual(res,['neural.wav','reserva.wav','sapi.wav',None])
            self.assertEqual(motores,['xtts','onecore','sapi5',None])
            self.assertEqual(one.call_args.args[1],'feminina')

    def test_motor_ausente_e_legado(self):
        with patch.dict(T.PERFIS,clear=True), patch.object(T,'TEM_ONECORE',False), \
             patch.object(T,'_sapi5_para_wav',return_value='reserva.wav'):
            self.assertEqual(T.motor_preferido('xtts_ana'),'xtts')
            self.assertEqual(T.motor_preferido('neural_faber'),'piper')
            self.assertIsNone(T.motor_preferido('desconhecido'))
            self.assertEqual(T.sintetizar_lote(['a'],'xtts_ana',pasta=str(self.root)),['reserva.wav'])

    def test_lote_parcial(self):
        with patch.object(T,'_lote_xtts',return_value=['a.wav']), \
             patch.object(T,'TEM_ONECORE',False), patch.object(T,'_sapi5_para_wav',return_value=None):
            motores=[]
            self.assertEqual(T.sintetizar_lote(['a','b'],'xtts_ana',pasta=str(self.root),motores=motores),['a.wav',None])
            self.assertEqual(motores,['xtts',None])

    def pcm(self, itens, modelo, velocidade):
        res=[]
        for _, nome in itens:
            with wave.open(nome,'wb') as w:
                w.setparams((1,2,E.SR,0,'NONE','not compressed'))
                w.writeframes(np.full(128,1200,dtype='<i2').tobytes())
            res.append(nome)
        return res

    def render(self):
        return E._sintetizar_frases(self.sessao,lambda *a:None)

    def test_reserva_nao_contamina_cache(self):
        with patch.object(T,'TEM_TTS',True), patch.object(T,'TEM_ONECORE',True), \
             patch.object(T,'_lote_xtts',return_value=[None]) as neural, \
             patch.object(T,'_lote_onecore',side_effect=lambda itens,m,v,vol,tom:self.pcm(itens,m,v)) as reserva:
            self.assertIn(0,self.render())
            self.assertEqual(list((self.root/'cache').rglob('*.wav')),[])
            neural.side_effect=self.pcm
            self.assertIn(0,self.render())
            self.assertEqual(len(list((self.root/'cache'/'voz_v2'/'xtts').glob('*.wav'))),1)
            self.assertIn(0,self.render())
            self.assertEqual(neural.call_count,2)
            self.assertEqual(reserva.call_count,1)

    def test_falha_cache_preserva_audio(self):
        with patch.object(T,'TEM_TTS',True), patch.object(T,'_lote_xtts',side_effect=self.pcm), \
             patch.object(E,'_publicar_cache',side_effect=OSError('simulada')):
            self.assertIn(0,self.render())

    def test_cache_legado_ignorado(self):
        from estudio_voz import params_da_frase, chave_fala
        v,t,vol=params_da_frase(self.sessao['voz'],0,1)
        p=self.root/'cache'/'voz'/(chave_fala('Olá','xtts_ana',v,vol,t)+'.wav')
        p.parent.mkdir(parents=True)
        self.pcm([('Olá',str(p))],'xtts_ana',v)
        original=p.read_bytes()
        with patch.object(T,'TEM_TTS',True), patch.object(T,'_lote_xtts',side_effect=self.pcm) as neural:
            self.assertIn(0,self.render())
            self.assertEqual(neural.call_count,1)
            self.assertEqual(p.read_bytes(),original)


if __name__=='__main__':
    unittest.main(verbosity=2)
