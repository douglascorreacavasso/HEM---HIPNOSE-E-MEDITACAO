# -*- coding: utf-8 -*-
"""
feedback_vozes100.py - FEEDBACK DO DOUG nos 100 audios (E:/HIPNOLAB_PESQUISA/vozes_100), 15/11 20:30.

Transforma as escolhas (melhor / boa / ruim) e os comentarios em DADOS:
  - cada audio: nota (melhor 1,0 - boa 0,75 - ruim 0,0), marcas padronizadas tiradas do
    comentario (robotica, erra_ponto, zumbido, natural, calma...) e o texto original dele;
  - medidas do audio (tom, variacao, brilho, graves/agudos, silencio, duracao);
  - ranking por voz e por ajuste (velocidade x temperatura).
Grava no GRAFO GEP V1 do HIPNO-LAB (E:/NERAEL_GEP/hipnolab.gep.sqlite): um episodio por
audio com o feedback do douglas, o audio como no 'arquivo' de origem 'modelo_externo_alvo'
(alvo de imitacao, nunca conhecimento), nos de voz, ajuste, variaveis e marcas, e o no de
CORRECAO do "ponto" (o XTTS le o ponto final da frase em voz alta).
Saida legivel por outros programas (Orfeu): vozes_100/FEEDBACK_DOUG_15NOV.json
"""
import os, sys, json, re

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "app"))
sys.path.insert(0, AQUI)
PASTA = r"E:\HIPNOLAB_PESQUISA\vozes_100"

MELHOR = [5, 6, 12, 23, 28, 32, 36, 39, 40, 46, 52, 53, 54, 55, 61, 62, 76, 77, 79, 80, 82, 83, 91, 92, 96, 97, 98, 100]
BOAS = [1, 7, 11, 14, 16, 21, 24, 25, 27, 29, 31, 33, 35, 37, 38, 44, 50, 51, 56, 63, 64, 66, 67, 69, 72, 78, 81, 84, 86, 87]
RUINS = [42]

# comentarios do doug (texto original, 15/11 20:30) -> marcas padronizadas
COMENTARIOS = {
    6: ("é bem vocal, em alguns momentos meio brava ou afrontando", ["vocal", "brava"]),
    7: ("no início tem um leve zumbido que estraga a imersão", ["zumbido"]),
    11: ("muito mediana, ela se salva, mas é um pouco robótica", ["mediana", "pouco_robotica"]),
    12: ("acertou bastante na entonação das palavras", ["entonacao_boa"]),
    14: ("acertou muito, porém ficou um pouco robótica", ["acerta", "pouco_robotica"]),
    16: ("é bem encorpada", ["encorpada"]),
    21: ("dá ênfase de forma errada no \"ponto\"", ["erra_ponto", "enfase_errada"]),
    23: ("acerta muito e dá ênfase de forma certa, porém erra ao falar \"ponto\", ela diz \"ponto-i\"", ["acerta", "enfase_certa", "erra_ponto"]),
    25: ("tem uma entonação de uma pessoa bêbada", ["bebada"]),
    27: ("é boa, mas ela diz \"ponto-o\" e \"ponto-que pesa\"", ["erra_ponto"]),
    28: ("adiciona vogais e letras na palavra \"ponto\"", ["erra_ponto"]),
    31: ("é boa, mas ela fala \"ponto-o\" duas vezes", ["erra_ponto", "erra_ponto_2x"]),
    32: ("tem uma entonação boa, mas ela fala \"ponto-com\"", ["entonacao_boa", "erra_ponto"]),
    35: ("tem um chiado estranho no meio e \"ponto-com\"", ["chiado", "erra_ponto"]),
    36: ("soa como uma psicóloga", ["psicologa"]),
    38: ("não parece natural, tem um vocal estranho", ["nao_natural", "vocal_estranho"]),
    39: ("acerta quase tudo, é bem natural, mas não sabe falar \"ponto\"", ["acerta", "natural", "erra_ponto"]),
    40: ("parece uma pessoa super calma e relaxada", ["calma", "relaxada"]),
    44: ("é meio robótica", ["robotica"]),
    46: ("é uma das melhores vozes", ["das_melhores"]),
    50: ("fala \"ponto\" errado e é meio robótica", ["erra_ponto", "robotica"]),
    51: ("acerta em umas partes, porém fica meio robótica em outras", ["partes_roboticas"]),
    52: ("erra a palavra \"ponto\", mas é boa e no final da frase fica com cara de pergunta", ["erra_ponto", "fim_de_pergunta"]),
    53: ("erra a palavra \"ponto\", mas com boa entonação", ["erra_ponto", "entonacao_boa"]),
    54: ("no meio fica duplicada e meio robótica", ["duplicada", "robotica"]),
    55: ("erra a palavra \"ponto\", mas é uma das melhores vozes lentas", ["erra_ponto", "melhor_lenta"]),
    56: ("tem boa entonação, mas erra no \"ponto\"", ["entonacao_boa", "erra_ponto"]),
    61: ("uma das melhores", ["das_melhores"]),
    62: ("uma das melhores, mas esquece de falar \"ponto\"", ["das_melhores", "sem_ponto"]),
    63: ("quase é uma das melhores, mas é um pouco robótica", ["quase_melhor", "pouco_robotica"]),
    64: ("é muito boa, mas um pouco robótica", ["muito_boa", "pouco_robotica"]),
    66: ("erra \"ponto\" e é muito séria", ["erra_ponto", "seria"]),
    67: ("é boa, mas no meio tem um silêncio muito grande", ["silencio_grande"]),
    69: ("tem uma entonação interessante, mas erra \"ponto\"", ["entonacao_boa", "erra_ponto"]),
    72: ("tem uma entonação muito boa, mas erra no \"ponto\"", ["entonacao_boa", "erra_ponto"]),
    76: ("é uma das melhores vozes naturais", ["das_melhores", "natural"]),
    77: ("tem boa entonação, mas erra \"ponto\"", ["entonacao_boa", "erra_ponto"]),
    78: ("meio robótica e fala \"ponto\" de forma abrupta", ["robotica", "erra_ponto"]),
    79: ("uma das melhores vozes lentas, tem foco na respiração", ["melhor_lenta", "respiracao"]),
    80: ("uma das melhores vozes, mas tem um corte abrupto no meio", ["das_melhores", "corte_abrupto"]),
    81: ("é um pouco robótica, mas poderia ser uma das melhores", ["pouco_robotica", "quase_melhor"]),
    82: ("erra \"ponto\" duas vezes, mas tem a ênfase e a entonação bem diferentes das outras", ["erra_ponto", "erra_ponto_2x", "enfase_diferente"]),
    83: ("é uma das melhores, mas no meio parece sem ar", ["das_melhores", "sem_ar"]),
    84: ("é boa, porém muito robótica", ["muito_robotica"]),
    86: ("um pouco robótica", ["pouco_robotica"]),
    87: ("erra \"ponto\" duas vezes", ["erra_ponto", "erra_ponto_2x"]),
    91: ("erra \"ponto\" duas vezes, mas é uma voz firme", ["erra_ponto", "erra_ponto_2x", "firme"]),
    92: ("é boa, mas em algumas sílabas parece uma pessoa falando fanho", ["fanho"]),
    96: ("uma das melhores, parece uma pessoa felizinha", ["das_melhores", "alegre"]),
    97: ("uma das melhores, mas erra \"ponto\"; fala incisiva no início e termina com voz de preocupação", ["das_melhores", "erra_ponto", "preocupada_no_fim"]),
    98: ("uma das melhores e com ótima ênfase das palavras", ["das_melhores", "enfase_certa"]),
    100: ("fala \"ponto\" errado no final, mas é uma das vozes mais serenas e calmas", ["erra_ponto", "serena", "calma"]),
}
# o quanto cada marca puxa a nota (so para ordenar dentro da mesma categoria)
AJUSTE_MARCA = {"robotica": -0.12, "pouco_robotica": -0.06, "muito_robotica": -0.18, "partes_roboticas": -0.08, "zumbido": -0.12,
                "chiado": -0.1, "bebada": -0.15, "brava": -0.08, "nao_natural": -0.15, "vocal_estranho": -0.08, "duplicada": -0.12,
                "corte_abrupto": -0.08, "sem_ar": -0.06, "fanho": -0.06, "silencio_grande": -0.06, "seria": -0.04, "fim_de_pergunta": -0.03,
                "preocupada_no_fim": -0.03, "mediana": -0.05, "das_melhores": 0.08, "natural": 0.06, "calma": 0.05, "serena": 0.05,
                "relaxada": 0.05, "melhor_lenta": 0.06, "entonacao_boa": 0.04, "enfase_certa": 0.05, "acerta": 0.03, "muito_boa": 0.04,
                "quase_melhor": 0.02, "encorpada": 0.02, "firme": 0.02, "respiracao": 0.03, "alegre": 0.0, "psicologa": 0.02}
# "erra_ponto" NAO pesa na voz: o texto nao tem a palavra "ponto"; e o XTTS lendo o PONTO FINAL em voz alta
# (falha do jeito de gerar, que o HIPNO-LAB ja corrige tirando a pontuacao e cortando a fala em pedacos).


def main():
    import analise_vozes as A
    import grafo_aprendizado as GA
    itens = {it["n"]: it for it in json.load(open(os.path.join(PASTA, "xtts_itens.json"), encoding="utf-8"))}
    res = []
    for n, it in sorted(itens.items()):
        cat = "melhor" if n in MELHOR else "boa" if n in BOAS else "ruim" if n in RUINS else None
        com, marcas = COMENTARIOS.get(n, ("", []))
        nota = {"melhor": 1.0, "boa": 0.75, "ruim": 0.0}.get(cat)
        nota_aj = None if nota is None else round(max(0.0, min(1.0, nota + sum(AJUSTE_MARCA.get(m, 0) for m in marcas))), 3)
        wav = os.path.join(PASTA, it["arquivo"])
        med = A.analisar_audio(A.decodificar(wav)) if os.path.exists(wav) else {}
        res.append(dict(n=n, voz=it["voz"], ajuste=it["ajuste"], velocidade=it["velocidade"], temperatura=it["temperatura"],
                        arquivo=wav, categoria=cat, nota=nota, nota_ajustada=nota_aj, marcas=marcas, comentario_doug=com, medidas=med))
    # ranking por voz e por ajuste
    def media(grupo):
        out = {}
        for r in res:
            if r["nota_ajustada"] is None:
                continue
            out.setdefault(r[grupo], []).append(r["nota_ajustada"])
        tot = {}
        for r in res:
            tot.setdefault(r[grupo], 0)
            tot[r[grupo]] += 1
        return sorted([dict(nome=k, media=round(sum(v) / tot[k], 3), avaliados=len(v), de=tot[k]) for k, v in out.items()],
                      key=lambda x: -x["media"])
    por_voz, por_ajuste = media("voz"), media("ajuste")
    marcas_cont = {}
    for r in res:
        for m in r["marcas"]:
            marcas_cont[m] = marcas_cont.get(m, 0) + 1
    saida = dict(fonte="feedback do doug no site vozes_100 (15/11/2026 20:30)", frase=(
        "Feche os olhos devagar, e respire fundo. Sinta o seu corpo ficando leve, cada vez mais leve. "
        "Uma luz dourada desce sobre você, e tudo o que pesa vai embora. Você está seguro, aqui, agora."),
        escala="melhor 1,0 · boa 0,75 · ruim 0,0 · sem marca = não avaliado; nota_ajustada soma o efeito das marcas do comentário",
        achado_ponto=("O texto não tem a palavra 'ponto'. Em " + str(marcas_cont.get('erra_ponto', 0)) + " áudios o XTTS leu o PONTO FINAL das frases em voz alta "
                      "('ponto', 'ponto-i', 'ponto-com'). É o jeito de gerar, não a voz: o HIPNO·LAB já tira a pontuação final "
                      "e fala frase por frase (xtts_worker.py)."),
        marcas=dict(sorted(marcas_cont.items(), key=lambda kv: -kv[1])), por_voz=por_voz, por_ajuste=por_ajuste, itens=res,
        grafo=GA.ARQ)
    json.dump(saida, open(os.path.join(PASTA, "FEEDBACK_DOUG_15NOV.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # ---------------------------------------------------------------- grafo GEP
    g = GA._g()
    try:
        fb = "douglas_feedback"
        erro_ponto = g.no("erro.ponto_lido_em_voz_alta", "o XTTS lê o ponto final da frase em voz alta ('ponto', 'ponto-i', 'ponto-com')",
                          tipo="estado", camada="erro", fatos={"casos": marcas_cont.get("erra_ponto", 0)}, origem=fb)
        corr = g.no("regra.tirar_ponto_e_falar_por_frase", "tirar a pontuação final e gerar frase por frase (pausa entre elas) antes do XTTS",
                    tipo="regra", camada="correcao", fatos={"onde": "app/xtts_worker.py pedacos()"}, origem="claude_infraestrutura")
        g.aresta(corr, erro_ponto, "corrige", 1.0, origem=fb)
        for r in res:
            voz = g.no(GA._nome("voz_xtts", r["voz"]), "voz XTTS " + r["voz"], tipo="entidade", camada="voz",
                       fatos={"genero": "feminina"}, origem="uso_programa")
            aj = g.no(GA._nome("ajuste_voz", r["ajuste"]), f"ajuste {r['ajuste']} (velocidade {r['velocidade']}, temperatura {r['temperatura']})",
                      tipo="receita", camada="voz", fatos={"velocidade": r["velocidade"], "temperatura": r["temperatura"]}, origem="uso_programa")
            arq = g.no_arquivo(r["arquivo"], f"vozes_100 #{r['n']} {r['voz']} {r['ajuste']}", origem="modelo_externo_alvo")
            nos = [voz, aj]
            for m in r["marcas"]:
                mid = g.no(GA._nome("qualidade_voz", m), m.replace("_", " "), tipo="estado", camada="qualidade_voz", origem=fb)
                g.aresta(voz, mid, "causa", 0.1, origem=fb)
                nos.append(mid)
                if m.startswith("erra_ponto"):
                    g.aresta(arq, erro_ponto, "exemplo_de", 1.0, origem=fb)
            ep = g.episodio(entrada=f"vozes_100 #{r['n']}: {r['voz']} / {r['ajuste']}", saida_arquivo=r["arquivo"], nos=nos, origem=fb)
            if r["nota_ajustada"] is not None:
                g.feedback(ep, r["nota_ajustada"], (r["categoria"] + (": " + r["comentario_doug"] if r["comentario_doug"] else ""))[:600], origem=fb)
        for v in por_voz:
            g.variavel("media_doug_" + GA._nome(v["nome"]).replace(".", "_"), v["media"], minimo=0, maximo=1, unidade="nota",
                       de=g._id(GA._nome("voz_xtts", v["nome"])), origem=fb)
    finally:
        g.fechar()
    print("vozes (média):")
    for v in por_voz[:10]:
        print(f"  {v['nome']:<20} {v['media']:.3f}  ({v['avaliados']}/{v['de']} avaliados)")
    print("ajustes:", [(a["nome"], a["media"]) for a in por_ajuste])
    print("marcas:", list(saida["marcas"].items())[:12])


if __name__ == "__main__":
    main()
