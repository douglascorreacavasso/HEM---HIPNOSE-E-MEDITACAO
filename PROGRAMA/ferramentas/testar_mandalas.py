# -*- coding: utf-8 -*-
"""
testar_mandalas.py - validacao automatica do motor de mandalas (07/12/2026, Claude, pelo manual tecnico).

Uso:
  python ferramentas/testar_mandalas.py                 -> teste completo (1.380 combinacoes) + relatorio
  python ferramentas/testar_mandalas.py --ciclos 100000 -> teste de resistencia (geometria em tempos e sementes
                                                           sorteados); e pesado: rodar so pelo executor
Saida: ferramentas/saida_testes/teste_mandalas_<data>.json e .md
"""
import os, sys, json, math, time, random, colorsys, argparse

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "app"))
from PIL import Image, ImageDraw, ImageChops   # noqa: E402
import engine_mandala as E                       # noqa: E402
import mandala3d as M3                           # noqa: E402

SAIDA = os.path.join(AQUI, "saida_testes")


def ink_de(nome_est, nome_pal, tam=120, t=3.0):
    cfg = E.ESTILOS_MAP[nome_est]
    bgl, ink, g = E._desenha_conteudo(t, tam, tam, E.PALETAS[nome_pal], cfg, None)
    return ink


def mascara(im):
    return im.getchannel("A").point(lambda v: 255 if v > 40 else 0)


def dif_mascaras(a, b):
    d = ImageChops.difference(mascara(a), mascara(b))
    return sum(1 for v in d.getdata() if v) / (a.size[0] * a.size[1])


def matiz_fora(im, faixa=(32, 52), folga=6):
    """fracao dos pixels coloridos cujo matiz fica fora da faixa (manual 32: Dourado Real so ouro/bronze/creme)."""
    fora = tot = 0
    for r, g, b, a in im.getdata():
        if a < 60:
            continue
        h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        if s < 0.2 or l < 0.08 or l > 0.93:
            continue                                    # quase cinza, quase preto ou quase branco: matiz nao conta
        tot += 1
        hd = h * 360
        if not (faixa[0] - folga <= hd <= faixa[1] + folga):
            fora += 1
    return fora / max(1, tot), tot


def teste_completo():
    res = dict(data=time.strftime("%Y-%m-%d %H:%M"), erros=[], avisos=[])
    estilos, paletas = E.ESTILOS_NOMES, list(E.PALETAS)
    # 1) as 1.380 combinacoes: renderiza tudo, sem erro, sem imagem vazia
    t0 = time.time(); n = 0; vazias = []; tempos = {}
    for est in estilos:
        te = time.time()
        for pal in paletas:
            try:
                im = E.montar_quadro(2.0 + (n % 7) * 0.37, 72, 72, E.PALETAS[pal], E.ESTILOS_MAP[est], None)
                if im.convert("L").getextrema()[1] < 25:
                    vazias.append((est, pal))
            except Exception as e:                       # registra e continua
                res["erros"].append("%s | %s: %r" % (est, pal, e))
            n += 1
        tempos[est] = round((time.time() - te) / len(paletas), 3)
    res["combinacoes"] = n
    res["combinacoes_ok"] = n - len(res["erros"])
    res["vazias"] = vazias
    res["tempo_total_s"] = round(time.time() - t0, 1)
    res["tempo_medio_por_quadro_72px_s"] = tempos

    # 2) Dourado Real: nenhum estilo pode sair com verde, ciano, azul ou violeta
    dr = {}
    for est in estilos:
        f, tot = matiz_fora(ink_de(est, "Dourado Real", 140))
        dr[est] = round(f, 4)
    res["dourado_real_fracao_fora_32_52"] = dr
    res["dourado_real_ok"] = all(v <= 0.01 for v in dr.values())

    # 3) trocar a paleta nao muda a geometria (receitas 3D: mascara identica)
    geo = {}
    for est in estilos:
        if not E.ESTILOS_MAP[est].get("receita"):
            continue
        a = ink_de(est, "Dourado Real"); b = ink_de(est, "Esmeralda-Rubi"); c = ink_de(est, "Gelo")
        geo[est] = round(max(dif_mascaras(a, b), dif_mascaras(a, c)), 5)
    res["geometria_muda_com_paleta"] = {k: v for k, v in geo.items() if v > 0}
    res["geometria_independente_ok"] = all(v == 0 for v in geo.values())

    # 4) os 28 modelos sao diferentes entre si (assinatura e desenho)
    ass = {nm: M3.assinatura(M3.cena_de(nm, 3.0)) for nm in M3.NOMES_RECEITAS}
    iguais = [(a, b) for i, a in enumerate(M3.NOMES_RECEITAS) for b in M3.NOMES_RECEITAS[i + 1:] if ass[a] == ass[b]]
    mks = {nm: ink_de(nm, "Dourado Real", 100) for nm in M3.NOMES_RECEITAS}
    parecidos = []
    for i, a in enumerate(M3.NOMES_RECEITAS):
        for b in M3.NOMES_RECEITAS[i + 1:]:
            d = dif_mascaras(mks[a], mks[b])
            if d < 0.04:
                parecidos.append((a, b, round(d, 4)))
    res["modelos_assinatura_igual"] = iguais
    res["modelos_desenho_parecido_<4%"] = parecidos
    res["modelos_distintos_ok"] = not iguais and not parecidos

    # 5) variacoes: semente reproduzivel e diferente das fontes
    var = {}
    for k in range(1, 16):
        nome = "Variacao %02d" % k
        g1, g2 = M3.genoma_variacao(k), M3.genoma_variacao(k)
        a1 = M3.assinatura(M3.cena_de(nome, 3.0)); a2 = M3.assinatura(M3.cena_de(nome, 3.0))
        iv = ink_de(nome, "Dourado Real", 100)
        dmin = min(dif_mascaras(iv, mks[f]) for f in g1["fontes"])
        var[nome] = dict(fontes=g1["fontes"], estrategias=g1["nomes"], semente=g1["semente"],
                         reproduzivel=(g1 == g2 and a1 == a2), dif_minima_das_fontes=round(dmin, 4))
    res["variacoes"] = var
    res["variacoes_ok"] = all(v["reproduzivel"] and v["dif_minima_das_fontes"] >= 0.03 for v in var.values())

    # 6) regras de forma do manual
    regras = {}
    cn = M3.cena_de("Labirinto Circular", 3.0); regras["labirinto_caminho_bfs"] = cn.meta["caminho_ok"]
    cn = M3.cena_de("Yantra Sagrado", 3.0); regras["yantra_9_triangulos_4_5"] = (cn.meta["triangulos"], cn.meta["para_cima"], cn.meta["para_baixo"]) == (9, 4, 5)
    cn = M3.cena_de("Floco de Neve", 3.0); regras["floco_6_bracos"] = cn.meta["bracos_principais"] == 6
    cn = M3.cena_de("Girassol Infinito", 3.0); regras["girassol_137_508_sem_pavao"] = abs(cn.meta["angulo_graus"] - 137.508) < 0.01 and not cn.meta["pavao"]
    cn = M3.cena_de("Rosa dos Ventos", 3.0); regras["rosa_16_pontas"] = cn.meta["pontas"] == 16
    cn = M3.cena_de("Colmeia Hexagonal", 3.0); regras["colmeia_6_lados"] = cn.meta["lados"] == 6
    regras["pavao65_camadas"] = sum(E.GRUPOS_PAVAO65) == 65 and E.GRUPOS_PAVAO65 == (5, 10, 15, 20, 10, 5)
    regras["pavao65_grupos_por_camada"] = [E.GRUPO_PAVAO65(c) for c in (1, 5, 6, 15, 16, 30, 31, 50, 51, 60, 61, 65)] == [0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5]
    regras["30_paletas_5_cores"] = len(M3.PALETAS3D) == 30 and all(len(v["c"]) == 5 for v in M3.PALETAS3D.values())
    regras["nomes_do_catalogo_iguais"] = len(estilos) == 46 and len(paletas) == 30
    res["regras_de_forma"] = regras
    res["regras_ok"] = all(regras.values())

    res["tudo_ok"] = (not res["erros"] and not vazias and res["dourado_real_ok"] and res["geometria_independente_ok"]
                      and res["modelos_distintos_ok"] and res["variacoes_ok"] and res["regras_ok"])
    return res


def teste_ciclos(n):
    """resistencia (manual: 100 mil ciclos): geometria em tempos, sementes e detalhes sorteados, conferindo NaN e faces."""
    rng = random.Random(100000)
    nomes = M3.NOMES_RECEITAS + ["Variacao %02d" % k for k in range(1, 16)]
    prob = []; t0 = time.time()
    for i in range(n):
        nome = nomes[i % len(nomes)]
        t = rng.uniform(0, 600); det = rng.uniform(0.3, 1.5); sem = rng.randint(1, 10 ** 6)
        try:
            cn = M3.cena_de(nome, t, dict(detalhe=det, semente=21), sem if nome.startswith("Variacao") else None)
            p = M3.conferir_geometria(cn)
            if p or cn.total() == 0:
                prob.append((i, nome, t, det, sem, p[:2] or ["cena vazia"]))
        except Exception as e:
            prob.append((i, nome, t, det, sem, [repr(e)]))
        if i and i % 5000 == 0:
            print("ciclo", i, "problemas", len(prob), "%.0fs" % (time.time() - t0), flush=True)
    return dict(ciclos=n, problemas=prob[:200], total_problemas=len(prob), tempo_s=round(time.time() - t0, 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ciclos", type=int, default=0)
    a = ap.parse_args()
    os.makedirs(SAIDA, exist_ok=True)
    tag = time.strftime("%Y%m%d_%H%M")
    if a.ciclos:
        res = teste_ciclos(a.ciclos)
        arq = os.path.join(SAIDA, "ciclos_mandalas_%s.json" % tag)
    else:
        res = teste_completo()
        arq = os.path.join(SAIDA, "teste_mandalas_%s.json" % tag)
    with open(arq, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in res.items() if not isinstance(v, (dict, list))}, ensure_ascii=False))
    print("arquivo:", arq)
    if a.ciclos:
        with open(os.path.join(SAIDA, "CICLOS_FIM.txt"), "w", encoding="utf-8") as f:
            f.write("%s ciclos=%d problemas=%d arquivo=%s\n" % (time.strftime("%Y-%m-%d %H:%M"), res["ciclos"], res["total_problemas"], arq))


if __name__ == "__main__":
    main()
