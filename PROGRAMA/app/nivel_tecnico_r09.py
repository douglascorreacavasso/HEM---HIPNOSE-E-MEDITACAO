"""Verificação técnica: medições digitais com entrada sintética, sem voz real ou conteúdo."""
import math
import re
import numpy as np
from . import estudio_audio as E
from .audio_freq import para_wav_bytes

PERFIS=("constante","transiente","alternado")
ARMAS=(-2.,0.,.8,2.)
O="simulacao_propria"
def rmsdb(x):
    return float(20*np.log10(np.sqrt(np.mean(np.asarray(x,dtype=float)**2))+1e-12))
def confere(x,alvo):
    y=np.asarray(x,dtype=np.float32)
    if y.ndim!=2 or y.shape[1]!=2 or not 4410<=len(y)<=44100 or not np.isfinite(y).all() or np.abs(y).max()>1:
        raise ValueError("Quadro sintético estéreo em [-1,1] exigido")
    if isinstance(alvo,bool) or not isinstance(alvo,(int,float)) or not math.isfinite(alvo) or not -28<=alvo<=-12:
        raise ValueError("Alvo RMS digital explícito e limitado exigido")
    return y

def medir(x,alvo,delta=0.):
    y=confere(x,alvo)
    if delta not in ARMAS:raise ValueError("Ajuste fora das opções técnicas")
    out=E.nivel_e_limite(y.copy(),alvo_db=alvo+delta)
    db=rmsdb(out)
    return {"delta":delta,"nivel_dbfs":db,"pico":float(np.abs(out).max()),"erro":abs(db-alvo)}

class ReplayNivel:
    def __init__(self,g,opt_in=False):
        self.g=g
        self.opt_in=opt_in is True
        self.ids=set()
    def observar(self,id_sintetico,perfil,x,alvo):
        if not self.opt_in:return False
        if perfil not in PERFIS or not re.fullmatch(r"sint-[0-9-]{2,20}",id_sintetico):raise ValueError("Perfil sintético exigido")
        if id_sintetico in self.ids or len(self.ids)>=120:return False
        rows=[medir(x,alvo,d) for d in ARMAS]; minimo=min(v["erro"] for v in rows)
        for i,r in enumerate(rows):
            n=self.g.no("nivel_r09_"+perfil,"perfil do sinal de teste: "+perfil,camada="audio_tecnico_r09",origem=O)
            d=self.g.no("nivel_r09_delta"+str(i),"opção de ajuste digital",camada="audio_tecnico_r09",origem=O)
            self.g.aresta(n,d,"coativacao",.5,origem=O)
            ep=self.g.episodio(entrada="nivel-r09 "+id_sintetico+" "+perfil+" "+str(i),nos=[n,d],origem=O)
            self.g.feedback(ep,float(r["erro"]<=minimo+.02 and r["pico"]<1),origem=O)
        self.ids.add(id_sintetico)
        return True
    def sugerir(self,perfil,x,alvo):
        base=medir(x,alvo)
        fail=lambda motivo:{**base,"absteve":True,"motivo":motivo,"passes":1}
        if not self.opt_in or perfil not in PERFIS:return fail("opt-in ou perfil desconhecido")
        scores=[]
        for i,d in enumerate(ARMAS):
            row=self.g.con.execute("SELECT sucessos,falhas FROM gep_arestas WHERE de=? AND para=?",("hem:nivel_r09_"+perfil,"hem:nivel_r09_delta"+str(i))).fetchone()
            if not row or sum(row)<4:return fail("pouca evidência")
            scores.append(((row[0]+1)/(sum(row)+2),d))
        scores.sort(key=lambda a:-a[0]);delta=scores[0][1]
        if not delta or scores[0][0]-scores[1][0]<.2:return fail("sem vantagem estável")
        prop=medir(x,alvo,delta)
        return {**prop,"absteve":False,"passes":2} if prop["pico"]<1 and prop["erro"]+.05<base["erro"] else {**fail("validação objetiva não comprovou melhora"),"passes":2}
