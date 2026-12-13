# -*- coding: utf-8 -*-
"""RODADA 4 das vozes (Claude, 30/11/2026) - pedido do doug depois das notas da rodada 3 (24 audios) e da rodada 2 no celular.

O que o doug pediu:
  - TODAS as 20 vozes da rodada 2 (10 femininas e 10 masculinas), cada uma em 10 TONS:
    ASMR (perto do microfone), sussurro no ouvido, sussurrado devagar e pausado, concentrado, voz de comando,
    animado, triste, calma e suave, entonacao definida e natural;
  - CADA AUDIO COM UMA FRASE DIFERENTE (200 frases, nenhuma repetida, nenhuma a frase antiga), mais longas e mais curtas,
    e nao so de dormir e relaxar: tambem de acordar, de animar, de foco, de acolher;
  - aplicar todos os ajustes ja feitos.

Ajustes que vieram das notas:
  - rodada 3: "expressiva" foi a mais aprovada; as pausas de 1,3 s com a expressiva foram para "revisar" -> pausas moderadas
    (so os tons devagar/sussurro usam pausa longa); "natural pausada" do Luis Moray (o ultimo) foi o tom que o doug achou interessante;
  - etiquetas mais marcadas: pronuncia, chiado/ruido, voz robotica, volume -> (1) cada frase e conferida pelo leitor
    (faster-whisper) e refeita ate 3 vezes se faltar palavra ou aparecer "ponto"; (2) limpeza leve do chiado (porta espectral
    + corte acima de 7,5 kHz); (3) volume igualado (mesmo nivel medio em todos);
  - rodada 2 no celular: muitas masculinas com "toque robotizado no fundo" e "grave exagerado" -> temperatura mais baixa
    nas vozes masculinas e corte do grave abaixo de 70 Hz.

Como os tons sao feitos (o XTTS nao tem botao de emocao): velocidade, temperatura e pausa da fala, o TEXTO certo para o tom
e um tratamento de som feito aqui em numpy/scipy:
  - sussurro: a voz vira sopro (a "fonte" da voz troca as vibracoes das cordas vocais por ruido, mantendo a forma da boca:
    LPC); ASMR mistura sopro com um pouco de voz e realca o grave de perto do microfone; sussurro no ouvido vai so para um
    lado (estereo, com o atraso de um ouvido para o outro);
  - animado: tom 1,5 semitom acima; triste: 1,5 semitom abaixo e mais abafado; comando: tom 1 semitom abaixo e mais firme.
Roda com o Python do Orfeu (coqui-tts). Retoma de onde parou (itens.json). Placa de video se tiver memoria; senao processador."""
import json, os, re, sys, time
import numpy as np

SAIDA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"E:\ORFEU_TRABALHO\TESTES_QUALIDADE")
MODELO = r"E:\MODELOS_AI\coqui\tts\tts_models--multilingual--multi-dataset--xtts_v2"
SR = 24000

VOZES = [("Nova Hogarth", "feminina"), ("Asya Anara", "feminina"), ("Chandra MacFarland", "feminina"),
         ("Tammy Grit", "feminina"), ("Szofi Granger", "feminina"), ("Camilla Holmström", "feminina"), ("Lilya Stainthorpe", "feminina"),
         ("Zofija Kendrick", "feminina"), ("Narelle Moon", "feminina"),
         ("Aaron Dreschner", "masculina"), ("Baldur Sanjin", "masculina"), ("Luis Moray", "masculina"), ("Viktor Menelaos", "masculina"),
         ("Marcos Rudaski", "masculina"), ("Dionisio Schuyler", "masculina"), ("Damien Black", "masculina")]
# 06/12 avaliacao do beta tester Ti (rodadas 2 e 3) + notas do doug: sairam Henriette Usha ("forcada"), Gilberto Mathias (4 de 5 ruins),
# Craig Gutsy e Torcull Diarmuid (todas ruins). Ficam 16 vozes x 10 tons = 160 audios.

# tom: velocidade, temperatura, pausa entre frases (s), tratamento
TONS = [
    ("asmr", "ASMR (perto do microfone)", 0.88, 0.60, 0.9, "asmr"),
    ("sussurro_ouvido", "sussurro no ouvido", 0.90, 0.60, 0.8, "ouvido"),
    ("sussurrado_devagar", "sussurrado, devagar e pausado", 0.85, 0.60, 1.15, "sussurro"),
    ("concentrado", "concentrado", 0.95, 0.55, 0.7, "limpo"),
    ("comando", "voz de comando", 1.00, 0.55, 0.6, "comando"),
    ("animado", "animado", 1.06, 0.75, 0.35, "animado"),
    ("triste", "triste", 0.88, 0.70, 1.1, "triste"),
    ("calma_suave", "calma e suave", 0.92, 0.60, 1.0, "suave"),
    ("entonacao_definida", "entonação mais definida", 1.00, 0.72, 0.6, "limpo"),
    ("natural", "natural", 1.00, 0.65, 0.7, "limpo"),
]

FRASES = {
    "asmr": [
        "Estou aqui bem pertinho, e a minha voz vai ficando cada vez mais macia.",
        "Ouça o som suave das palavras, uma de cada vez, sem pressa nenhuma.",
        "Repare como o silêncio entre as frases também acalma.",
        "Deixe que esse sussurro desça devagar pelos seus ombros.",
        "Cada palavra que eu digo chega leve, como uma pena encostando na pele.",
        "Agora preste atenção só na minha voz, e deixe o resto lá fora.",
        "Imagine uma manta quentinha cobrindo você, bem devagar.",
        "Sinta o arrepio gostoso que começa na nuca e se espalha.",
        "Eu vou falar bem baixinho, e você só precisa escutar.",
        "Respire junto comigo, enchendo o peito com calma.",
        "Os seus pensamentos ficam pequenos, como gotas escorrendo no vidro.",
        "Escute o meu tom tranquilo, perto de você, sem nenhuma pressa.",
        "Tudo ao redor fica distante, e aqui dentro fica macio.",
        "Sinta o peso gostoso das pálpebras, cada vez mais pesado.",
        "Este momento é só seu, quieto e confortável.",
        "Vou contar baixinho de cinco até um, e você relaxa um pouco mais em cada número.",
        "A sua testa se solta, os seus lábios se soltam, a sua língua descansa.",
        "Ouça o som delicado da minha respiração, calma e regular.",
        "Deixe a minha voz embalar você, como uma canção sem melodia.",
        "Não precisa fazer nada agora, só sentir e escutar.",
    ],
    "ouvido": [
        "Aqui, bem no seu ouvido, eu conto um segredo: você já sabe relaxar.",
        "Escute só deste lado, e perceba o outro lado ficando em silêncio.",
        "A minha voz entra devagar e vai direto para onde está o cansaço.",
        "Ninguém mais precisa ouvir, isto fica só entre nós dois.",
        "Perceba o calor da minha voz chegando pertinho da sua orelha.",
        "Cada palavra sussurrada solta um nó que estava apertado.",
        "Ouça com atenção, porque eu vou falar cada vez mais baixo.",
        "Deixe a cabeça pender um pouco para este lado, bem confortável.",
        "Eu fico aqui ao seu lado enquanto a sua mente descansa.",
        "O que eu sussurro fica guardado em você, mesmo depois de acordar.",
        "Agora a sua orelha fica quente, e essa sensação desce pelo pescoço.",
        "Imagine que o mundo inteiro ficou mudo, e só existe esta voz.",
        "Sinta a cócega suave que cada sílaba deixa no seu ouvido.",
        "Você pode fechar os olhos e me escutar como num sonho.",
        "Bem baixinho, eu digo para você: está tudo seguro.",
        "Cada vez que eu sussurro uma palavra, você relaxa mais.",
        "Escute a pausa, e depois a próxima palavra, lenta e quente.",
        "Fique quietinho, e deixe que eu cuide do ritmo.",
        "Existe um lugar calmo dentro de você, e eu vou mostrar o caminho.",
        "Por último, um sussurro bem leve: está tudo bem agora.",
    ],
    "sussurro": [
        "Solte o ar pela boca, bem devagar, e espere.",
        "Uma respiração, mais uma, e o corpo fica mais pesado.",
        "Os pés descansam, as pernas descansam, tudo descansa.",
        "Não existe pressa aqui, cada coisa no seu tempo.",
        "Sinta o chão segurando você, firme e tranquilo.",
        "A luz do quarto fica mais fraca, e a mente acompanha.",
        "Agora, pense em uma escada que desce para um lugar calmo.",
        "Um degrau, e depois outro, e mais outro.",
        "Cada som lá de fora vira um motivo para relaxar ainda mais.",
        "Os ombros caem, as mãos abrem, o rosto fica sereno.",
        "Imagine a água morna de um lago parado.",
        "O tempo fica mais lento, e você também.",
        "Perceba o espaço entre uma batida do coração e a outra.",
        "Deixe as palavras chegarem, e deixe que elas passem.",
        "Você vai mais fundo agora, sem esforço.",
        "Mais um pouco, só mais um pouco, e tudo se aquieta.",
        "Os pensamentos passam como nuvens, devagar, bem devagar.",
        "O seu corpo sabe como descansar, deixe que ele faça isso.",
        "Fique neste silêncio por um instante.",
        "Bem calmo, bem lento, bem profundo.",
    ],
    "concentrado": [
        "Agora a sua atenção se junta num só lugar, clara e firme.",
        "Escolha uma tarefa, e veja todo o resto ficar em segundo plano.",
        "A sua mente fica afiada, como uma lâmina bem cuidada.",
        "Cada distração que aparece perde a força e vai embora.",
        "Você lê com calma e entende cada linha na primeira vez.",
        "Respire fundo, organize as ideias, e comece pelo mais importante.",
        "O seu foco dura o tempo que você precisar.",
        "Imagine um farol iluminando só o caminho à sua frente.",
        "Os números ficam claros, as palavras ficam claras, tudo faz sentido.",
        "Você termina o que começa, um passo de cada vez.",
        "O barulho de fora vira apenas um fundo distante.",
        "A sua memória guarda com facilidade o que você estuda agora.",
        "Concentre-se na respiração por três ciclos, e depois volte ao trabalho.",
        "Cada minuto de atenção vale por dez minutos distraídos.",
        "Você percebe detalhes que antes passavam despercebidos.",
        "A clareza cresce dentro de você, estável e calma.",
        "Quando a atenção escapar, traga de volta com gentileza.",
        "Agora você está presente, inteiro, aqui.",
        "O problema fica pequeno quando você olha para ele com calma.",
        "A sua mente trabalha em silêncio, rápida e precisa.",
    ],
    "comando": [
        "Feche os olhos agora.",
        "Inspire fundo, segure, e solte tudo de uma vez.",
        "Sente-se com a coluna reta e as mãos sobre as pernas.",
        "Escute apenas a minha voz e siga cada instrução.",
        "Relaxe a mandíbula, agora.",
        "Quando eu disser já, você vai afundar dez vezes mais. Já.",
        "Deixe o braço direito ficar pesado como chumbo.",
        "Pare de lutar contra o sono e entregue-se.",
        "Abra os olhos, levante-se e comece o seu dia com energia.",
        "Lembre-se desta frase sempre que precisar de calma: eu estou no controle.",
        "Conte comigo, três, dois, um, e acorde totalmente desperto.",
        "Solte os ombros e mantenha a respiração lenta.",
        "A partir de agora, você escolhe a calma.",
        "Olhe para dentro e encontre a sua força.",
        "Mantenha a atenção aqui, sem se distrair.",
        "Afaste esse pensamento e volte para a respiração.",
        "Coloque a mão no peito e sinta o coração desacelerar.",
        "Diga para si mesmo, em silêncio: eu consigo.",
        "Agora, deixe a tensão sair pelos pés.",
        "Termine este exercício e guarde esta sensação com você.",
    ],
    "animado": [
        "Bom dia! Hoje é um ótimo dia para começar algo novo.",
        "Sinta a energia subindo pelos pés e chegando até o topo da cabeça.",
        "Abra os olhos, espreguice o corpo inteiro e sorria.",
        "Você acordou disposto, leve e cheio de vontade.",
        "Que tal sentir o sol entrando pela janela agora mesmo?",
        "A cada respiração, o seu corpo fica mais acordado e animado.",
        "Você tem tudo o que precisa para conquistar o seu objetivo.",
        "Levante, beba um copo de água e comece com tudo!",
        "As suas ideias estão fervilhando, prontas para sair do papel.",
        "Hoje as coisas vão dar certo, e você vai perceber isso logo cedo.",
        "Comemore por dentro, porque você chegou até aqui.",
        "O seu coração bate com alegria e com coragem.",
        "Imagine o momento em que tudo o que você planejou se realiza!",
        "Mexa os dedos das mãos e dos pés, e sinta a vida voltando ao corpo.",
        "Você é capaz de muito mais do que imagina.",
        "A preguiça vai embora, e chega uma vontade enorme de fazer.",
        "Respire fundo pelo nariz e solte com um sorriso.",
        "Que bom estar aqui, acordado e presente!",
        "Leve a alegria deste sonho bom para o resto do dia.",
        "Agora, de pé, pronto para brilhar!",
    ],
    "triste": [
        "Eu sei que hoje foi difícil, e está tudo bem sentir isso.",
        "Às vezes a saudade aperta, e a gente só precisa respirar.",
        "Pode chorar se precisar, as lágrimas também lavam por dentro.",
        "Nem todo dia é leve, e você não precisa fingir que é.",
        "Aquela perda ainda dói, e essa dor mostra o quanto foi importante.",
        "Deixe a tristeza sentar ao seu lado, sem medo dela.",
        "A chuva lá fora combina com o que você sente agora.",
        "Você fez o melhor que podia com o que sabia naquele momento.",
        "Algumas despedidas não têm palavras, só silêncio.",
        "O seu coração está cansado, e merece descanso.",
        "Lembre de alguém que já cuidou de você com carinho.",
        "Mesmo nos dias cinzentos, existe um pouco de luz escondida.",
        "Respire devagar, que esse peso vai ficando menor.",
        "Não é fraqueza sentir, é coragem.",
        "Abrace a si mesmo, como abraçaria um amigo triste.",
        "A dor de hoje não vai durar para sempre.",
        "Fique quieto um instante, e deixe a emoção passar.",
        "Você não está sozinho neste momento.",
        "Algumas coisas não voltam, mas o amor que ficou continua.",
        "Amanhã pode ser um pouco mais leve, um passo de cada vez.",
    ],
    "suave": [
        "Tudo está em paz, e você pode descansar.",
        "A brisa da tarde passa devagar pelas folhas.",
        "O seu corpo afunda na cama, macio e quentinho.",
        "Imagine um jardim silencioso, cheio de flores.",
        "Cada músculo se solta, como um laço que se desfaz.",
        "Ouça o mar ao longe, indo e voltando.",
        "A noite chega tranquila, e traz um sono gostoso.",
        "Deixe o dia ir embora, ele já passou.",
        "Uma luz dourada envolve você com carinho.",
        "Os pensamentos se acalmam, como água parada.",
        "O silêncio é confortável, e você se sente bem nele.",
        "Você está protegido, aquecido e em paz.",
        "A respiração fica lenta e profunda, sozinha.",
        "Sinta o perfume de lavanda no ar.",
        "As estrelas aparecem uma a uma no céu escuro.",
        "Nada precisa ser resolvido agora.",
        "Você merece este descanso.",
        "O corpo fica leve como uma nuvem.",
        "Um sorriso tranquilo aparece no seu rosto.",
        "Durma bem, e acorde renovado.",
    ],
    "definida": [
        "Imagine uma porta de madeira antiga, e atrás dela, um jardim secreto.",
        "Primeiro, você percebe o som. Depois, o cheiro. E por fim, a cor.",
        "Quanto mais você tenta lembrar, mais fácil fica esquecer a tensão.",
        "Será que você já percebeu como a sua mão direita está mais leve?",
        "Lá no alto da montanha, o ar é fresco e o horizonte é enorme.",
        "Você caminha pela praia, e a areia está morna sob os pés.",
        "De repente, tudo fica claro, e você entende o que precisa fazer.",
        "Uma voz antiga, dentro de você, diz que é hora de mudar.",
        "Repare: a respiração mudou, o rosto mudou, e você também.",
        "Por um lado, você quer ficar acordado; por outro, o sono chega.",
        "A floresta é escura, mas o caminho de pedras brilha à sua frente.",
        "Cada degrau que você sobe deixa você mais confiante.",
        "Lembre de uma vitória sua, pequena ou grande, e sinta o orgulho.",
        "Neste livro imaginário, a próxima página é escrita por você.",
        "Quem você vai ser daqui a um ano, se começar hoje?",
        "O rio corre, contorna as pedras, e segue sempre em frente.",
        "Atrás da nuvem escura, o sol continua brilhando.",
        "Você abre a caixa, e dentro dela está exatamente o que procurava.",
        "Do lado de fora, chove; do lado de dentro, tudo é aconchego.",
        "E então, sem perceber, você já está completamente relaxado.",
    ],
    "natural": [
        "Vamos começar com calma, ajeite o corpo do jeito mais confortável.",
        "Hoje a gente vai fazer um exercício simples de respiração.",
        "Se surgir algum barulho, tudo bem, ele faz parte do momento.",
        "Coloque o celular de lado e dê a você esses minutos.",
        "Repare na temperatura do ar entrando pelo nariz.",
        "Não existe jeito certo ou errado de fazer isto.",
        "Você pode mexer o corpo sempre que precisar.",
        "Pense em algo que deixou você feliz esta semana.",
        "Agora vamos prestar atenção nos sons da casa.",
        "A água que você bebe hoje ajuda o corpo a funcionar melhor.",
        "Quando terminar, levante devagar e espreguice.",
        "Esse é um bom momento para agradecer por alguma coisa.",
        "Às vezes, cinco minutos de pausa mudam o dia inteiro.",
        "Repare como os seus pés estão apoiados no chão.",
        "Ninguém está cobrando nada de você agora.",
        "Se a mente fugir, é só voltar, sem bronca.",
        "Vamos fazer mais três respirações e terminar.",
        "Pode abrir os olhos quando sentir que está pronto.",
        "Amanhã a gente continua de onde parou.",
        "Obrigado por estar aqui comigo hoje.",
    ],
}
GRUPO_DO_TOM = {"asmr": "asmr", "sussurro_ouvido": "ouvido", "sussurrado_devagar": "sussurro", "concentrado": "concentrado",
                "comando": "comando", "animado": "animado", "triste": "triste", "calma_suave": "suave",
                "entonacao_definida": "definida", "natural": "natural"}
FRASE_ANTIGA = "Deixe os seus olhos se fecharem devagar"


def conferir_frases():
    todas = [f for g in FRASES.values() for f in g]
    assert len(todas) == 200 and len(set(todas)) == 200, "precisa de 200 frases diferentes"
    assert all(len(g) == 20 for g in FRASES.values())
    assert not any(FRASE_ANTIGA.lower() in f.lower() for f in todas)
    assert not any(re.search(r"\bponto\b", f.lower()) for f in todas), "frase com a palavra 'ponto' confunde a conferencia"


def pedacos(texto):
    """frase a frase, sem a pontuacao final (o XTTS le 'ponto'); a pontuacao do meio vira pausa."""
    partes = [p.strip() for p in re.split(r"(?<=[.!?;:])\s+", texto) if p.strip()]
    return [re.sub(r"[.!?;:,]+$", "", p).strip() for p in partes]


def pedacos_com_virgula(texto):
    """06/12 (Ti: 'faltou a respiracao da virgula'): alem do corte nas frases, a virgula vira uma respiracao curta,
    mas so quando os dois lados tem 3 palavras ou mais (pedaco de 1-2 palavras o XTTS inventa som).
    Devolve [(texto, 'frase'|'virgula')], o tipo diz a pausa que vem DEPOIS do pedaco."""
    out = []
    for f in pedacos(texto):
        partes = [x.strip() for x in f.split(",") if x.strip()]
        juntos = []
        for x in partes:
            if juntos and (len(juntos[-1].split()) < 3 or len(x.split()) < 3):
                juntos[-1] = juntos[-1] + ", " + x
            else:
                juntos.append(x)
        for i, x in enumerate(juntos):
            out.append((x, "virgula" if i < len(juntos) - 1 else "frase"))
    # frase curta demais sozinha ("Ja.") vai junto da anterior: pedaco de 1-2 palavras o XTTS estraga
    final = []
    for x, tipo in out:
        if final and len(x.split()) < 3:
            final[-1] = (final[-1][0] + ", " + x, tipo)
        else:
            final.append((x, tipo))
    if len(final) > 1 and len(final[0][0].split()) < 3:          # curto no comeco ("Bom dia.") vai junto do seguinte
        final[1] = (final[0][0] + ", " + final[1][0], final[1][1])
        final.pop(0)
    return final


# ---------------------------------------------------------------- tratamento de som (numpy/scipy)
def _limpar(y):
    """chiado: porta espectral leve (estimativa do ruido nos quadros mais baixos) + corte acima de 7,5 kHz e abaixo de 70 Hz."""
    import scipy.signal as S
    f, t, Z = S.stft(y, SR, nperseg=1024, noverlap=768)
    mag = np.abs(Z)
    energia = mag.sum(0)
    quietos = mag[:, energia <= np.percentile(energia, 12)]
    ruido = np.median(quietos, 1, keepdims=True) if quietos.size else np.zeros((mag.shape[0], 1))
    ganho = np.clip(1 - 1.0 * ruido / (mag + 1e-9), 0.45, 1.0)     # 07/12: mais leve (porta forte deixa som metalico)
    _, y2 = S.istft(Z * ganho, SR, nperseg=1024, noverlap=768)
    sos = S.butter(4, [70, 7500], "bandpass", fs=SR, output="sos")
    return S.sosfilt(sos, y2[:y.size]).astype(np.float32)


def _sussurrar(y, mistura_voz=0.0):
    """voz -> sopro: LPC por quadro (forma da boca) excitado por ruido com a mesma energia (sem cordas vocais)."""
    import scipy.signal as S
    from scipy.linalg import solve_toeplitz
    n, h, ordem = 600, 150, 26                          # 25 ms / 6,25 ms a 24 kHz
    jan = np.hanning(n).astype(np.float32)
    out = np.zeros(y.size + n, np.float32); peso = np.zeros(y.size + n, np.float32)
    rng = np.random.default_rng(7)
    pre = np.append(y[0], y[1:] - 0.9 * y[:-1])
    for i in range(0, y.size - n, h):
        q = (pre[i:i + n] * jan).astype(np.float64)
        r = np.correlate(q, q, "full")[n - 1:n + ordem]
        if r[0] < 1e-8:
            continue
        r = r * np.exp(-0.5 * (2 * np.pi * 60 * np.arange(ordem + 1) / SR) ** 2)   # janela de atraso (estabiliza)
        r[0] *= 1.0001
        try:
            a = solve_toeplitz(r[:ordem], -r[1:ordem + 1])
        except Exception:
            continue
        A = np.concatenate([[1.0], a * 0.985 ** np.arange(1, ordem + 1)])          # alarga as bandas: filtro sempre estavel
        if not np.all(np.isfinite(A)) or np.max(np.abs(np.roots(A))) >= 0.999:
            continue
        res = S.lfilter(A, [1.0], q)
        ruido = rng.standard_normal(n).astype(np.float32)
        ruido *= np.sqrt(np.mean(res ** 2) / (np.mean(ruido ** 2) + 1e-12))
        sopro = S.lfilter([1.0], A, ruido.astype(np.float64)) * jan
        if not np.all(np.isfinite(sopro)):
            continue
        sopro = sopro.astype(np.float32)
        out[i:i + n] += sopro; peso[i:i + n] += jan ** 2
    out = out[:y.size] / np.maximum(peso[:y.size], 1e-3)
    out = S.lfilter([1.0], [1.0, -0.9], out).astype(np.float32)    # desfaz a enfase
    out = np.clip(out, -4, 4)
    out = out / (np.sqrt(np.mean(out ** 2)) + 1e-9) * np.sqrt(np.mean(y ** 2))
    sos = S.butter(2, 900, "highpass", fs=SR, output="sos")         # sussurro tem pouco grave
    out = S.sosfilt(sos, out).astype(np.float32)
    return (1 - mistura_voz) * out + mistura_voz * y


def _tom(y, semitons):
    import librosa
    return librosa.effects.pitch_shift(y, sr=SR, n_steps=semitons).astype(np.float32)


def _eq(y, tipo):
    import scipy.signal as S
    if tipo == "perto":                                  # efeito de proximidade (ASMR): grave de perto do microfone
        b, a = S.iirpeak(160, 0.7, fs=SR)
        return (y + 0.6 * S.lfilter(b, a, y)).astype(np.float32)
    if tipo == "abafado":
        return S.sosfilt(S.butter(2, 4800, "lowpass", fs=SR, output="sos"), y).astype(np.float32)
    if tipo == "macio":
        return S.sosfilt(S.butter(2, 6200, "lowpass", fs=SR, output="sos"), y).astype(np.float32)
    return y


def _compressor(y, limiar_db=-24, razao=3.0):
    env = np.sqrt(np.convolve(y ** 2, np.ones(480) / 480, "same") + 1e-12)
    db = 20 * np.log10(env)
    ganho_db = np.where(db > limiar_db, (limiar_db - db) * (1 - 1 / razao), 0.0)
    return (y * 10 ** (ganho_db / 20)).astype(np.float32)


def _limitar(y, teto=0.9):
    """limitador suave: picos acima de ~0,7 sao arredondados (nada estoura)."""
    return (np.tanh(y / teto) * teto).astype(np.float32)


def _nivel(y, rms_db):
    rms = np.sqrt(np.mean(y[np.abs(y) > 1e-4] ** 2)) if np.any(np.abs(y) > 1e-4) else 1e-9
    y = y * (10 ** (rms_db / 20) / rms)
    pico = np.abs(y).max()
    y = (y / pico * 0.92 if pico > 0.92 else y).astype(np.float32)
    return _limitar(y)


def _suavizar_bordas(w, ms=18):
    k = min(int(SR * ms / 1000), w.size // 4)
    if k > 1:
        w = w.copy(); r = np.linspace(0, 1, k, dtype=np.float32)
        w[:k] *= r; w[-k:] *= r[::-1]
    return w


def _pausa_natural(seg, rng):
    """rodada 2: "pausa foi muito artificial" -> a pausa varia (+-20%) e tem um fundo de sala bem baixo (-62 dB), nao silencio digital."""
    n = int(seg * rng.uniform(0.8, 1.2) * SR)
    ar = rng.standard_normal(n).astype(np.float32)
    ar = np.convolve(ar, np.ones(24) / 24, "same")              # ruido grave e macio, como o ar do quarto
    ar = ar / (np.sqrt(np.mean(ar ** 2)) + 1e-9) * 10 ** (-62 / 20)
    return ar.astype(np.float32)


def _corte_no_fim(w):
    """Ti: 'corte abrupto em suave/peito'. Mede o ultimo trecho COM fala (o XTTS poe silencio depois): se a fala
    acaba ainda forte (sem ir sumindo), a palavra foi cortada. Devolve a forca do ultimo quadro de fala / fala tipica."""
    q = int(0.01 * SR)
    m = w.size // q
    if m < 20:
        return 0.0
    rms = np.sqrt(np.mean(w[:m * q].reshape(m, q) ** 2, 1))
    voz = rms > 0.1 * rms.max()
    if not voz.any():
        return 0.0
    ult = int(np.where(voz)[0][-1])
    tipico = float(np.median(rms[voz])) + 1e-9
    return float(np.mean(rms[max(0, ult - 1):ult + 1]) / tipico)


def escutar(modelo, caminho):
    segs, _ = modelo.transcribe(caminho, language="pt", beam_size=1, vad_filter=False)
    segs = list(segs)
    texto = " ".join(x.text for x in segs).strip()
    conf = float(np.mean([x.avg_logprob for x in segs])) if segs else -3.0
    return texto, conf


def falar_pedaco(tts, A, texto, voz, vel, temp, tmp):
    """06/12: gera ate 3 versoes do pedaco e fica com a melhor pela escuta. A palavra que robotiza ou duplica
    ('leve', 'suave', 'luz verde', 'seguro', 'afunda', 'devagar') faz a escuta errar, sobrar palavra ou perder confianca."""
    import soundfile as sf
    melhor = None
    for k, dt in enumerate((0.0, -0.06, 0.05)):
        w = np.asarray(tts.tts(text=texto, speaker=voz, language="pt", speed=vel, temperature=max(0.3, temp + dt),
                               repetition_penalty=5.0, top_p=0.85), np.float32)
        sf.write(tmp, w / (np.abs(w).max() + 1e-9) * 0.89, SR)
        ouviu, conf = escutar(A.whisper(), tmp)
        rec = A.recall_palavras(texto, ouviu)
        sobra = max(0.0, A.excesso_palavras(texto, ouviu))
        corte = _corte_no_fim(w)
        ponto = bool(re.search(r"\bponto\b", ouviu.lower()))
        nota = 3 * rec - 2 * sobra + conf - (0.6 if corte > 0.6 else 0) - (2 if ponto else 0)
        if melhor is None or nota > melhor["nota"]:
            melhor = dict(nota=nota, w=w, ouviu=ouviu, rec=rec, sobra=sobra, conf=conf, corte=corte, ponto=ponto, versoes=k + 1)
        if rec >= 0.99 and sobra <= 0.0 and conf > -0.35 and corte <= 0.6 and not ponto:
            break
    return melhor


def tratar(y, trat, genero):
    """devolve (audio mono ou estereo (n,2)).
    07/12 (doug ouviu a rodada 4 de 30/11): o sussurro feito por LPC deixou o ASMR "abafado metalico, horrivel"; a mudanca
    de tom (pitch) deixou o comando "duplicado", o animado "alienigena" e o triste "robotizado e abafado". Entao NADA de
    sussurro sintetico nem de mudanca de tom: o tom vem da fala (velocidade, temperatura, pausa e a frase certa) e daqui
    so sai volume, equalizacao leve e posicao no fone."""
    y = _limpar(y)
    if trat == "asmr":                                   # voz suave bem perto do microfone (grave de proximidade, baixinha)
        return _nivel(_compressor(_eq(y, "perto"), -30, 2.0), -25)
    if trat == "sussurro":                               # devagar e pausado, baixinho e macio
        return _nivel(_eq(y, "macio"), -25)
    if trat == "ouvido":                                 # perto de um ouvido: mais forte na esquerda, um pouco na direita
        s = _nivel(_eq(y, "perto"), -24)
        atraso = int(0.0006 * SR)
        dir_ = np.concatenate([np.zeros(atraso, np.float32), s])[:s.size] * 0.35
        return np.stack([s, dir_], 1)
    if trat == "comando":
        return _nivel(_compressor(y, -22, 2.0), -18)
    if trat == "animado":
        return _nivel(y, -18)
    if trat == "triste":
        return _nivel(_eq(y, "macio"), -22)
    if trat == "suave":
        return _nivel(_eq(y, "macio"), -22)
    return _nivel(y, -20)                                # limpo: concentrado (aprovado), entonacao definida, natural


def main():
    conferir_frases()
    import torch, soundfile as sf
    from TTS.api import TTS
    import aud_base as A
    livre = torch.cuda.mem_get_info()[0] / 2 ** 30 if torch.cuda.is_available() else 0
    dev = "cuda" if livre >= 3.0 and not os.environ.get("RODADA4_CPU") else "cpu"
    limite = int(os.environ.get("RODADA4_LIMITE", "0"))          # teste: so os primeiros N audios
    print("aparelho:", dev, "memoria livre na placa", round(livre, 1), "GB", flush=True)
    tts = TTS(model_path=MODELO, config_path=os.path.join(MODELO, "config.json")).to(dev)
    itens_arq = os.path.join(SAIDA, "itens.json")
    itens = json.load(open(itens_arq, encoding="utf-8")) if os.path.exists(itens_arq) else []
    feitos = {i["arquivo"] for i in itens}
    n = 0
    for iv, (voz, genero) in enumerate(VOZES):
        for it_, (tom, rotulo, vel, temp, pausa, trat) in enumerate(TONS):
            n += 1
            if limite and n > limite:
                break
            arq = f"voz4_{n:03d}.wav"
            if arq in feitos:
                continue
            frase = FRASES[GRUPO_DO_TOM[tom]][iv]           # voz i fala a frase i do grupo do tom: nenhuma se repete
            t_voz = temp - (0.05 if genero == "masculina" else 0.0)   # rodada 2: masculinas com toque robotico
            rng_pausa = np.random.default_rng(n)
            tmp = os.path.join(SAIDA, "_conferir.wav")
            pecas, versoes, detalhes = [], 0, []
            for p, tipo in pedacos_com_virgula(frase):
                m = falar_pedaco(tts, A, p, voz, vel, t_voz, tmp)
                versoes += m["versoes"]
                detalhes.append(dict(pedaco=p, ouviu=m["ouviu"], palavras=round(m["rec"], 3), sobra=round(m["sobra"], 3),
                                     confianca=round(m["conf"], 3), corte_fim=round(m["corte"], 2), versoes=m["versoes"]))
                pecas.append(_suavizar_bordas(m["w"]))
                pecas.append(_pausa_natural(pausa if tipo == "frase" else min(0.32, 0.12 + 0.25 * pausa), rng_pausa))
            cru = np.concatenate(pecas[:-1])
            cru = cru / (np.abs(cru).max() + 1e-9) * 0.89
            sf.write(tmp, cru, SR)                           # a conferencia escuta a fala inteira antes do sussurro
            ouviu = A.transcrever(tmp, "pt")
            melhor = dict(recall=round(A.recall_palavras(frase, ouviu), 3), ponto=bool(re.search(r"\bponto\b", ouviu.lower())),
                          ouviu=ouviu, tentativas=versoes, audio=cru, detalhes=detalhes)
            final = tratar(melhor["audio"], trat, genero)
            sf.write(os.path.join(SAIDA, arq), final, SR)
            itens.append({"n": n, "voz": voz, "genero": genero, "tom": tom, "tom_nome": rotulo, "velocidade": vel,
                          "temperatura": round(t_voz, 2), "pausa_s": pausa, "tratamento": trat, "frase": frase, "arquivo": arq,
                          "leitor_ouviu": melhor["ouviu"], "palavras_ok": melhor["recall"], "falou_ponto": melhor["ponto"],
                          "tentativas": melhor["tentativas"], "pedacos": melhor["detalhes"], "duracao_s": round(sf.info(os.path.join(SAIDA, arq)).duration, 1)})
            json.dump(itens, open(itens_arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print(n, voz, tom, "palavras", melhor["recall"], "ponto", melhor["ponto"], flush=True)
    try:
        os.remove(os.path.join(SAIDA, "_conferir.wav"))
    except OSError:
        pass
    import pagina_rodada4
    pagina_rodada4.pagina(itens)
    open(os.path.join(SAIDA, "FIM.txt"), "w").write(time.strftime("%Y-%m-%d %H:%M"))
    print("FIM", len(itens), flush=True)


if __name__ == "__main__":
    if "--conferir" in sys.argv:
        conferir_frases(); print("200 frases diferentes: ok"); print(pedacos_com_virgula(FRASES["definida"][0]))
    else:
        main()
