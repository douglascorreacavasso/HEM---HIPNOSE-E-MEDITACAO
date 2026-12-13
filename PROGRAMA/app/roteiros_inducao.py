# -*- coding: utf-8 -*-
"""
roteiros_inducao.py - Roteiro de FALA DE INDUCAO pronto (auto-hipnose classica).

Estrutura (a mesma usada em auto-hipnose de relaxamento):
  1. preparacao e fechar os olhos
  2. respiracao lenta
  3. relaxamento progressivo (da cabeca aos pes)
  4. aprofundamento: escada de 10 degraus (contagem regressiva)
  5. lugar seguro
  6. sugestoes (montadas a partir do OBJETIVO da sessao)
  7. ancora (polegar + indicador)
  8. final: DESPERTAR contando de 1 a 5  -- ou --  deixar adormecer (sessao de sono)

Marcas de pausa no texto: "..." = 1,2 s ; [pausa N] = N segundos.
Cada frase vira uma linha da lista de frases do editor (limite 40).
"""

RESP = "4-7-8 (relaxar)"


def _f(texto, segundos=8.0, pausa=2.0, respiracao="off"):
    return dict(texto=texto, segundos=float(segundos), pausa=float(pausa),
                respiracao=respiracao)


TEMAS = {
    "livre": dict(icone="✨", nome="Livre (só o seu objetivo)", frases=[
        "Tudo o que é bom para você... se fortalece agora... dentro de você.",
        "A cada dia... você confia mais em si... e age com clareza."]),
    "relaxamento": dict(icone="🌊", nome="Relaxamento profundo", frases=[
        "Cada músculo do seu corpo sabe descansar... e descansa agora.",
        "As preocupações ficam lá fora... pequenas... distantes... sem força.",
        "Você merece esta paz... e ela fica com você o dia inteiro."]),
    "sono": dict(icone="😴", nome="Sono reparador", frases=[
        "O seu corpo fica pesado... afundando no colchão... confortável.",
        "Os pensamentos ficam lentos... como nuvens passando devagar.",
        "Esta noite você dorme fundo... e acorda descansado e leve."]),
    "confianca": dict(icone="🦁", nome="Confiança e coragem", frases=[
        "Você se levanta por dentro... a coluna firme... o olhar tranquilo.",
        "Você fala com calma e segurança... e as pessoas ouvem.",
        "Os desafios viram degraus... e você sobe cada um com força."]),
    "foco": dict(icone="🎯", nome="Foco e estudo", frases=[
        "A sua mente fica clara... como água parada... e cada ideia se encaixa.",
        "Quando você começa uma tarefa... a atenção fica nela... sem esforço.",
        "Você aprende rápido... guarda o que importa... e lembra na hora certa."]),
    "calma": dict(icone="🍃", nome="Calma diante da ansiedade", frases=[
        "Quando a ansiedade chegar... você respira fundo... e ela perde a força.",
        "O seu corpo aprende a voltar para a calma... sozinho... cada vez mais rápido.",
        "Você está seguro agora... neste momento... e isso basta."]),
    "autoestima": dict(icone="💖", nome="Autoestima", frases=[
        "Você se olha com carinho... como olharia alguém que ama.",
        "As suas qualidades ficam mais visíveis... para você e para os outros.",
        "Você é suficiente... exatamente como é... e continua crescendo."]),
    "prosperidade": dict(icone="💰", nome="Prosperidade (O Segredo)", frases=[
        "Você sente gratidão pelo que já tem... e a gratidão abre portas.",
        "Você enxerga oportunidades... e age nelas com coragem.",
        "A abundância flui para você... de formas simples... todos os dias."]),
    "criatividade": dict(icone="🎨", nome="Criatividade", frases=[
        "As ideias chegam soltas... coloridas... e você deixa elas virem.",
        "A sua mente brinca... combina... e cria coisas novas.",
        "Quando você cria... o tempo passa leve... e o resultado surpreende."]),
    "habitos": dict(icone="🌱", nome="Novos hábitos", frases=[
        "Cada pequena escolha boa... fica mais fácil... e mais natural.",
        "O hábito antigo perde o brilho... e o novo ganha força.",
        "Você se orgulha de cada passo... e segue em frente."]),
}

APROFUNDAMENTOS = {
    "escada": "Escada de 10 degraus",
    "elevador": "Elevador descendo",
    "praia": "Caminhada na praia",
}


def _sugestoes(objetivo, tema="livre"):
    obj = (objetivo or "").strip().rstrip(".")
    r = [_f("Agora a sua mente está aberta... receptiva... e cada palavra entra fundo.", 9, 3)]
    if obj:
        r += [_f(f"Escute com o coração... {obj}.", 8, 4),
              _f(f"Isto já é verdade dentro de você... {obj}.", 8, 4),
              _f("Sinta como é viver isso agora... veja... ouça... sinta no corpo.", 10, 6)]
    for fr in TEMAS.get(tema, TEMAS["livre"])["frases"]:
        r.append(_f(fr, 9, 4))
    if obj:
        r.append(_f(f"A cada dia... de um jeito natural... {obj}.", 8, 4))
    return r


def _aprofundar(tipo):
    if tipo == "elevador":
        return [
            _f("Imagine um elevador macio e iluminado... você entra... e as portas se fecham.", 10, 3),
            _f("Ele desce devagar... e a cada andar você relaxa o dobro.", 7, 2),
            _f("Andar cinco... [pausa 1.5] quatro... [pausa 1.5] três... mais fundo.", 9, 2),
            _f("Dois... [pausa 1.5] um... [pausa 1.5] as portas se abrem... e você está completamente em paz.", 10, 4),
        ]
    if tipo == "praia":
        return [
            _f("Você está numa praia tranquila... a areia morna sob os pés.", 8, 3),
            _f("Cada onda que chega... leva um pouco da tensão embora.", 7, 4),
            _f("Você conta dez passos na areia... e a cada passo fica mais leve.", 8, 2),
            _f("Dez... nove... oito... sete... seis... [pausa 1] cinco... quatro... três... dois... um.", 14, 4),
        ]
    return [
        _f("Agora imagine uma escada à sua frente... com dez degraus... descendo para um lugar de calma.", 10, 3),
        _f("A cada degrau... você vai duas vezes mais fundo.", 6, 2),
        _f("Dez... [pausa 1.5] nove... [pausa 1.5] oito... cada vez mais leve.", 9, 2),
        _f("Sete... [pausa 1.5] seis... [pausa 1.5] cinco... mais fundo... e mais fundo.", 9, 2),
        _f("Quatro... [pausa 1.5] três... [pausa 1.5] dois...", 8, 2),
        _f("Um... [pausa 2] profundamente relaxado.", 6, 4),
    ]


def roteiro_inducao(objetivo="", final="despertar", tema="livre", aprofundamento="escada"):
    """Lista de frases (dicts) da inducao. final: 'despertar' ou 'dormir'."""
    r = [
        # 1. preparacao
        _f("Encontre uma posição confortável... e deixe o corpo ser apoiado.", 8, 2),
        _f("Quando estiver pronto... deixe os seus olhos se fecharem... devagar.", 7, 3),
        # 2. respiracao
        _f("Inspire profundamente pelo nariz... [pausa 2] segure um instante... [pausa 2] e solte devagar pela boca.", 12, 3, RESP),
        _f("Mais uma vez... inspire... [pausa 2] e solte... deixando ir embora toda a tensão.", 10, 3, RESP),
        _f("E agora deixe a respiração seguir sozinha... lenta... tranquila.", 8, 4),
        # 3. relaxamento progressivo
        _f("Sinta a sua testa relaxar... os olhos ficam pesados... e soltos.", 8, 3),
        _f("A mandíbula se solta... a língua descansa... o rosto inteiro fica em paz.", 9, 3),
        _f("Os ombros caem... pesados... como se alguém tirasse um peso deles.", 8, 3),
        _f("Os braços relaxam... até as pontas dos dedos... quentes e pesados.", 8, 3),
        _f("O peito se abre... a barriga se solta... a cada respiração.", 8, 3),
        _f("As pernas relaxam... os joelhos... as panturrilhas... até a sola dos pés.", 9, 4),
    ]
    r += _aprofundar(aprofundamento)
    r += [
        # 5. lugar seguro
        _f("Você chega a um lugar seguro... só seu... onde tudo está bem.", 8, 4),
        _f("Perceba as cores... os sons... a temperatura... e fique aqui um momento.", 9, 8),
    ]
    # 6. sugestoes
    r += _sugestoes(objetivo, tema)
    # 7. ancora
    r += [
        _f("Agora junte, de leve, o polegar e o indicador.", 6, 2),
        _f("Sempre que fizer este gesto... esta calma... e esta força... voltam para você.", 9, 4),
        _f("Solte os dedos... e guarde tudo isso dentro de você.", 6, 4),
    ]
    # 8. final
    if final == "dormir":
        r += [
            _f("Agora você pode deixar tudo ir... e afundar num sono profundo... e reparador.", 10, 6),
            _f("Durma tranquilo... e tudo o que recebeu hoje... continua trabalhando por você.", 10, 10),
        ]
    else:
        r += [
            _f("Daqui a pouco eu vou contar de um a cinco... e você volta desperto e bem-disposto.", 9, 3),
            _f("Um... [pausa 1.5] voltando devagar... dois... [pausa 1.5] sentindo o corpo.", 9, 2),
            _f("Três... [pausa 1.5] mexa os dedos das mãos e dos pés... quatro... respire fundo.", 9, 2),
            _f("Cinco... abra os olhos... totalmente desperto... e muito bem.", 7, 3),
        ]
    return r


# revisao 15/11: temas e roteiros completos novos (chakras: limpeza e abertura, solucoes,
# intuicao, capacidades) - escritos do zero em roteiros_extras.py
import roteiros_extras as _RX
TEMAS.update(_RX.TEMAS_NOVOS)
_roteiro_classico = roteiro_inducao


def roteiro_inducao(objetivo="", final="despertar", tema="livre", aprofundamento="escada"):
    """Tema com roteiro proprio usa o roteiro completo; os outros, a inducao classica."""
    if tema in _RX.ROTEIROS_COMPLETOS:
        r = _RX.ROTEIROS_COMPLETOS[tema][1](objetivo)
        if final == "dormir":   # troca o retorno (ultimas 4 frases) por adormecer
            r = r[:-4] + [_f("Agora você pode deixar tudo ir... e afundar num sono profundo... e reparador.", 10, 6),
                          _f("Durma tranquilo... e tudo o que recebeu hoje... continua trabalhando por você.", 10, 10)]
        return r
    return _roteiro_classico(objetivo, final, tema, aprofundamento)


if __name__ == "__main__":
    for i, fr in enumerate(roteiro_inducao("eu sou calmo e confiante"), 1):
        print(f"{i:2d}. {fr['texto']}")
    print("total frases:", len(roteiro_inducao("x")), "/ dormir:", len(roteiro_inducao("x", "dormir")))
