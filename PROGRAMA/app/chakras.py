# -*- coding: utf-8 -*-
"""
chakras.py - Tabela dos 7 chakras: cor de fundo, frequencia associada,
mantra e frase-semente pra meditacao guiada de abertura.

As frequencias em Hz aqui sao as "solfeggio" tradicionalmente ligadas a cada
chakra (uso esoterico/tradicional, nao medicina). Servem como tom de fundo.
"""

CHAKRAS = [
    dict(nome="Raiz (Muladhara)",        cor="#c0392b", cor_hue=0,   freq=396.0,
         mantra="LAM", tema="segurança, pertencimento, corpo",
         frase="Eu estou seguro. Eu pertenço. Minha base é firme."),
    dict(nome="Sacro (Svadhisthana)",    cor="#e67e22", cor_hue=28,  freq=417.0,
         mantra="VAM", tema="emoção, prazer, criatividade",
         frase="Eu sinto. Eu crio. Eu fluo com a vida."),
    dict(nome="Plexo Solar (Manipura)",  cor="#f1c40f", cor_hue=50,  freq=528.0,
         mantra="RAM", tema="poder pessoal, vontade, confiança",
         frase="Eu posso. Eu decido. Meu poder é meu."),
    dict(nome="Cardiaco (Anahata)",      cor="#27ae60", cor_hue=140, freq=639.0,
         mantra="YAM", tema="amor, compaixão, conexão",
         frase="Eu amo e sou amado. Meu coração está aberto."),
    dict(nome="Laringeo (Vishuddha)",    cor="#2980b9", cor_hue=210, freq=741.0,
         mantra="HAM", tema="verdade, expressão, voz",
         frase="Eu falo a minha verdade. Minha voz é clara."),
    dict(nome="Frontal / 3o Olho (Ajna)",cor="#8e44ad", cor_hue=275, freq=852.0,
         mantra="OM", tema="intuição, visão, clareza",
         frase="Eu vejo além. Minha intuição me guia."),
    dict(nome="Coronario (Sahasrara)",   cor="#9b59b6", cor_hue=290, freq=963.0,
         mantra="AH", tema="conexão, consciência, unidade",
         frase="Eu sou um só com o todo. A luz me atravessa."),
]

CHAKRA_NOMES = [c["nome"] for c in CHAKRAS]
CHAKRA_MAP = {c["nome"]: c for c in CHAKRAS}


def roteiro_abertura_chakras(respiracoes_por_chakra=1):
    """Gera um roteiro-base de frases pra abertura sequencial dos 7 chakras.
    Retorna lista de dicts prontos pra virar 'frases' de sessao."""
    roteiro = []
    for c in CHAKRAS:
        roteiro.append(dict(
            texto=c["frase"],
            chakra=c["nome"],
            cor=c["cor"],
            freq=c["freq"],
            mantra=c["mantra"],
            segundos=18.0,
            respiracao="Coerencia 5-5",
        ))
    return roteiro


# ------------------------------------------------------------------ meditacao cantada
# Pedido do doug 10/11: guiar cada chakra com voz calma e depois CANTAR o mantra
# longo (LAAAAMMM...), com tigelas tibetanas e drone por baixo.
GUIAS = {
    "Raiz (Muladhara)": "Leve a sua atenção para a base da coluna... sinta o peso do corpo... uma luz vermelha, firme e quente.",
    "Sacro (Svadhisthana)": "Agora, logo abaixo do umbigo... uma luz laranja... suave como água que flui.",
    "Plexo Solar (Manipura)": "Suba para o centro do abdômen... uma luz amarela... como um pequeno sol que aquece.",
    "Cardiaco (Anahata)": "Agora o centro do peito... uma luz verde... o coração se abre, leve e tranquilo.",
    "Laringeo (Vishuddha)": "Leve a atenção para a garganta... uma luz azul clara... a sua voz livre e calma.",
    "Frontal / 3o Olho (Ajna)": "Entre as sobrancelhas... uma luz índigo... a mente quieta e clara.",
    "Coronario (Sahasrara)": "No alto da cabeça... uma luz violeta... você e tudo ao redor, em paz.",
}


def roteiro_meditacao_cantada(repeticoes=3):
    """Frases da meditacao: abertura, 7 chakras (guia falado + mantra cantado) e fecho."""
    r = [dict(texto="Encontre uma posição confortável... e respire devagar... deixe o corpo pesar.", segundos=9, pausa=3,
              respiracao="Coerencia 5-5", chakra="", cor="", freq=0.0, mantra="", canto=0),
         dict(texto="Vamos passar por cada centro de energia... ouvindo... e sentindo a vibração de cada som.", segundos=9, pausa=3,
              respiracao="Coerencia 5-5", chakra="", cor="", freq=0.0, mantra="", canto=0)]
    for c in CHAKRAS:
        r.append(dict(texto=GUIAS.get(c["nome"], c["frase"]) + " [pausa 1.5] " + c["frase"], segundos=12, pausa=2,
                      respiracao="Coerencia 5-5", chakra=c["nome"], cor=c["cor"], freq=c["freq"],
                      mantra=c["mantra"], canto=int(repeticoes)))
    r.append(dict(texto="Agora todos os centros brilham juntos... do alto da cabeça... até a base da coluna... em harmonia.",
                  segundos=10, pausa=3, respiracao="Coerencia 5-5", chakra="", cor="", freq=0.0, mantra="AUM", canto=2))
    r.append(dict(texto="Fique aqui o quanto quiser... e quando desejar... volte devagar... sentindo-se renovado.",
                  segundos=10, pausa=6, respiracao="off", chakra="", cor="", freq=0.0, mantra="", canto=0))
    return r


CONFIG_CANTADA = {
    "frequencia": {"tipo": "binaural", "dose": "Meditação Profunda", "vol": 0.22,
                   "paisagem": {"tigelas": 0.45, "drone": 0.3}},
    "visual": {"camada": "mandala", "efeito_zoom": 0.3, "efeito_rotacao": 0.2, "efeito_ritmo": "respiracao"},
    "mandala": {"estilo": "Mandala Lotus", "respiracao": "Coerencia 5-5"},
    "voz": {"velocidade": 100, "pausa_entre_frases": 2.0, "modelo": "xtts_zofija", "eco": 0.2},   # 07/12: voz aprovada nas rodadas
    "mixer": {"ducking": 0.6, "voz_dupla": 0.15, "voz_graves": 2.5, "voz_agudos": -3.0},
}
try:   # sem a voz neural instalada, fica a do Windows
    import tts_voz as _T
    if "xtts_zofija" not in _T.PERFIS:
        CONFIG_CANTADA["voz"]["modelo"] = "feminina_suave"
except Exception:
    CONFIG_CANTADA["voz"]["modelo"] = "masculina_hipnose"
