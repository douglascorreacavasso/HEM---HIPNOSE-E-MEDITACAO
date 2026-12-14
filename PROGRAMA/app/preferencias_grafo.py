# -*- coding: utf-8 -*-
"""Importação voluntária de preferências autorrelatadas para o GEP V1.
Cada fotografia agregada é imutável e idempotente; a mais recente é exibida.
Não alimenta as arestas de efeito, o pulso de transe ou a escolha automática.
"""
import hashlib
import json
import time
import grafo_aprendizado as GA

GOALS = ("general", "relax", "focus", "rest")
METHODS = ("visual", "text", "quiet")
MAX_ROWS = 10000
MAX_BYTES = 2 * 1024 * 1024
META = "hem_preferencias_snapshot"
ORIGEM = "uso_programa"


def _json(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def resumir(doc):
    """Valida tudo antes de tocar no banco; só conserva contagens e somas."""
    if (not isinstance(doc, dict) or type(doc.get("schema")) is not int
            or doc["schema"] not in (1, 2) or not isinstance(doc.get("ratings"), list)
            or not 1 <= len(doc["ratings"]) <= MAX_ROWS):
        raise ValueError("histórico vazio, versão inválida ou acima do limite")
    buckets = {(g, m): [0, 0, 0] for g in GOALS for m in METHODS}
    for r in doc["ratings"]:
        if not isinstance(r, dict):
            raise ValueError("avaliação inválida")
        goal = r.get("goal", "general" if doc["schema"] == 1 else None)
        method = r.get("method")
        if goal not in GOALS or method not in METHODS or (doc["schema"] == 1 and goal != "general"):
            raise ValueError("objetivo ou estímulo inválido")
        scores = [r.get(k) for k in ("comfort", "focus", "repeat")]
        if not all(type(v) is int and 1 <= v <= 5 for v in scores):
            raise ValueError("notas devem ser inteiros de 1 a 5")
        a = buckets[(goal, method)]
        a[0] += 1
        a[1] += sum(scores)
        a[2] += int(scores[0] <= 2)
    groups = []
    for goal in GOALS:
        items = []
        for method in METHODS:
            n, total, low = buckets[(goal, method)]
            items.append(dict(method=method, n=n, total=total, low=low))
        eligible = [x for x in items if x["n"] >= 2 and not x["low"]]
        best = []
        if all(x["n"] >= 2 for x in items) and eligible:
            top = max(eligible, key=lambda x: x["total"] / x["n"])
            best = [x["method"] for x in eligible if x["total"] * top["n"] == top["total"] * x["n"]]
        groups.append(dict(goal=goal, methods=items, preferred=best))
    return {"total": len(doc["ratings"]), "groups": groups, "source": "self_reported_practice"}


def _digest(summary):
    return hashlib.sha256(_json(summary).encode("utf-8")).hexdigest()


def importar(doc):
    summary = resumir(doc)
    digest = _digest(summary)
    prefix = GA.PROGRAMA + ":pratica."
    root = prefix + digest
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    with GA._trava:
        g = GA._g()
        try:
            # GEP.no/aresta confirmam individualmente. Aqui usamos o mesmo
            # esquema e IDs do contrato, numa transação única para a fotografia.
            con = g.con
            with con:
                con.execute("BEGIN IMMEDIATE")
                exists = con.execute("SELECT 1 FROM gep_nos WHERE id=?", (root,)).fetchone() is not None
                if not exists:
                    facts = dict(summary, pos=GA._pos(root, "sessao"), tipo_hipnolab="sessao")
                    con.execute(
                        "INSERT INTO gep_nos(id,texto,tipo,camada,fatos,origem,autor,criado) VALUES(?,?,?,?,?,?,?,?)",
                        (root, "Preferências de prática (autorrelato)", "entidade", "sessao", _json(facts), ORIGEM, "hipnolab", now))
                    ids = [root]
                    for group in summary["groups"]:
                        for item in group["methods"]:
                            if not item["n"]:
                                continue
                            name = root + "." + group["goal"] + "." + item["method"]
                            facts = dict(item, goal=group["goal"], pos=GA._pos(name, "variavel"), tipo_hipnolab="variavel")
                            con.execute(
                                "INSERT INTO gep_nos(id,texto,tipo,camada,fatos,origem,autor,criado) VALUES(?,?,?,?,?,?,?,?)",
                                (name, group["goal"] + " / " + item["method"], "variavel", "variavel", _json(facts), ORIGEM, "hipnolab", now))
                            eid = GA.PROGRAMA + ":e_" + hashlib.sha1((name + "|" + root + "|parte_de").encode()).hexdigest()[:20]
                            con.execute(
                                "INSERT INTO gep_arestas(id,de,para,tipo,peso,fatos,origem,autor,criado,usos) VALUES(?,?,?,?,?,?,?,?,?,?)",
                                (eid, name, root, "parte_de", 0.1, _json({"relacao": "snapshot_pratica", "avaliacoes": item["n"]}), ORIGEM, "hipnolab", now, 1))
                            ids.append(name)
                    entry = "Importação voluntária de preferências de prática (resumo)"
                    con.execute(
                        "INSERT INTO gep_episodios(id,quando,entrada,entrada_sha,nos,origem,autor) VALUES(?,?,?,?,?,?,?)",
                        (prefix + "ep." + digest, now, entry, hashlib.sha256(entry.encode()).hexdigest(), _json(ids), ORIGEM, "hipnolab"))
                con.execute("INSERT OR REPLACE INTO gep_meta(chave,valor) VALUES(?,?)", (META, root))
            return {"id": digest, "reutilizado": exists, **summary}
        finally:
            g.fechar()


def atual():
    con = GA._ler()
    if con is None:
        return None
    try:
        row = con.execute("SELECT valor FROM gep_meta WHERE chave=?", (META,)).fetchone()
        if not row:
            return None
        root = row[0]
        if not root.startswith(GA.PROGRAMA + ":pratica."):
            raise ValueError("referência de preferências inválida")
        node = con.execute("SELECT fatos FROM gep_nos WHERE id=?", (root,)).fetchone()
        if not node:
            raise ValueError("fotografia de preferências não encontrada")
        facts = json.loads(node[0])
        return {"id": root.rsplit(".", 1)[1], **{k: facts[k] for k in ("total", "groups", "source")}}
    finally:
        con.close()
