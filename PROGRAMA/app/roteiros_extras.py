# -*- coding: utf-8 -*-
"""
roteiros_extras.py - ROTEIROS NOVOS (15/11), escritos do zero para o HIPNO-LAB.

Pedido do doug: estudar as inducoes do YouTube (chakras, limpeza, resolver
problemas, desenvolver habilidades) e fazer as nossas "so que melhores". Nenhuma
frase aqui e copiada: os textos usam as TECNICAS classicas de linguagem hipnotica
(as mesmas que aparecem nesses videos):
  - acompanhar e conduzir: descrever o que a pessoa ja sente e depois sugerir;
  - linguagem permissiva ("voce pode", "talvez", "no seu tempo");
  - pressuposicoes e ligacoes ("enquanto", "a cada", "quanto mais... mais");
  - comandos embutidos marcados com {chaves} (a voz fala mais devagar e grave);
  - fracionamento e contagens; visualizacao com cor, calor e movimento;
  - ancora e projecao no futuro; retorno seguro.
Evita palavras que atrapalham o transe ("nao", "tente", nomear o problema varias
vezes) e palavras que a voz pronuncia mal (ver o dicionario de pronuncia).
Marcas: "..." pausa 1,2 s; [pausa N] N segundos; {trecho} comando embutido.
"""
from chakras import CHAKRAS

RESP = "Coerencia 5-5"


def _f(texto, segundos=9.0, pausa=2.0, respiracao="off", **extra):
    d = dict(texto=texto, segundos=float(segundos), pausa=float(pausa), respiracao=respiracao,
             chakra="", cor="", freq=0.0, mantra="", canto=0)
    d.update(extra)
    return d


# ------------------------------------------------------------ abertura comum
def _entrada(curta=False):
    r = [
        _f("Encontre uma posição confortável... e permita que o corpo seja todo apoiado.", 9, 2),
        _f("Você pode deixar os olhos se fecharem agora... ou quando sentir que é a hora.", 8, 3),
        _f("Enquanto você ouve a minha voz... a respiração começa a ficar mais lenta... sozinha.", 9, 3, RESP),
        _f("Inspire devagar pelo nariz... [pausa 2] e solte pela boca... como um suspiro longo.", 11, 3, RESP),
        _f("E a cada vez que o ar sai... {o corpo pesa um pouco mais}.", 8, 3, RESP),
    ]
    if not curta:
        r += [
            _f("Talvez você perceba o peso das mãos... a temperatura do ar... os sons ao redor.", 9, 3),
            _f("Tudo o que você ouve... pode ajudar você a ir mais fundo.", 7, 3),
            _f("Os ombros descem... o rosto se solta... e a testa fica lisa... macia.", 9, 3),
            _f("Daqui a pouco eu vou contar de cinco até um... e a cada número você desce mais.", 9, 2),
            _f("Cinco... [pausa 2] quatro... mais pesado... [pausa 2] três...", 10, 2),
            _f("Dois... [pausa 2] um... [pausa 2] {profundamente em paz}.", 9, 5),
        ]
    return r


def _retorno():
    return [
        _f("Daqui a pouco eu vou contar de um a cinco... e você volta trazendo tudo o que recebeu.", 9, 3),
        _f("Um... [pausa 1.5] a respiração fica mais ampla... dois... [pausa 1.5] você sente o corpo.", 10, 2),
        _f("Três... [pausa 1.5] mexa as mãos e os pés... quatro... [pausa 1.5] um sorriso por dentro.", 10, 2),
        _f("Cinco... abra os olhos... desperto, leve... e muito bem.", 7, 3),
    ]


# ------------------------------------------------------------ 1. limpeza e abertura dos chakras
_LOCAL = {
    "Raiz (Muladhara)": ("na base da coluna", "vermelha", "como raízes descendo para dentro da terra"),
    "Sacro (Svadhisthana)": ("um pouco abaixo do umbigo", "laranja", "como água morna que volta a correr"),
    "Plexo Solar (Manipura)": ("no centro do abdômen, acima do umbigo", "amarela", "como um pequeno sol acendendo"),
    "Cardiaco (Anahata)": ("no centro do peito", "verde", "como uma flor que se abre de manhã"),
    "Laringeo (Vishuddha)": ("na garganta", "azul clara", "como o céu depois da chuva"),
    "Frontal / 3o Olho (Ajna)": ("entre as sobrancelhas", "índigo", "como um lago escuro e calmo, refletindo a lua"),
    "Coronario (Sahasrara)": ("no alto da cabeça", "violeta", "como uma coroa de luz que se abre para cima"),
}


def roteiro_chakras_limpeza(com_mantra=True, repeticoes=3):
    """Limpeza e abertura dos 7 chakras. Revisao 15/11 (pesquisa nos videos de
    meditacao guiada): mais tempo em cada centro (5 frases), mais linguagem
    permissiva ("voce pode", "talvez") e ligacoes ("a medida que", "enquanto"),
    a luz branca que desce do alto da cabeca e muito silencio entre as falas."""
    r = _entrada()
    r += [
        _f("Agora imagine uma luz branca... clara e serena... alguns palmos acima da sua cabeça.", 9, 4),
        _f("À medida que você respira... ela começa a descer... devagar... e vai passar por cada centro de energia.", 11, 4),
    ]
    for c in CHAKRAS:
        onde, cor, imagem = _LOCAL[c["nome"]]
        base = dict(chakra=c["nome"], cor=c["cor"], freq=c["freq"])
        r += [
            _f(f"Leve a atenção {onde}... [pausa 1.5] e talvez você perceba ali uma esfera de luz {cor}.", 10, 5, RESP, **base),
            _f("Você pode respirar para dentro dela... e a cada vez que o ar entra... a cor fica mais viva.", 10, 5, RESP, **base),
            _f("Se houver alguma sombra... algum peso antigo... a luz branca envolve... e dissolve... com suavidade.", 11, 6, RESP, **base),
            _f(f"E enquanto ela se limpa... a esfera começa a girar... livre... {imagem}.", 10, 5, RESP, **base),
            _f(c["frase"].replace(". ", "... ") + " [pausa 2]", 9, 4, RESP, mantra=c["mantra"] if com_mantra else "",
               canto=int(repeticoes) if com_mantra else 0, **base),
        ]
    r += [
        _f("Agora as sete luzes brilham juntas... como um fio de luz... da base da coluna até o alto da cabeça.", 11, 4, RESP),
        _f("Sinta esse eixo... firme embaixo... aberto em cima... e você no meio... inteiro.", 10, 4, RESP),
        _f("Para terminar... imagine raízes saindo dos seus pés... e {fique bem firme na terra}.", 10, 4),
        _f("Tudo o que foi limpo hoje... continua limpo... e o que foi aberto... continua em equilíbrio.", 10, 4),
    ]
    return r + _retorno()


# ------------------------------------------------------------ 2. resolver um problema / encontrar solucoes
def roteiro_solucoes(situacao=""):
    sit = (situacao or "aquilo que você quer resolver").strip().rstrip(".")
    r = _entrada()
    r += [
        _f("Agora imagine um corredor tranquilo... com uma porta no fim... e atrás dela... a sala das soluções.", 11, 3),
        _f("A cada passo no corredor... a mente fica mais clara... mais calma... mais curiosa.", 9, 3),
        _f("Você abre a porta... e entra numa sala clara... com uma poltrona confortável e uma grande tela.", 10, 4),
        _f(f"Sente-se... e deixe aparecer na tela... {sit}... como um filme... pequeno e distante.", 11, 5),
        _f("Daqui da poltrona... você observa com calma... como quem assiste à história de outra pessoa.", 10, 4),
        _f("Talvez você perceba detalhes que antes passavam... uma saída... uma pessoa... um caminho.", 10, 5),
        _f("Agora imagine que entra na sala alguém muito sábio... que gosta de você... e conhece você bem.", 10, 4),
        _f("Pergunte em silêncio... o que eu preciso saber agora? [pausa 6]", 8, 6),
        _f("A resposta pode vir como uma imagem... uma palavra... uma sensação... ou só depois... num momento simples do dia.", 12, 6),
        _f("Seja qual for... {receba com tranquilidade}... a sua mente continua trabalhando nisso... enquanto você descansa.", 11, 5),
        _f("Agora a imagem na tela muda... e mostra você... algum tempo depois... com isso já resolvido.", 10, 4),
        _f("Perceba como você está... a postura... o rosto... o que você sente por dentro.", 9, 5),
        _f("Leve essa sensação com você... ela sabe o caminho... {um passo de cada vez}.", 9, 4),
        _f("Agradeça ao sábio... levante da poltrona... e volte pelo corredor... trazendo o que é seu.", 10, 3),
    ]
    return r + _retorno()


# ------------------------------------------------------------ 3. intuicao e habilidades sutis
def roteiro_intuicao():
    r = _entrada()
    r += [
        _f("Leve a atenção para o espaço entre as sobrancelhas... e imagine ali uma luz índigo... suave.", 10, 3,
           RESP, chakra=CHAKRAS[5]["nome"], cor=CHAKRAS[5]["cor"], freq=CHAKRAS[5]["freq"]),
        _f("A cada respiração... essa luz fica mais calma... e a mente fica quieta... como água parada.", 10, 4, RESP),
        _f("Na água parada... tudo se reflete com clareza... e você {percebe com mais nitidez}.", 9, 4),
        _f("Imagine que você caminha até uma biblioteca antiga... silenciosa... iluminada por velas.", 10, 3),
        _f("Nela estão guardadas as coisas que você já sabe... e ainda vai descobrir.", 9, 4),
        _f("Deixe a mão escolher um livro... sem pensar... e abra numa página qualquer.", 9, 5),
        _f("O que aparece pode ser uma cor... uma imagem... uma palavra... apenas observe. [pausa 6]", 10, 6),
        _f("Essa é a voz da sua intuição... pequena... gentil... e cada vez mais fácil de ouvir.", 9, 4),
        _f("A partir de agora... você percebe os pequenos sinais... os encontros... as coincidências que fazem sentido.", 11, 4),
        _f("E quando precisar decidir... você respira fundo... {escuta por dentro}... e sabe.", 9, 4),
        _f("Os seus sonhos ficam mais claros... e você lembra deles com facilidade ao acordar.", 9, 4),
        _f("Guarde o livro com carinho... [pausa 1] ele fica aqui... sempre que quiser voltar.", 8, 3),
    ]
    return r + _retorno()


# ------------------------------------------------------------ 4. desenvolver uma capacidade
def roteiro_capacidade(capacidade=""):
    cap = (capacidade or "a habilidade que você quer desenvolver").strip().rstrip(".")
    r = _entrada()
    r += [
        _f(f"Agora pense em {cap}... e imagine uma versão sua que já domina isso... com naturalidade.", 11, 4),
        _f("Observe essa pessoa... como respira... como se move... o olhar... a tranquilidade.", 9, 4),
        _f("Agora flutue devagar para dentro dela... e veja pelos olhos dela... sinta pelo corpo dela.", 10, 5),
        _f("Perceba como é fácil... como cada gesto já sabe o que fazer... {o corpo aprende agora}.", 10, 5),
        _f("Enquanto você descansa... a mente ensaia... repete... e grava... muito mais rápido do que você imagina.", 11, 5),
        _f("Cada vez que você praticar... vai lembrar desta sensação... e ela volta inteira.", 9, 4),
        _f("Junte de leve o polegar e o indicador... [pausa 1] e guarde aqui esta capacidade.", 8, 4),
        _f("Solte os dedos... e saiba que ela fica com você... crescendo um pouco a cada dia.", 9, 4),
    ]
    return r + _retorno()


TEMAS_NOVOS = {
    "chakras_limpeza": dict(icone="🕉", nome="Limpeza e abertura dos chakras", frases=[
        "A cada respiração... a energia corre mais livre... da base da coluna até o alto da cabeça.",
        "O que ficou pesado... se dissolve na luz... e você fica leve... limpo... inteiro.",
        "Cada centro de energia encontra o seu ritmo... e todos juntos... vibram em harmonia."]),
    "solucoes": dict(icone="🧭", nome="Resolver problemas e encontrar soluções", frases=[
        "A sua mente profunda conhece caminhos que a mente consciente ainda está descobrindo.",
        "Enquanto você descansa... as peças se encaixam... e a solução aparece no momento certo.",
        "Você olha para os desafios com calma... de um lugar mais alto... e enxerga as saídas."]),
    "intuicao": dict(icone="👁", nome="Intuição e percepção sutil", frases=[
        "A sua intuição fala baixinho... e você aprende a ouvir... cada vez com mais clareza.",
        "Você percebe os pequenos sinais... e confia no que sente por dentro.",
        "A mente quieta enxerga longe... como um lago calmo refletindo o céu inteiro."]),
    "capacidades": dict(icone="⚡", nome="Desenvolver capacidades", frases=[
        "O seu cérebro aprende enquanto você descansa... e cada treino rende mais.",
        "Você já tem dentro de si tudo o que precisa para crescer... e isso desperta agora.",
        "Cada pequeno avanço vira confiança... e a confiança abre o próximo passo."]),
}

ROTEIROS_COMPLETOS = {
    "chakras_limpeza": ("Limpeza e abertura dos 7 chakras", lambda obj="": roteiro_chakras_limpeza()),
    "solucoes": ("Sala das soluções", lambda obj="": roteiro_solucoes(obj)),
    "intuicao": ("Biblioteca da intuição", lambda obj="": roteiro_intuicao()),
    "capacidades": ("Ensaio da nova capacidade", lambda obj="": roteiro_capacidade(obj)),
}


if __name__ == "__main__":
    for k, (nome, f) in ROTEIROS_COMPLETOS.items():
        r = f("falar em público com calma")
        print(nome, len(r), "frases")
