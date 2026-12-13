# -*- coding: utf-8 -*-
"""Controle: o WebKit do Playwright no Windows toca QUALQUER audio? (mp3 solto, m4a, wav original)."""
import pathlib
from playwright.sync_api import sync_playwright
T = r"E:\PROJETOS\HEM - HIPNOSE E MEDITACAO\HIPNOLAB_PESQUISA\pacote_beta_tester\teste_formatos"
W = r"E:\PROJETOS\HEM - HIPNOSE E MEDITACAO\HIPNOLAB_PESQUISA\vozes_100_rodada2\voz2_001.wav"
arqs = [T + r"\mp3_64.mp3", T + r"\aac_64.m4a", W]
JS = """async (u)=>{const a=new Audio(u);a.muted=true;try{await Promise.race([a.play(),new Promise((_,f)=>setTimeout(()=>f('sem resposta'),6000))]);
 await new Promise(r=>setTimeout(r,1000));return 'tocou '+a.currentTime.toFixed(2);}catch(e){return 'falhou: '+e;}}"""
with sync_playwright() as pw:
    for nome, l in (("webkit", pw.webkit.launch), ("edge", lambda: pw.chromium.launch(channel="msedge")), ("firefox", pw.firefox.launch)):
        b = l()
        p = b.new_page()
        p.goto(pathlib.Path(r"D:\_TESTE_HIPNOLAB_27NOV\outra pasta com espaço\HIPNO-LAB_vozes_COMPLETO\ABRIR_AQUI.html").as_uri())
        for a in arqs:
            print(nome, a.split("\\")[-1], p.evaluate(JS, pathlib.Path(a).as_uri()))
        b.close()
