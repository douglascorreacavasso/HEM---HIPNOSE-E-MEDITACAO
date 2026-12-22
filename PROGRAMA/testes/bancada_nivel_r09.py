"""Sem reprodução: sinais sintéticos, WAV em memória e GEP local descartável."""
import io,json,wave
from statistics import mean
import numpy as np
from app._gep_contrato.gep import GEP
from app import estudio_audio as E
from app.nivel_tecnico_r09 import ReplayNivel,medir,PERFIS,ARMAS,para_wav_bytes

def sinal(perfil,seed,reserva):
    d=.38+(seed%6)*.018 if reserva else .29+(seed%6)*.019
    t=np.arange(int(d*44100),dtype=float)/44100
    rng=np.random.default_rng(seed)
    y=(.11+seed%3*.018)*np.sin(2*np.pi*(617+seed*3)*t)
    if reserva:y+=.018*rng.normal(size=len(t))
    if perfil=="transiente":y[::2201]=.78
    if perfil=="alternado":y*=.5+.48*np.sin(2*np.pi*12*t)
    return np.column_stack([y,np.roll(y,1)]).astype(np.float32)

def roda():
    g=GEP("hem",":memory:",versao_programa="R09 laboratório")
    try:
        m=ReplayNivel(g,opt_in=True)
        for i,perfil in enumerate(PERFIS):
            for seed in range(11,19):
                assert m.observar(f"sint-{i}-{seed}",perfil,sinal(perfil,seed,False),-16)
        count=g.con.execute("SELECT COUNT(*) FROM gep_episodios").fetchone()[0]
        assert not m.observar("sint-0-11","constante",sinal("constante",11,False),-16)
        assert ReplayNivel(g).sugerir("constante",sinal("constante",97,True),-16)["absteve"]
        assert m.sugerir("desconhecido",sinal("constante",99,True),-16)["absteve"]
        rows=[]
        for perfil in PERFIS:
            for seed in range(110,116):
                a=sinal(perfil,seed,True);snap=a.copy();alvo=-17 if seed%2 else -15
                base=medir(a,alvo);b=m.sugerir(perfil,a,alvo)
                comparados=[medir(a,alvo,d) for d in ARMAS]
                ref=min(comparados,key=lambda v:v["erro"])
                y=E.nivel_e_limite(a.copy(),alvo_db=alvo+b["delta"])
                blob=para_wav_bytes(y)
                with wave.open(io.BytesIO(blob),"rb") as w:
                    assert (w.getsampwidth(),w.getframerate(),w.getnchannels(),w.getnframes())==(2,44100,2,len(a))
                assert np.array_equal(a,snap) and b["pico"]<1 and b["erro"]<=base["erro"]+1e-8
                rows.append({"perfil":perfil,"seed":seed,"baseline":base["erro"],"candidato":b["erro"],"oracle":ref["erro"],"passes":b["passes"],"absteve":b["absteve"],"quadrosWav":len(a)})
        assert g.con.execute("SELECT COUNT(*) FROM gep_episodios").fetchone()[0]==count==96
        print(json.dumps({"treino":24,"reserva":18,"episodios":count,"arestas":g.con.execute("SELECT COUNT(*) FROM gep_arestas").fetchone()[0],
            "abstencoes":sum(x["absteve"] for x in rows),"mae":{k:mean(x[k] for x in rows) for k in ("baseline","candidato","oracle")},
            "passesCandidato":sum(x["passes"] for x in rows),"passesGrid":len(ARMAS)*len(rows),"rows":rows},indent=2,ensure_ascii=False))
    finally:g.fechar()
if __name__=="__main__":roda()
