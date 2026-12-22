# Motor de regras

`backend/app/rules_engine/` é Python puro: recebe a ficha e o catálogo de registros do livro e devolve um `Calculo`. Não conhece banco, API nem IA. Todas as páginas são do Livro do Jogador.

| Arquivo | Papel |
|---|---|
| `ficha.py` | `calcular(ficha, catalogo, exaustao)`: junta tudo e devolve os números da ficha |
| `montagem.py` | percorre classe, subclasse, espécie, antecedente e talentos; abre as vagas de escolha e confere cada uma |
| `efeitos.py` | uma função por característica automatizada, ligada ao nome do registro |
| `magias.py` | truques, magias preparadas, livro do Mago, pacto e magias dadas por características |
| `combate.py` | CA e ataques |
| `equipamento.py` | pacotes iniciais, peso e custo |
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
| Descanso Curto e Longo | 365-366 |
| Exaustão | 368 |

Com cada subclasse e espécie no nível 20, são 416 características: 74 calculadas, 152 parciais e 190 em texto. Uma característica é `texto` quando depende da situação da mesa, como Vantagem contra um tipo de alvo.

## O que não é calculado

- Multiclasse.
- Itens mágicos. Entram como ajuste manual.
- Condições, exceto Exaustão. Ficam só marcadas.
- Formas do Druida, companheiros e criaturas convocadas.
- Efeitos temporários, como Fúria e magias ativas.

## Acrescentar um efeito

1. Leia a característica no livro.
2. Escreva a função em `efeitos.py`, com a página na parcela.
3. Teste em `tests/test_motor.py` com as regras fictícias, ou em `tests/test_motor_com_livro.py` quando depender do texto real. O segundo só roda com o livro importado.
