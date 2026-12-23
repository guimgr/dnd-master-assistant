# Motor de regras

`backend/app/rules_engine/` é Python puro: recebe a ficha e o catálogo de registros do livro e devolve um `Calculo`. Não conhece banco, API nem IA. As páginas sem livro indicado são do Livro do Jogador.

| Arquivo | Papel |
|---|---|
| `ficha.py` | `calcular(ficha, catalogo, exaustao)`: junta tudo e devolve os números da ficha |
| `montagem.py` | percorre classe, subclasse, espécie, antecedente e talentos; abre as vagas de escolha e confere cada uma |
| `efeitos.py` | uma função por característica automatizada, ligada ao nome do registro |
| `magias.py` | truques, magias preparadas, livro do Mago, pacto e magias dadas por características |
| `combate.py` | CA e ataques |
| `equipamento.py` | pacotes iniciais, peso e custo |
| `itens_magicos.py` | bônus fixos de itens mágicos e sintonização |
| `loja.py` | ofertas, categorias, preços e valor de venda |
| `dinheiro.py` | pagar e receber em moedas, com troco |
| `batalha.py` | combate por turnos, evento a evento |
| `tatica.py` | o que lembrar no turno: condições, Concentração, aliado morrendo e tipos de dano (D-42) |
| `encontro.py` | provisão de XP e dificuldade |
| `sorteio.py` | jogadas e tabelas de sorteio |
| `tesouro.py` | tesouro individual e de covil, raridade (Livro do Mestre, p. 120, 217, 218 e 326) |
| `lealdade.py` | lealdade de PNJ (p. 97) |
| `improviso.py` | CDs típicas e dano improvisado (p. 29-31) |
| `renome.py` | benefícios do renome (Livro do Mestre, p. 101) |
| `estado.py` | dano, cura, morte e descansos |
| `catalogo.py` | acesso aos registros por chave e por nome |

## Conceitos

- **Resultado:** um valor e as parcelas que o formam, cada uma com nome e página. É o que a tela mostra ao clicar no número.
- **Escolha:** uma vaga aberta por uma regra (`classe.pericias`, `especie.linhagem`), com quantidade, opções e motivo das indisponíveis. A pessoa pode gravar algo inválido; a escolha volta com `problemas`, e o valor não entra na conta.
- **Pendência:** o que falta escolher. A ficha funciona incompleta.
- **Situação da característica:** `calculado` (está nos números), `parcial` (parte está) ou `texto` (só para leitura).

## O que é calculado

| Regra | Página |
|---|---|
| Atributos: conjunto padrão, compra de pontos, 4d6 | 38 |
| Aumentos do antecedente | página do antecedente |
| Modificadores, bônus de proficiência, perícias e salvaguardas | 10 e 13 |
| Percepção Passiva | 372 |
| Pontos de Vida, valor fixo ou jogado, mínimo de 1 por nível | 40 e 42 |
| CA com armadura, escudo e defesa sem armadura | 40 e classes |
| Ataques e dano, propriedades e maestrias que mudam números | 40 e tabelas de armas |
| Espaços de magia e pacto | tabelas das classes |
| CD de magia e ataque mágico | 40 |
| Dano, dano maciço, salvaguardas contra a morte, PV temporários | 28-29 |
| Multiclasse: pré-requisitos, proficiências, espaços de magia | 44-45 e página de cada classe |
| Descanso Curto e Longo | 365-366 |
| Exaustão | 368 |

Com cada subclasse e espécie no nível 20, são 416 características: 74 calculadas, 152 parciais e 190 em texto. Uma característica é `texto` quando depende da situação da mesa, como Vantagem contra um tipo de alvo.

## Multiclasse

`ficha.classe` é a inicial. `outras_classes` diz em quais níveis do personagem cada classe extra subiu, e o motor percorre os níveis nessa ordem. Dentro de `m.na_classe(...)`, `m.nivel` é o nível naquela classe; fora, é o total. As vagas de uma classe extra levam o nome dela (`mago/magias.truques`).

- O pré-requisito é conferido com os atributos do momento em que a pessoa entrou na classe. O que falta vira pendência, não bloqueio.
- As magias são preparadas por classe, como se fosse a única. Os espaços vêm da tabela da p. 45; com uma só classe de Conjuração, da tabela dela. O pacto do Bruxo fica à parte.
- Ataque Extra não soma, e vale uma só fórmula de CA, a maior.

Interpretações, porque o livro não detalha:

- Usos de uma característica que existe em duas classes, como Canalizar Divindade, são contados em separado.
- Níveis de Guardião e Paladino são somados antes de dividir por dois; os de Cavaleiro Místico e Trapaceiro Arcano, antes de dividir por três.

## Loja e itens mágicos

| Regra | Página |
|---|---|
| Valor das moedas; venda por metade do preço | 213 |
| Preço de item mágico pela raridade; consumível pela metade; pergaminho pelo dobro do custo de escrever | Mestre, 216-217 |
| Custo de escrever um pergaminho | 233 |
| Sintonização: até 3 itens, um exemplar de cada | 232 |

- O preço soma o do item comum em que o mágico é feito: um Machado de Batalha +1 custa 400 PO mais 10 PO.
- Entram nos números, com o item equipado e sintonizado quando preciso: bônus de armas, armaduras e escudos; Anel e Manto de Proteção, Braceletes de Defesa, Pedra da Boa Sorte, Túnica das Estrelas, Pedra de Ioun (Proteção); itens que fixam um atributo.
- Os outros itens mágicos aparecem com o texto do livro. O efeito entra como ajuste manual.

Interpretações, porque o livro não detalha:

- Quais itens maravilhosos são consumíveis: a lista `CONSUMIVEIS`, em `loja.py`.
- Item mágico também é vendido pela metade. O valor pode ser trocado na tela.

## Combate e encontros

| Regra | Página |
|---|---|
| Ordem, empates, surpresa, Iniciativa única para criaturas iguais | 23 |
| Ordem dos ajustes de dano; metade, Resistência, Vulnerabilidade, Imunidade | 28 |
| Monstro morre com 0 PV, a menos que o mestre o trate como personagem | 28 |
| Salvaguarda Contra a Morte, estabilizar, PV Temporários, condição não acumula | 28-29 |
| Concentração: CD 10 ou metade do dano, até 30; Incapacitado a interrompe | 364 e 369 |
| Reação volta no início do próprio turno | 374 |
| Provisão de XP, alertas de criaturas demais e de ND 0 | Mestre, 114-115 |

Interpretações:

- A dificuldade mostrada é a menor provisão em que o XP das criaturas cabe. O livro só ensina o caminho inverso, da dificuldade para o XP.
- O prazo de um efeito é contado no turno de alguém. Se esse alguém morre, a contagem continua no lugar dele na ordem.

Os efeitos das condições em jogadas, como Vantagem, ficam para a mesa. As ações lendárias voltam no início do turno da criatura. Usos por dia e recarga (Monstros, p. 9) são contadores que a pessoa marca; no turno, um lembrete avisa de jogar o dado da habilidade já usada.

## Bastiões

| Regra | Onde | Página do Mestre |
|---|---|---|
| Nível mínimo, duração do turno, muralha, espaço, custo e prazo de obras, total de instalações | `bastiao.py` | 333-335 |
| Ordens e o que cada uma das 29 instalações faz | `ordens.py` | 336-350 |
| Ordem zelar, tabela de eventos, ataque, tesouros e abandono | `eventos_bastiao.py` | 336 e 350-352 |

Interpretações:

- Com a ordem zelar, os trabalhos em andamento param, porque todos os contratados cuidam da manutenção. A tela deixa a mesa decidir que continuam.
- O livro não diz qual defensor morre em um ataque: é sorteado.
- O livro dá o preço de ampliar uma instalação especial, mas não o prazo: a ampliação é imediata.
- O custo de um pergaminho usa o círculo mais alto da tabela para o item.
- O prazo de criação não é dividido entre os contratados. Para outro acordo, a ordem aceita custo e prazo combinados com o Mestre.
- Nível, quantidade e pré-requisitos geram aviso, e não impedimento. O abandono do bastião também só gera aviso.

## Viagens, perseguições e armadilhas

| Regra | Onde | Página |
|---|---|---|
| Estágios, terreno, ritmo, atraso, testes de viagem e distância de encontro | `viagem.py` | Mestre 36-41; Jogador 20 |
| Clima, altitude elevada e efeitos de chuva e vento | `viagem.py` | Mestre 66-67 |
| Comida e água por tamanho | `viagem.py` | Jogador 366-367 |
| Correr e Exaustão, complicações, fuga e fim | `perseguicao.py` | Mestre 89-91 |
| CD, ataque e dano por nível e gravidade | `armadilha.py` | Mestre 55 |

Interpretações:

- Viajar mais ou menos de 8 horas muda a distância do dia na mesma proporção.
- Fração de dia gasta a mesma fração de comida e água. Quem acha suprimentos acha ao menos o de um dia.
- Em altitude elevada, cada hora conta em dobro para a viagem prolongada.
- "Chuva ou neve forte" na tabela de clima usa os efeitos de precipitação forte da p. 67.
- Na perseguição, todos ficam em uma linha. Quem persegue para ao lado da presa mais próxima à frente.
- Uma complicação com 3 metros de terreno difícil custa 3 metros a mais. Levantar custa metade do deslocamento (Jogador, p. 364), e a queda de 3 metros causa 1d6 (Jogador, p. 374).
- A Exaustão tira 2 por nível dos testes (Jogador, p. 368). O deslocamento só perde pelos níveis ganhos na perseguição, porque o da ficha já conta os anteriores.
- Para dividir uma perseguição, crie duas.

## Calendário e geradores

| Regra | Onde | Página do Mestre |
|---|---|---|
| Ano de Greyhawk: meses, festivais, semana, estações e luas | `calendario.py` | 145-146 |
| Assentamentos por tamanho e tipos de cômodo | `lugares.py` | 58 e 78 |

Interpretações:

- Os festivais ficam fora dos meses e não têm dia da semana. Assim cada mês de Greyhawk começa em Estelárdio, a primeira coluna da tabela.
- No diagrama da p. 146, a troca de estação cai no meio de um mês. O aplicativo usa o dia 15.
- Celene fica cheia nos quatro festivais. O livro não diz em que dia Luna fica cheia: a mesa informa.
- O tipo de cômodo sai da lista da p. 78, e o tamanho do assentamento, quando não escolhido, também é sorteado. O livro não tem tabela para isso, e a tela avisa.

## O que não é calculado

- A maior parte dos itens mágicos e a carga deles.
- Condições, exceto Exaustão. Ficam só marcadas.
- Formas do Druida, companheiros e criaturas convocadas.
- Efeitos temporários, como Fúria e magias ativas.

## Acrescentar um efeito

1. Leia a característica no livro.
2. Escreva a função em `efeitos.py`, com a página na parcela.
3. Teste em `tests/test_motor.py` com as regras fictícias, ou em `tests/test_motor_com_livro.py` quando depender do texto real. O segundo só roda com o livro importado.
