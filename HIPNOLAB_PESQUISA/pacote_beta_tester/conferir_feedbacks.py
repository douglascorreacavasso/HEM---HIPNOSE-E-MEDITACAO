# -*- coding: utf-8 -*-
"""Roda receitas_gerais.conferir_entrega no pacote novo e procura, em TODAS as pastas de Feedbacks, atalhos .lnk/.url e
caminhos absolutos (o mesmo problema do HIPNO-LAB). So le; nao muda nada."""
import glob, json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
OF = glob.glob(r"E:\PROJETOS\RIP*\OFICINA_FORJA")[0]
sys.path.insert(0, OF)
import receitas_gerais as RG  # noqa: E402

FB = r"C:\Users\Douglas\Downloads\Feedbacks"
PB = os.path.join(FB, "03 - HIPNO-LAB (vozes de hipnose)", "PARA_BETA_TESTER")
saida = {}
for z in sorted(glob.glob(os.path.join(PB, "*.zip"))):
    r = RG.conferir_entrega(z)
    saida[os.path.basename(z)] = r
    print(os.path.basename(z), "ok" if r["ok"] else "ERRO", r["tamanho_mb"], "MB", r["erros"][:3], r["avisos"][:3])

print("\n=== pastas de Feedbacks")
try:
    import win32com.client  # noqa
    sh = win32com.client.Dispatch("WScript.Shell")
except Exception:
    sh = None
lista = {}
for p in sorted(os.listdir(FB)):
    cam = os.path.join(FB, p)
    if not os.path.isdir(cam):
        continue
    lnks, abs_ = [], []
    for raiz, dirs, nomes in os.walk(cam):
        if "PARA_BETA_TESTER" in raiz:
            continue
        for n in nomes:
            c = os.path.join(raiz, n)
            if n.lower().endswith((".lnk", ".url")):
                alvo = ""
                if sh and n.lower().endswith(".lnk"):
                    try:
                        alvo = sh.CreateShortcut(c).TargetPath
                    except Exception:
                        pass
                elif n.lower().endswith(".url"):
                    alvo = next((l[4:].strip() for l in open(c, errors="replace") if l.startswith("URL=")), "")
                lnks.append((os.path.relpath(c, cam), alvo))
    r = RG.conferir_entrega(cam, limite_mb=10 ** 6)
    abs_ = [e for e in r["erros"] if "caminho absoluto" in e]
    lista[p] = dict(atalhos=lnks, caminhos_absolutos=abs_[:20], n_abs=len(abs_), tamanho_mb=r["tamanho_mb"])
    print(f"\n[{p}] {len(lnks)} atalhos, {len(abs_)} caminhos absolutos, {r['tamanho_mb']} MB")
    for a, alvo in lnks:
        print("   LNK", a, "->", alvo)
    for e in abs_[:6]:
        print("   ABS", e[:200])
json.dump(dict(pacote=saida, feedbacks=lista), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "conferencia_feedbacks.json"),
                                                     "w", encoding="utf-8"), ensure_ascii=False, indent=1)
