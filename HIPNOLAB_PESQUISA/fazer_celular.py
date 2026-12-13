# -*- coding: utf-8 -*-
"""Faz a versao CELULAR de uma galeria de audio (18/11/2026, pedido do doug para o beta tester):
UM arquivo HTML so, com os audios DENTRO (mp3 leve), tela ajustada ao celular, notas salvas sozinhas,
"📄 Salvar pagina com as notas" e microfone com conversao para texto (do aval_addon).
Uso: python fazer_celular.py pagina.html  ->  pagina_CELULAR.html (na mesma pasta)"""
import base64
import os
import re
import subprocess
import sys

sys.path.insert(0, r"E:\ORFEU_TRABALHO\ORFEU")
CSS_CEL = '''<style>
@media (max-width:700px){
 body{padding:10px!important;font-size:16px!important}
 .grade{grid-template-columns:1fr!important}
 #aval-barra{position:static!important;max-width:none!important;margin:12px 0}
 #barra{position:static!important}
 audio{width:100%!important}
 textarea{font-size:16px!important}
 button{min-height:40px}
 table{display:block;overflow-x:auto}
}
</style>'''


def mp3_base64(cam, ff):
    tmp = cam + ".cel.mp3"
    subprocess.run([ff, "-y", "-v", "error", "-i", cam, "-ac", "1", "-ar", "24000", "-b:a", "64k", tmp], check=True)
    dados = base64.b64encode(open(tmp, "rb").read()).decode()
    os.remove(tmp)
    return "data:audio/mpeg;base64," + dados


def fazer(pagina):
    import motor_voz as MV
    ff = MV._ffmpeg()
    pasta = os.path.dirname(os.path.abspath(pagina))
    s = open(pagina, encoding="utf-8").read()
    cache = {}

    def troca(m):
        nome = m.group(1)
        cam = os.path.join(pasta, nome)
        if not os.path.exists(cam):
            return m.group(0)
        if nome not in cache:
            cache[nome] = mp3_base64(cam, ff)
        return 'src="' + cache[nome] + '"'
    s = re.sub(r'src="([^"]+\.(?:wav|mp3|m4a|ogg))"', troca, s)
    if "name=\"viewport\"" not in s and "name='viewport'" not in s:
        s = s.replace("<head>", '<head><meta name="viewport" content="width=device-width, initial-scale=1">', 1)
    s = s.replace("</head>", CSS_CEL + "</head>", 1)
    s = s.replace("preload=\"none\"", "preload=\"metadata\"")
    saida = re.sub(r"\.html?$", "", pagina) + "_CELULAR.html"
    open(saida, "w", encoding="utf-8").write(s)
    print(saida, len(cache), "audios dentro,", round(os.path.getsize(saida) / 2 ** 20, 1), "MB")
    return saida


if __name__ == "__main__":
    for p in sys.argv[1:]:
        fazer(p)
