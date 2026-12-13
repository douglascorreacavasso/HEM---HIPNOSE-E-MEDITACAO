# -*- coding: utf-8 -*-
"""
doses.py - "Doses" binaurais: programas de batida que MUDAM no tempo.

Cada dose e uma curva da batida (Hz) ao longo da sessao, feita de etapas
(fracao_do_tempo, batida_inicial, batida_final). A curva e esticada para a
duracao real da sessao, entao a mesma dose serve para 10 ou 60 minutos.

Base honesta: o efeito de "arrastar" a atividade cerebral (entrainment) por
batida binaural e estudado, mas e modesto e varia de pessoa para pessoa. Aqui
e uma ferramenta de relaxamento/foco, nao tratamento.
"""

# nome -> dict(icone, descricao, portadora, tipo, etapas[(fracao, ini, fim)], cor)
DOSES = {
    "Relaxamento Profundo": dict(
        icone="🌊", cor="#38bdf8", portadora=200.0, tipo="binaural",
        descricao="Alpha 10 Hz descendo devagar até Theta 6 Hz.",
        etapas=[(0.25, 10.0, 8.0), (0.50, 8.0, 6.0), (0.25, 6.0, 6.0)]),
    "Transe Theta": dict(
        icone="🌀", cor="#a78bfa", portadora=180.0, tipo="binaural",
        descricao="Descida para Theta 4,5 Hz, a faixa clássica do transe.",
        etapas=[(0.35, 10.0, 6.0), (0.45, 6.0, 4.5), (0.20, 4.5, 4.5)]),
    "Sono Delta": dict(
        icone="😴", cor="#6366f1", portadora=150.0, tipo="binaural",
        descricao="Theta até Delta 1,5 Hz para pegar no sono.",
        etapas=[(0.25, 8.0, 4.0), (0.35, 4.0, 1.5), (0.40, 1.5, 1.5)]),
    "Foco Laser": dict(
        icone="🎯", cor="#22d3ee", portadora=250.0, tipo="isocronico",
        descricao="Sobe para Beta 14 Hz e segura (estudo, trabalho).",
        etapas=[(0.20, 10.0, 14.0), (0.80, 14.0, 14.0)]),
    "Energia Matinal": dict(
        icone="⚡", cor="#facc15", portadora=240.0, tipo="isocronico",
        descricao="Acorda de Alpha para Beta 18 Hz.",
        etapas=[(0.40, 10.0, 18.0), (0.60, 18.0, 18.0)]),
    "Fluxo Criativo": dict(
        icone="🎨", cor="#f472b6", portadora=210.0, tipo="binaural",
        descricao="Fronteira Alpha/Theta (7,5 Hz), estado de ideias soltas.",
        etapas=[(0.30, 10.0, 7.5), (0.40, 7.5, 8.5), (0.30, 8.5, 7.5)]),
    "Gamma 40": dict(
        icone="💎", cor="#34d399", portadora=300.0, tipo="isocronico",
        descricao="40 Hz constante (meditação de atenção).",
        etapas=[(0.10, 12.0, 40.0), (0.90, 40.0, 40.0)]),
    "Sonho Lúcido": dict(
        icone="🌙", cor="#818cf8", portadora=160.0, tipo="binaural",
        descricao="Ondas entre Theta e Delta, voltando a Theta no fim.",
        etapas=[(0.25, 8.0, 5.0), (0.25, 5.0, 3.0), (0.25, 3.0, 5.5), (0.25, 5.5, 4.0)]),
    "Auto-hipnose Clássica": dict(
        icone="🔮", cor="#c084fc", portadora=200.0, tipo="binaural",
        descricao="Desce até Theta 5 Hz e sobe para Alpha no despertar.",
        etapas=[(0.15, 10.0, 7.0), (0.30, 7.0, 5.0), (0.40, 5.0, 5.0), (0.15, 5.0, 10.0)]),
    "Ressonância 7,83": dict(
        icone="🌍", cor="#4ade80", portadora=200.0, tipo="binaural",
        descricao="7,83 Hz constante (a chamada ressonância Schumann).",
        etapas=[(0.10, 10.0, 7.83), (0.90, 7.83, 7.83)]),
    "Calma Rápida": dict(
        icone="🍃", cor="#2dd4bf", portadora=220.0, tipo="binaural",
        descricao="Alpha 10 → 8 Hz, curtinha para pausas do dia.",
        etapas=[(0.50, 12.0, 8.0), (0.50, 8.0, 8.0)]),
    "Meditação Profunda": dict(
        icone="🧘", cor="#e879f9", portadora=180.0, tipo="binaural",
        descricao="Theta 6 → 4 Hz bem lento, com volta suave.",
        etapas=[(0.20, 9.0, 6.0), (0.55, 6.0, 4.0), (0.25, 4.0, 6.0)]),
}

DOSES_NOMES = list(DOSES)


def etapas_escaladas(etapas, dur_s):
    """Converte etapas (fracao, ini, fim) em nos (tempo_s, batida) para np.interp."""
    total = sum(max(0.0, float(e[0])) for e in etapas) or 1.0
    tempos, valores = [0.0], [float(etapas[0][1])]
    t = 0.0
    for fr, ini, fim in etapas:
        d = max(0.0, float(fr)) / total * dur_s
        if d <= 0:
            continue
        if abs(valores[-1] - float(ini)) > 1e-9:
            tempos.append(t + 1e-3); valores.append(float(ini))
        t += d
        tempos.append(t); valores.append(float(fim))
    return tempos, valores


def curva(nome_ou_etapas, dur_s, pontos=200):
    """Amostra a curva para desenhar no grafico da interface."""
    import numpy as np
    et = DOSES[nome_ou_etapas]["etapas"] if isinstance(nome_ou_etapas, str) else nome_ou_etapas
    tk, vk = etapas_escaladas(et, dur_s)
    xs = np.linspace(0, dur_s, pontos)
    return xs.tolist(), np.interp(xs, tk, vk).tolist()


def catalogo():
    return [dict(nome=n, **{k: v for k, v in d.items()}) for n, d in DOSES.items()]
