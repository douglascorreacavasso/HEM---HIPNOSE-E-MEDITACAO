# -*- coding: utf-8 -*-
"""Validador do GEP V1 (Grafo de Experiência do Programa). Só lê.
Uso:  python validar_gep.py <arquivo.gep.sqlite | arquivo.gep.json>  [--exportar saida.gep.json]
Sai com código 0 se passou, 1 se tem erro. Erros impedem a importação no cérebro; avisos não."""
import json
import math
import re
import sqlite3
from contextlib import closing
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gep import ORIGENS, TIPOS_ARESTA, TIPOS_NO, ID_RE, TEXTO_MAX, VERSAO_CONTRATO  # noqa: E402


def carregar(caminho):
    p = Path(caminho)
    if p.suffix == '.json':
        return json.loads(p.read_text(encoding='utf-8'))
    # Contexto de conexão SQLite não fecha o descritor por si só.
    # URI escapada também aceita espaços e caracteres reservados no caminho.
    with closing(sqlite3.connect(p.resolve().as_uri() + '?mode=ro', uri=True)) as con:
        con.row_factory = sqlite3.Row
        con.execute('BEGIN')
        d = {'meta': {r['chave']: r['valor'] for r in con.execute('SELECT * FROM gep_meta')}}
        for t, k in (('gep_nos', 'nos'), ('gep_arestas', 'arestas'), ('gep_variaveis', 'variaveis'), ('gep_episodios', 'episodios')):
            d[k] = [dict(r) for r in con.execute(f'SELECT * FROM {t}')]
    for lst in (d['nos'], d['arestas']):
        for x in lst:
            x['fatos'] = json.loads(x.get('fatos') or '{}')
    for v in d['variaveis']:
        v['historico'] = json.loads(v.get('historico') or '[]')
    for e in d['episodios']:
        e['nos'] = json.loads(e.get('nos') or '[]')
    return d


def validar(d):
    erros, avisos = [], []
    meta = d.get('meta', {})
    prog = meta.get('programa')
    if meta.get('contrato') != VERSAO_CONTRATO:
        erros.append(f"meta.contrato = {meta.get('contrato')!r}; esperado {VERSAO_CONTRATO}")
    if not prog:
        erros.append('meta.programa vazio')
    ids = set()
    for n in d.get('nos', []):
        i = n.get('id', '')
        if not ID_RE.match(i):
            erros.append(f'nó com id fora do padrão programa:nome -> {i!r}')
        elif prog and not i.startswith(prog + ':'):
            erros.append(f'nó {i} não começa com o nome do programa ({prog}:)')
        if i in ids:
            erros.append(f'nó duplicado {i}')
        ids.add(i)
        if n.get('tipo') not in TIPOS_NO:
            erros.append(f'nó {i}: tipo {n.get("tipo")!r} fora da lista')
        if n.get('origem') not in ORIGENS:
            erros.append(f'nó {i}: origem {n.get("origem")!r} inválida')
        if len(str(n.get('texto', ''))) > TEXTO_MAX:
            erros.append(f'nó {i}: texto com mais de {TEXTO_MAX} caracteres (guarde como arquivo)')
        if n.get('origem') == 'modelo_externo_alvo' and n.get('tipo') != 'arquivo':
            erros.append(f'nó {i}: modelo externo só pode entrar como ALVO de imitação (tipo arquivo), nunca como conhecimento')
        if n.get('tipo') == 'arquivo' and not (n.get('fatos', {}).get('sha256') and n.get('fatos', {}).get('caminho')):
            erros.append(f'nó {i}: arquivo sem caminho ou sha256')
    arestas = set()
    for a in d.get('arestas', []):
        i = a.get('id', '')
        if a.get('de') not in ids or a.get('para') not in ids:
            erros.append(f'aresta {i}: liga nó que não existe ({a.get("de")} -> {a.get("para")})')
        if a.get('tipo') not in TIPOS_ARESTA:
            erros.append(f'aresta {i}: tipo {a.get("tipo")!r} fora da lista')
        if a.get('origem') not in ORIGENS:
            erros.append(f'aresta {i}: origem inválida')
        try:
            if not math.isfinite(float(a.get('peso'))):
                raise ValueError
        except Exception:
            erros.append(f'aresta {i}: peso inválido')
        chave = (a.get('de'), a.get('para'), a.get('tipo'))
        if chave in arestas:
            erros.append(f'aresta duplicada {chave}')
        arestas.add(chave)
        if a.get('de') == a.get('para'):
            avisos.append(f'aresta {i} liga um nó a ele mesmo')
    for v in d.get('variaveis', []):
        if v.get('no_id') not in ids:
            erros.append(f'variável {v.get("nome")} sem nó')
        mn, mx, val = v.get('minimo'), v.get('maximo'), v.get('valor')
        if mn is not None and mx is not None and val is not None and not (mn <= val <= mx):
            avisos.append(f'variável {v.get("nome")} = {val} fora da faixa [{mn}, {mx}]')
    for e in d.get('episodios', []):
        if e.get('origem') not in ORIGENS:
            erros.append(f'episódio {e.get("id")}: origem inválida')
        for n in e.get('nos', []):
            if n not in ids:
                erros.append(f'episódio {e.get("id")}: nó {n} não existe')
        if e.get('nota') is not None and not (0 <= float(e['nota']) <= 1):
            erros.append(f'episódio {e.get("id")}: nota fora de 0..1')
    soltos = ids - {a.get('de') for a in d.get('arestas', [])} - {a.get('para') for a in d.get('arestas', [])}
    if soltos and len(soltos) > len(ids) * 0.5:
        avisos.append(f'{len(soltos)} de {len(ids)} nós sem nenhuma ligação (experiência ainda não conectada)')
    return erros, avisos


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    d = carregar(sys.argv[1])
    erros, avisos = validar(d)
    print(f"programa={d.get('meta', {}).get('programa')}  nós={len(d.get('nos', []))}  arestas={len(d.get('arestas', []))}  "
          f"variáveis={len(d.get('variaveis', []))}  episódios={len(d.get('episodios', []))}")
    for a in avisos[:30]:
        print('AVISO:', a)
    for e in erros[:60]:
        print('ERRO:', e)
    if '--exportar' in sys.argv:
        destino = sys.argv[sys.argv.index('--exportar') + 1]
        Path(destino).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')
        print('exportado:', destino)
    print('PASSOU' if not erros else f'REPROVADO ({len(erros)} erros)')
    sys.exit(0 if not erros else 1)


if __name__ == '__main__':
    main()
