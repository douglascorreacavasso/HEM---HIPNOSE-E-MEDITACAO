# -*- coding: utf-8 -*-
"""
sessao.py - Modelo de dados de uma sessao de auto-hipnose + salvar/carregar.

Uma sessao e um documento JSON com tudo: imagem de foco, lista de frases,
config de mandala, config de frequencia, voz, respiracao, modo (transe/guiado).
Isso e o "doc" que o Doug pediu pra salvar/importar/ler-todos-da-pasta.
"""
import os, json, datetime, glob, tempfile

# limite de frases (o Doug pediu um limite)
LIMITE_FRASES = 80   # 15/11: induções completas (chakras) passam de 40 frases

# AUTOHIPNOSE_RAIZ (opcional) muda a pasta de dados - usado nos testes para nao
# deixar lixo na pasta do programa.
RAIZ = os.environ.get("AUTOHIPNOSE_RAIZ") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA_SESSOES = os.path.join(RAIZ, "sessoes")
os.makedirs(PASTA_SESSOES, exist_ok=True)

MODOS = ["transe", "guiado"]


def _voz_padrao():
    """Revisao 10/11: a voz do Windows soa robotizada; a padrao passa a ser a
    neural Faber (Piper) quando ela estiver instalada."""
    try:
        import tts_voz
        if "xtts_zofija" in tts_voz.PERFIS:   # 07/12: aprovada pelo doug na rodada 3 e "melhor" do beta tester Ti
            return "xtts_zofija"
        if "xtts_nova" in tts_voz.PERFIS:     # 15/11: a mais aprovada pelo doug nos 100 audios
            return "xtts_nova"
        if "xtts_ana" in tts_voz.PERFIS:      # auditoria 10/11: Piper troca palavras
            return "xtts_ana"
    except Exception:
        pass
    return "masculina_hipnose"


def _mixer_padrao():
    try:
        import estudio_audio
        return dict(estudio_audio.MIXER_PADRAO)
    except Exception:
        return {}


def sessao_nova(nome="Nova Sessao"):
    """Estrutura padrao de uma sessao vazia."""
    return {
        "versao": 2,
        "nome": nome,
        "criada_em": datetime.datetime.now().isoformat(timespec="seconds"),
        "modo": "transe",                 # "transe" ou "guiado"
        "imagem_foco": "",                # caminho da imagem de fundo (o "foco")
        "imagem_opacidade": 0.25,         # de leve, tecnica de fixacao
        "objetivo": "",                   # o que a pessoa quer vibrar (estilo O Segredo)

        # ---- frases (afirmacoes/comandos) ----
        # cada frase: {texto, segundos, respiracao, chakra, cor, freq, mantra, pausa}
        "frases": [],

        # ---- mandala ----
        "mandala": {
            "estilo": "Vortex Hipnotico",
            "paleta": "Ciano-Ouro (foto original)",
            "fundo": "Succao Violeta",
            "respiracao": "4-7-8 (relaxar)",
            "velocidade": 1.0,
            "rastro": True,
            "fade": 0.12,
            "inclinacao": 0,          # 07/12 manual: profundidade 3D (0 = de frente)
            "movimento": "normal",    # normal | reduzido | estatico
        },

        # ---- frequencia sonora de fundo ----
        "frequencia": {
            "tipo": "binaural",           # binaural|isocronico|tom|off
            "faixa": "Theta 6 Hz (hipnose)",
            "portadora": 200.0,
            "solfeggio": "528 Hz (transformacao/DNA)",
            "vol": 0.28,                  # revisao 10/11: batida mais baixa, voz com presenca
            "ruido_rosa": False,
            "vol_ruido": 0.10,
            "dose": "Auto-hipnose Clássica",  # doses.DOSES (vazio = batida fixa da faixa)
            "paisagem": {"ondas": 0.25, "drone": 0.15},  # paisagens.CAMADAS -> volume
            # camadas EXTRAS de frequencia (estilo i-doser em multicamadas), ate 4:
            # {"tipo": binaural|isocronico|monaural, "portadora": Hz, "modo": "segue"|"fixa",
            #  "batida": Hz (modo fixa), "multiplica": x (modo segue a dose), "vol": 0..0.6}
            "camadas_extras": [],
        },

        # ---- tela de transe (telas_transe.VISUAL_PADRAO) ----
        "visual": {
            "camada": "mandala", "camada2": "off", "mistura2": 0.45, "paleta": "",
            "velocidade": 1.0, "padrao": "", "simetria": 8, "pulso_luz": 0.0,
            "respiracao_guia": True, "vinheta": 0.5, "texto_estilo": "neon", "brilho": 1.0,
            "efeito_rotacao": 0.0, "efeito_zoom": 0.0, "efeito_ondulacao": 0.0, "efeito_redemoinho": 0.0,
            "efeito_cruzamento": 0.0, "efeito_cor": 0.0, "efeito_ritmo": "respiracao",
        },
        "tema": "livre",

        # ---- estudio de audio (estudio_audio.MIXER_PADRAO) ----
        "mixer": _mixer_padrao(),

        # ---- voz (narracao/meditacao guiada) ----
        "voz": {
            "ativa": True,
            "modelo": _voz_padrao(),        # neural (Piper) se existir; senao Daniel
            "velocidade": 100,              # palavras/min (15/11: hipnotistas medidos falam 93-103)
            "volume": 0.9,
            "pausa_entre_frases": 3.0,      # segundos de silencio entre frases
            "eco": 0.2,                     # reverb suave na voz (0 = seco)
            # curva de ritmo (15/11): a voz desacelera/fica mais grave ao longo do transe
            "curva": {"ativa": False, "vel_ini": 105, "vel_fim": 90, "tom_fim": -6, "vol_fim": 0.85, "forma": "suave"},
        },
    }


def frase_nova(texto="", segundos=15.0, respiracao="off"):
    return {
        "texto": texto,
        "segundos": float(segundos),
        "respiracao": respiracao,
        "chakra": "",
        "cor": "",
        "freq": 0.0,
        "mantra": "",
        "pausa": 1.5,
        "repeticoes": 1,
        "canto": 0,          # >0: canta o 'mantra' da frase N vezes depois da fala
    }


def _slug(nome):
    base = "".join(c if c.isalnum() or c in " -_" else "_" for c in nome).strip()
    return base.replace(" ", "_") or "sessao"


def gravar_json_atomico(caminho, dados):
    """Grava em arquivo temporário exclusivo, na mesma pasta; nunca trunca o original."""
    pasta = os.path.dirname(os.path.abspath(caminho))
    fd, tmp = tempfile.mkstemp(prefix=".hem-", suffix=".tmp", dir=pasta)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, caminho)
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def salvar(sessao, pasta=PASTA_SESSOES):
    """Salva a sessao como .hipnose.json na pasta. Retorna caminho."""
    os.makedirs(pasta, exist_ok=True)
    sessao["salva_em"] = datetime.datetime.now().isoformat(timespec="seconds")
    nome = _slug(sessao.get("nome", "sessao"))
    caminho = os.path.join(pasta, f"{nome}.hipnose.json")
    gravar_json_atomico(caminho, sessao)
    return caminho


def carregar(caminho):
    with open(caminho, "r", encoding="utf-8") as f:
        s = json.load(f)
    # completa campos que faltem (compat com versoes futuras)
    base = sessao_nova()
    for k, v in base.items():
        s.setdefault(k, v)
    return s


def listar(pasta=PASTA_SESSOES):
    """Le todas as sessoes da pasta (o 'ler todos que ja tiver' do Doug).
    Retorna lista de (caminho, nome, modo, n_frases, salva_em)."""
    itens = []
    for cam in sorted(glob.glob(os.path.join(pasta, "*.hipnose.json"))):
        try:
            with open(cam, "r", encoding="utf-8") as f:
                s = json.load(f)
            itens.append(dict(
                caminho=cam,
                nome=s.get("nome", os.path.basename(cam)),
                modo=s.get("modo", "?"),
                n_frases=len(s.get("frases", [])),
                salva_em=s.get("salva_em", s.get("criada_em", "")),
            ))
        except Exception as e:
            itens.append(dict(caminho=cam, nome=os.path.basename(cam),
                              modo="ERRO", n_frases=0, salva_em=str(e)))
    return itens


def duracao_estimada(sessao):
    """Estima duracao total em segundos (soma das frases + pausas)."""
    voz = sessao.get("voz", {})
    pausa_extra = float(voz.get("pausa_entre_frases", 0)) if voz.get("ativa") else 0.0
    total = 0.0
    for fr in sessao.get("frases", []):
        rep = int(fr.get("repeticoes", 1))
        total += (float(fr.get("segundos", 15)) + float(fr.get("pausa", 0)) + pausa_extra) * rep
    return max(total, 5.0)


if __name__ == "__main__":
    s = sessao_nova("Teste Confianca")
    s["frases"] = [frase_nova("Eu sou calmo e confiante", 12, "4-7-8 (relaxar)"),
                   frase_nova("Cada respiracao me acalma", 10)]
    c = salvar(s)
    print("salvo:", c)
    print("listagem:", listar())
    print("duracao estimada:", duracao_estimada(s), "s")
    print("recarregado:", carregar(c)["nome"])
