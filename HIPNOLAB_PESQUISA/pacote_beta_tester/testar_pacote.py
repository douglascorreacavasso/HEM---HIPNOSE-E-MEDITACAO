# -*- coding: utf-8 -*-
r"""Teste de verdade do pacote portatil (27/11/2026): abre o pacote JA DESCOMPACTADO em outra pasta/disco
em Chromium (motor do Chrome), Edge, Firefox e WebKit (motor do Safari/iPhone), no tamanho de PC e de celular.
Confere: audios tocam, envio gera o arquivo, copiar gera o texto, notas voltam ao reabrir, nada sai da tela no celular.
Uso: python testar_pacote.py PASTA_DO_PACOTE PASTA_RESULTADOS
"""
import json, os, sys, time, pathlib
from playwright.sync_api import sync_playwright

PAC, RES = sys.argv[1], sys.argv[2]
os.makedirs(RES, exist_ok=True)
URL = lambda nome: pathlib.Path(os.path.join(PAC, nome)).as_uri()

CONF_AUDIO = """async (idx) => {
  const as=[...document.querySelectorAll('audio')]; const out={total:as.length, mp3:document.createElement('audio').canPlayType('audio/mpeg'),
    m4a:document.createElement('audio').canPlayType('audio/mp4; codecs="mp4a.40.2"'), tocou:[]};
  for (const i of idx){ const a=as[i<0?as.length+i:i]; a.muted=true;
    try{ await Promise.race([a.play(), new Promise((_,f)=>setTimeout(()=>f('play() nao respondeu em 6 s'),6000))]); await new Promise(r=>setTimeout(r,1200)); out.tocou.push({i, ok:a.currentTime>0.3, t:+a.currentTime.toFixed(2), dur:+(a.duration||0).toFixed(1), erro:a.error?a.error.code:null}); a.pause(); }
    catch(e){ out.tocou.push({i, ok:false, erro:String(e)}); } }
  return out; }"""


def rodar(pw, nome_nav, nav, celular):
    r = dict(navegador=nome_nav, celular=celular, paginas={})
    opts = dict(accept_downloads=True)
    if celular:
        opts.update(viewport={"width": 390, "height": 844},
                    user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
                    if nome_nav == "webkit" else
                    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36")
        if nome_nav != "firefox":
            opts.update(is_mobile=True, has_touch=True)
    else:
        opts.update(viewport={"width": 1366, "height": 900})
    ctx = nav.new_context(**opts)
    pg = ctx.new_page()
    erros = []
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.goto(URL("ABRIR_AQUI.html"))
    r["indice_links"] = pg.eval_on_selector_all("a", "as=>as.map(a=>a.getAttribute('href'))")
    for pag in ("rodada3.html", "rodada2.html"):
        x = {}
        t0 = time.time()
        pg.goto(URL(pag), timeout=120000)
        x["carregou_s"] = round(time.time() - t0, 1)
        x["audio"] = pg.evaluate(CONF_AUDIO, [0, 1, -1])
        x["sai_da_tela"] = pg.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
        # avaliar 3 itens
        pg.fill("#avaliador", "Beta Teste Ção")
        for n, m in ((1, "melhor"), (2, "boa"), (3, "ruim")):
            pg.check(f'input[name="m{n}"][value="{m}"]')
        pg.fill('textarea[data-c="2"]', "gostei, mas um pouco rápida")
        pg.fill("#geral", "teste automático do pacote")
        x["contador"] = pg.inner_text("#conta")
        # enviar -> arquivo
        try:
            try:
                with pg.expect_download(timeout=8000) as dl:
                    pg.click("#enviar")
                d = dl.value
                x["envio_por"] = "botao Enviar"
            except Exception:      # celular: abriu a tela de compartilhar (sem tela no teste) -> link "Baixar o arquivo"
                with pg.expect_download(timeout=8000) as dl:
                    pg.click("#baixarDeNovo")
                d = dl.value
                x["envio_por"] = "compartilhar + link Baixar o arquivo"
            alvo = os.path.join(RES, f"{nome_nav}_{'cel' if celular else 'pc'}_{d.suggested_filename}")
            d.save_as(alvo)
            txt = open(alvo, encoding="utf-8-sig").read()
            dados = json.loads(txt.split("(nao apague) -----\n", 1)[1].split("\n----- FIM DOS DADOS")[0])
            x["envio"] = dict(ok=len(dados["itens"]) == 3 and dados["avaliador"] == "Beta Teste Ção", arquivo=os.path.basename(alvo),
                              itens=len(dados["itens"]))
        except Exception as e:
            x["envio"] = dict(ok=False, erro=str(e)[:200])
        x["msg_envio"] = pg.inner_text("#msg")
        # copiar para WhatsApp
        pg.click("#zap")
        time.sleep(0.5)
        cx = pg.input_value("#caixa")
        x["whatsapp"] = dict(ok=("#001" in cx and "Beta Teste Ção" in cx), linhas=cx.count("\n") + 1, msg=pg.inner_text("#msg"))
        # reabrir: notas voltam?
        pg.reload()
        x["reabrir"] = pg.evaluate("""()=>({nome:document.querySelector('#avaliador').value,
            m1:(document.querySelector('input[name=m1]:checked')||{}).value||'', c2:document.querySelector('textarea[data-c="2"]').value})""")
        x["reabrir"]["ok"] = x["reabrir"]["nome"] == "Beta Teste Ção" and x["reabrir"]["m1"] == "melhor"
        pg.screenshot(path=os.path.join(RES, f"{nome_nav}_{'cel' if celular else 'pc'}_{pag}.png"))
        pg.evaluate("localStorage.clear()")
        r["paginas"][pag] = x
    r["erros_js"] = erros
    ctx.close()
    return r


def main():
    res = []
    with sync_playwright() as pw:
        navs = [("chromium", lambda: pw.chromium.launch()),
                ("edge", lambda: pw.chromium.launch(channel="msedge")),
                ("firefox", lambda: pw.firefox.launch()),
                ("webkit", lambda: pw.webkit.launch())]
        quais = sys.argv[3].split(",") if len(sys.argv) > 3 else None
        for nome, abrir in navs:
            if quais and nome not in quais:
                continue
            try:
                nav = abrir()
            except Exception as e:
                res.append(dict(navegador=nome, erro_abrir=str(e)[:300]))
                continue
            for cel in (False, True):
                try:
                    res.append(rodar(pw, nome, nav, cel))
                except Exception as e:
                    res.append(dict(navegador=nome, celular=cel, erro=str(e)[:400]))
            nav.close()
    sufixo = ("_" + sys.argv[3].replace(",", "_")) if len(sys.argv) > 3 else ""
    json.dump(res, open(os.path.join(RES, f"resultado_testes{sufixo}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in res:
        if "paginas" not in r:
            print(r)
            continue
        for p, x in r["paginas"].items():
            a = x["audio"]
            print(f"{r['navegador']:8} {'CEL' if r['celular'] else 'PC '} {p:13} carregou {x['carregou_s']}s audios {a['total']} "
                  f"mp3={a['mp3'] or 'nao'} m4a={a['m4a'] or 'nao'} tocou={[t['ok'] for t in a['tocou']]} "
                  f"envio={x['envio'].get('ok')} zap={x['whatsapp']['ok']} reabrir={x['reabrir']['ok']} sai_da_tela={x['sai_da_tela']}")
        if r.get("erros_js"):
            print("   ERROS JS:", r["erros_js"][:3])


if __name__ == "__main__":
    main()
