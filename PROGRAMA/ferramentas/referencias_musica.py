# -*- coding: utf-8 -*-
"""
referencias_musica.py - aprende com as MUSICAS DE MEDITACAO que o doug escuta (17/11).
Lista: E:\\ORFEU_TRABALHO\\musicas_meditacao_para_HIPNOLAB.txt (achada pelo Orfeu). Nada e copiado:
le 3 janelas de 45 s de cada arquivo (inicio, meio, fim; leitura paginada) e guarda so as MEDIDAS:
volume, faixa dinamica, brilho (centroide), graves x agudos, tons que mais aparecem, batida binaural
(pico esquerdo x direito), largura do estereo, pulso (batidas por minuto) e se ha voz falando.
Cada musica vira um no 'referencia_musica.*' no grafo, ligado ao tipo de paisagem ('exemplo_de').
Saida: E:\\HIPNOLAB_PESQUISA\\referencias_musica.json
"""
import os, sys, re, json, subprocess
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "app"))
import numpy as np                 # noqa: E402

SR = 16000
LISTA = r"E:\ORFEU_TRABALHO\musicas_meditacao_para_HIPNOLAB.txt"
SAIDA = r"E:\HIPNOLAB_PESQUISA\referencias_musica.json"
TIPOS = [("chuva", ("chuva", "rain", "trovo", "thunder")), ("mar", ("mar", "ondas", "praia", "sea")),
         ("floresta", ("floresta", "forest", "natureza")), ("tacas", ("tibet", "cuencos", "bowl", "sino", "taças", "tacas")),
         ("binaural", ("binaural", "hz", "alpha")), ("voz_hipnose", ("hipnose",)), ("musica", ("stay the course",))]


def _ff():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def duracao(c):
    r = subprocess.run([_ff(), "-hide_banner", "-i", c], capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0)
    m = re.search(rb"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0


def janela(c, ini, dur=45):
    raw = subprocess.run([_ff(), "-v", "error", "-ss", str(ini), "-i", c, "-t", str(dur), "-ac", "2", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32).reshape(-1, 2) / 32768.0


def medir(x):
    m = x.mean(1)
    jan = int(0.05 * SR); k = m.size // jan
    rms = np.sqrt(np.mean(m[:k * jan].reshape(k, jan) ** 2, 1) + 1e-12); db = 20 * np.log10(rms)
    n = 1 << 14
    blocos = [x[i:i + n] for i in range(0, x.shape[0] - n, n)]
    fr = np.fft.rfftfreq(n, 1 / SR)
    L = np.mean([np.abs(np.fft.rfft(b[:, 0] * np.hanning(n))) for b in blocos], 0)
    R = np.mean([np.abs(np.fft.rfft(b[:, 1] * np.hanning(n))) for b in blocos], 0)
    P = ((L + R) / 2) ** 2
    cent = float((P * fr).sum() / P.sum())
    gr = P[(fr >= 40) & (fr < 500)].sum(); ag = P[(fr >= 2000) & (fr < 7000)].sum()
    idx = np.where((fr >= 40) & (fr <= 1500))[0]
    picos = []
    for i in idx[np.argsort(P[idx])[::-1]]:
        if all(abs(fr[i] - p) > 8 for p in picos):
            picos.append(float(fr[i]))
        if len(picos) == 5:
            break
    g = np.where((fr >= 40) & (fr <= 700))[0]
    pl, pr = float(fr[g[np.argmax(L[g])]]), float(fr[g[np.argmax(R[g])]])
    corr = float(np.corrcoef(x[:SR * 10, 0], x[:SR * 10, 1])[0, 1]) if x.shape[0] > SR * 10 else 1.0
    env = rms - rms.mean()
    ac = np.correlate(env, env, "full")[env.size - 1:]
    lo, hi = int(0.3 / 0.05), int(3.0 / 0.05)
    pulso = None
    if ac[0] > 0 and hi < ac.size:
        j = lo + int(np.argmax(ac[lo:hi]))
        # so conta como pulso um pico de verdade (nao a borda da faixa, que e so o som que decai devagar)
        if lo + 1 < j < hi - 1 and ac[j] > ac[j - 1] and ac[j] > ac[j + 1] and ac[j] / ac[0] > 0.3:
            pulso = round(60 / (j * 0.05), 1)
    # voz falando: energia na faixa da fala que sobe e desce (modulacao de 3-6 Hz, silabas)
    fb = np.abs(np.fft.rfft(env * np.hanning(env.size)))
    ff = np.fft.rfftfreq(env.size, 0.05)
    mod = float(fb[(ff >= 3) & (ff <= 6)].sum() / max(fb[(ff > 0.2) & (ff <= 10)].sum(), 1e-9))
    return dict(volume_db=round(float(np.percentile(db, 50)), 1), faixa_dinamica_db=round(float(np.percentile(db, 95) - np.percentile(db, 10)), 1),
                brilho_hz=round(cent), graves_sobre_agudos_db=round(float(10 * np.log10(gr / max(ag, 1e-12))), 1),
                tons_hz=[round(p, 1) for p in picos], pico_esq_hz=round(pl, 1), pico_dir_hz=round(pr, 1),
                binaural_hz=round(abs(pl - pr), 1) if 0.5 <= abs(pl - pr) <= 40 and corr < 0.98 else 0.0,
                estereo_correlacao=round(corr, 3), pulso_bpm=pulso, modulacao_fala=round(mod, 3))


def _sha(c):
    import hashlib
    h = hashlib.sha256()
    with open(c, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def tipo(nome):
    n = nome.lower()
    return [t for t, ch in TIPOS if any(c in n for c in ch)] or ["outro"]


def main():
    arqs = []
    for ln in open(LISTA, encoding="utf-8"):
        if ln.startswith("#") or not ln.strip():
            continue
        c = ln.split("`t")[0].strip()
        if os.path.exists(c) and os.path.basename(c) not in [os.path.basename(a) for a in arqs]:
            arqs.append(c)
    res = []
    for c in arqs:
        d = duracao(c)
        jans = [medir(janela(c, max(0, d * f))) for f in (0.1, 0.5, 0.85)] if d > 60 else [medir(janela(c, 0, min(45, d)))]
        jans = [j for j in jans if j]
        def _med(k):
            v = [j[k] for j in jans if j[k] is not None]
            if not v:
                return None
            return v[len(v) // 2] if isinstance(v[0], list) else round(float(np.median(v)), 2)
        med = {k: _med(k) for k in jans[0]}
        r = dict(arquivo=c, nome=os.path.splitext(os.path.basename(c))[0], minutos=round(d / 60, 1), tipos=tipo(os.path.basename(c)),
                 medidas=med, janelas=jans)
        res.append(r)
        print(f"{r['minutos']:>6} min  {','.join(r['tipos']):<18} vol {med['volume_db']:>6} dB  brilho {med['brilho_hz']:>5} Hz  "
              f"binaural {med['binaural_hz']} Hz  pulso {med['pulso_bpm']}  fala {med['modulacao_fala']}  | {r['nome'][:55]}", flush=True)
    json.dump(dict(fonte=LISTA, obs="só medidas; nenhum arquivo copiado", musicas=res), open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    import grafo_aprendizado as GA
    g = GA._g()
    try:
        for r in res:
            nid = g.no("referencia_musica." + r["nome"][:60], "música de referência: " + r["nome"][:120], tipo="arquivo", camada="referencia_musica",
                       origem="modelo_externo_alvo")
            # contrato GEP: gravacao de fora so entra como ARQUIVO-alvo (caminho + sha256), com as medidas junto
            g.con.execute("UPDATE gep_nos SET fatos=? WHERE id=?", (json.dumps(dict(caminho=r["arquivo"], sha256=_sha(r["arquivo"]), minutos=r["minutos"], **r["medidas"]),
                                                                              ensure_ascii=False), nid))
            for t in r["tipos"]:
                pid = g.no("paisagem_ref." + t, "paisagem de referência: " + t, tipo="conceito", camada="paisagem", origem="uso_programa")
                g.aresta(nid, pid, "exemplo_de", 1.0, origem="modelo_externo_alvo")
        g.con.commit()
        g.episodio(entrada=f"referências de música de meditação: {len(res)} arquivos medidos (sem copiar)",
                   nos=[g._id("paisagem_ref." + t) for t in sorted({t for r in res for t in r["tipos"]})], origem="modelo_externo_alvo")
    finally:
        g.fechar()


if __name__ == "__main__":
    main()
