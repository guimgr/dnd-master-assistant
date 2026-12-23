# Cobertura das fontes

Análise de 22/12/2026, feita sobre os arquivos enviados. As contagens vêm dos próprios arquivos. Onde a medição é parcial, o texto diz.

> O Livro dos Monstros foi importado em 23/12/2026 (D-48). O resultado está na seção do livro; as medições de OCR são do estudo inicial.

O Livro dos Monstros foi trocado no mesmo dia por uma versão de maior resolução. Os números abaixo já são dela; a comparação com o primeiro arquivo está na seção do livro.

## Resumo

| | Livro do Jogador (PHB) | Livro do Mestre (DMG) | Livro dos Monstros (MM) |
|---|---|---|---|
| Edição, segundo o próprio livro | Versão 2024 | Versão 2024 | "Versão 2025" (p. 4) |
| Tradução | Não oficial, da equipe Heróis Anônimos, 6ª edição, 13/08/2025 | Oficial, Wizards of the Coast | Oficial, Wizards of the Coast |
| Páginas no PDF | 397 | 385 | 391 |
| Última página impressa | 384 | 384 | 384 |
| Página do PDF | impressa + 6 | impressa + 1 | impressa + 3 |
| Tipo | Texto nativo | Digitalizado a 150 dpi, com OCR embutido | Fotografias a cerca de 200 dpi, sem texto |
| Palavras extraíveis hoje | 204.888 | 207.750 | 1.130, só nas p. 12-13 |
| Conteúdo ausente | Nada encontrado | Nada encontrado | Nada encontrado |
| Pronto para uso automático | Sim, com ajustes | Sim, com `dmg.json.gz` | Sim, com `mm.json.gz` |

**O maior trabalho está no Livro dos Monstros.** A imagem agora é nítida, mas as páginas são fotos com curvatura, e um OCR simples ainda erra parte dos números.

## Integridade

| Arquivo | SHA-256 |
|---|---|
| PHB | `55f530ae733992d95cf6c7a000b86b40a2166e98292347e76db4693941f7236c` |
| DMG | `72fbcb3fd920662b1b33a28e3157bfc53ce0ad400cd9ccdaed286d9ce259fef6` |
| MM | `179ab1a95bb7a252b83bda9a3ae7ca7e9b0ff7a2a983db4039454e7c7ab9340c` |
| MM comprimido (substituído) | `f0fb3f1c788eccc9deb7c7de065f0d6a8979ca95819e5d52f5aa4050cc9bfcae` |

O nome do PHB na especificação (`dampd-5e---livro-do-jogador-2024.pdf`) difere do arquivo enviado. A identificação usará o SHA-256 e a página de créditos.

### Como a presença das páginas foi verificada

- **PHB:** o número impresso lido confere com a página do PDF em 356 páginas. As demais são capas, ilustrações ou páginas em que o número não foi lido.
- **DMG:** em uma amostra de 64 páginas (uma a cada seis), o número foi lido e conferiu em 36; nas outras, a leitura do rodapé falhou. As aberturas de capítulo, o sumário e a última página (384, fim do índice remissivo) seguem o mesmo deslocamento.
- **MM** (verificado no arquivo comprimido; o novo tem as mesmas 391 páginas): 144 das 194 entradas do índice que o OCR conseguiu ler foram encontradas na página esperada; as falhas examinadas eram erros de leitura do índice. As duas últimas páginas pares foram conferidas a olho (382 e 384).
- **Repetições:** nenhuma página de texto idêntica no PHB e no DMG. No MM, os dois pares visualmente parecidos são criaturas diferentes.

A conferência página a página será repetida pelo importador na Fase 2, e uma falha lá bloqueará a importação.

## Livro do Jogador

| Parte | Início (impressa / PDF) |
|---|---|
| Introdução | 4 / 10 |
| 1. Jogando o Jogo | 6 / 12 |
| 2. Criação de Personagens | 32 / 38 |
| 3. Classes de Personagem | 48 / 54 |
| 4. Origens dos Personagens | 176 / 182 |
| 5. Talentos | 198 / 204 |
| 6. Equipamento | 212 / 218 |
| 7. Magias | 234 / 240 |
| Apêndice A. O Multiverso | 344 / 350 |
| Apêndice B. Estatísticas de Criaturas | 346 / 352 |
| Apêndice C. Glossário de Regras | 360 / 366 |
| Índice remissivo | 378 / 384 |

Registros contados:

| Categoria | Encontrados |
|---|---|
| Classes | 12 |
| Subclasses | 48 (4 por classe) |
| Espécies | 10 |
| Antecedentes | 16 |
| Talentos | 75 (10 de origem, 43 gerais, 10 de estilo de luta, 12 dádivas épicas) |
| Magias | 391 |
| Condições | 15 |
| Fichas de criatura no apêndice B | 51 linhas de ND |

Problemas de extração:

1. **Títulos em versalete** em 26 páginas usam glifos `U+F7xx`. Uma extração comum lê "Acólito" como "A". A conversão é direta (subtrair `0xF700`) e foi testada: não sobrou nenhum glifo desse tipo.
2. **Duas colunas e tabelas lado a lado** saem intercaladas na extração simples. A extração com posição preserva as tabelas de classe testadas.
3. **Letras capitulares** se separam da palavra ("B" e "árbaros").
4. **A ficha de personagem em branco** (a partir da p. 35) sai como rótulos soltos. É um formulário, não uma regra, e ficará fora da extração.

### Resultado da importação (Fase 2A)

1.029 registros, em 22/12/2026:

| Categoria | Registros |
|---|---|
| Classes, subclasses | 12, 48 |
| Opções de classe (invocações, metamagia, manobras) | 58 |
| Espécies, antecedentes, talentos | 10, 16, 75 |
| Magias | 391 |
| Condições, outros verbetes do glossário | 15, 139 |
| Equipamentos | 199 |
| Criaturas | 66 (51 do apêndice B e 15 em magias e classes) |

Conferências feitas:

- Todo número de cada registro existe nas páginas de onde ele veio.
- O rodapé confere com o deslocamento em todas as páginas em que o número foi lido.
- 50 registros sorteados (semente 20261222) foram comparados com a imagem da página, sem erro encontrado. A comparação foi feita pelo Claude; não substitui a conferência humana.
- 36 registros tinham divergências entre duas partes do próprio livro. Relendo o livro a pedido de Gab (22/12/2026), 31 foram resolvidos. Cada decisão cita a página, está em `backend/ingestion/phb/conferencias.py` e aparece no registro como nota, sem mudar o texto do livro. Exemplo: o Tigre tem 30 (4d10 + 8) PV, e não 4d10 + 6.
- Nas outras 5 o livro diz as duas coisas, e Gab escolheu (22/12/2026): a escola de Consagrar, Esfera Flamejante, Favor Divino e Manto do Cruzado é a do texto; a Saca custa 1 PC, como na tabela (p. 222).
- Três nomes mudam entre a lista e o texto: Tempestade Radiante de Jallazar, Tocado pela Sombra e Tocado pelas Fadas.

Fora da importação: ficha de personagem em branco (p. 34-35), mapa dos planos (p. 345), créditos e índice remissivo.

## Livro do Mestre

| Parte | Início (impressa / PDF) |
|---|---|
| 1. O Básico | 4 / 5 |
| 2. Conduzindo o Jogo | 20 / 21 |
| 3. Caixa de Ferramentas do DM | 50 / 51 |
| 4. Criando Aventuras | 104 / 105 |
| 5. Criando Campanhas | 126 / 127 |
| 6. Cosmologia | 172 / 173 |
| 7. Tesouro | 212 / 213 |
| 8. Bastiões | 332 / 333 |
| Apêndice A. Glossário do Conhecimento | 354 / 355 |
| Apêndice B. Mapas | 365 / 366 |
| Índice remissivo | 380 / 381 |

As páginas de início incluem a ilustração de abertura, quando há uma.

Registros contados:

| Categoria | Encontrados |
|---|---|
| Itens mágicos | 350 verbetes |
| Instalações especiais de bastião | 29, na tabela da p. 337 |

O texto corrido está bom. O risco está nos números das tabelas. Exemplos confirmados na imagem:

| Onde | Impresso | Lido pelo OCR |
|---|---|---|
| Provisão de XP por Personagem (p. 115), nível | 11 e 12 | "W" e "2" |
| Provisão de XP (p. 115), nível 11, dificuldade alta | 4.100 | "4100" |
| Mesma página, título do passo | 3º Passo | "5º Passo" |
| Mesma página | ND 0 | "ND O" |

Refazer o OCR só da tabela da p. 115 manteve os erros nos níveis 11 e 12 e criou outro (11.700 lido como 11.706). Por isso as 242 tabelas foram comparadas com a imagem da página.

### Resultado da importação (Fase 2B)

457 registros, em 22/12/2026, além de todo o texto e das tabelas, que entram na busca:

| Categoria | Registros |
|---|---|
| Itens mágicos | 350 |
| Instalações especiais de bastião | 29 |
| Armas de fogo e explosivos | 15 |
| Venenos | 14 |
| Bênçãos e mercês | 14 |
| Perigos | 12 |
| Equipamento de cerco | 10 |
| Armadilhas | 8 |
| Contágios mágicos | 3 |
| Criaturas (fichas dentro de itens) | 2 |

Conferências feitas, todas pelo Claude; não substituem a conferência humana:

- As 242 tabelas foram comparadas com a imagem. As faixas de cada tabela de sorteio cobrem o dado inteiro.
- O texto foi lido por dois OCRs, e os números diferentes foram decididos pela imagem.
- A raridade de cada item sorteável bate com as tabelas de tesouro. Nível, pré-requisito e ordem das instalações batem com a tabela da p. 337.
- 48 registros sorteados foram comparados com a imagem, sem número errado. Apareceram um "O" no lugar de "0", procurado e corrigido no livro todo, e aberturas sem destaque.

Limites:

- O itálico dos nomes de magias e itens no meio do texto não é recuperado.
- Alguns títulos em negrito que ocupam duas linhas aparecem como texto comum.
- As correções estão em `dmg.json.gz` e valem só para este PDF (D-23).

Os mapas do apêndice B (p. 365-379) e as planilhas em branco são imagens e serão tratados como tal.

## Livro dos Monstros

| Parte | Início (impressa / PDF) |
|---|---|
| Índice de blocos de estatísticas | 3 / 6 |
| Introdução | 5 / 8 |
| Monstros de A a Z | 10 / 13 |
| Apêndice A. Animais | 348 / 351 |
| Apêndice B. Listas de Monstros | 374 / 377 |

O livro afirma ter mais de 500 blocos de estatísticas (p. 4). A importação tem 503, os mesmos do índice.

### Resultado da importação

| Conferência | Resultado |
|---|---|
| Fichas do índice (p. 3-4) encontradas na página indicada | Todas |
| Tipo e ND iguais aos das listas do apêndice B | Todos |
| PV, modificadores, salvaguardas, XP, BP, Iniciativa e dano médio | Todas as contas fecham, menos as 12 divergências impressas no livro |
| Ataques, CDs e distâncias fora do padrão do ND | 32, vistos na foto; estão assim no livro |
| Segunda leitura das páginas com outro tratamento da imagem | As diferenças foram vistas na foto ou resolvidas pelas contas, e valia o texto importado |
| 45 animais comparados com o Livro do Jogador | Iguais, menos cinco em que os dois livros diferem |

Não houve conferência por uma pessoa. O texto corrido foi comparado com as fotos onde as duas leituras discordavam, e pode ter erros de letra.

### Teste de OCR nas 391 páginas

Tesseract em português, configuração padrão, sem corrigir a curvatura das páginas. O arquivo comprimido foi ampliado quatro vezes antes da leitura.

| Medida | Comprimido | Atual |
|---|---|---|
| Tamanho típico da página, em pixels | 595 × 780 | 1.760 × 2.240 |
| Confiança mediana por página com texto | 84,6 | 90,2 |
| Palavras com confiança abaixo de 60 (mediana) | 12% | 6% |
| Linhas de PV encontradas | 432 | 434 |
| Linhas de PV bem formadas | 106 (25%) | 275 (63%) |
| Dessas, com PV igual à média da fórmula | 98 | 268 |
| Linhas de ND bem formadas | 335 de 396 | 386 de 417 |

Na p. 57, `PV 65 (10d8 + 20)` era lido como `Pv 65 (1048 + 20)` e agora sai correto. As tabelas de atributos ainda saem com erros, porque têm fundo escuro.

O livro tem mais de 500 blocos, e o teste achou 434 linhas de PV. Portanto, parte dos blocos nem foi reconhecida.

### Plano da Fase 2, já cumprido

1. Corrigir a curvatura e a inclinação de cada página.
2. Localizar cada bloco de estatísticas e ler suas partes separadamente, com tratamento próprio para a tabela de atributos.
3. Fazer uma segunda leitura com outro método e comparar.
4. Aplicar as checagens aritméticas e mandar as divergências para revisão humana.

O apêndice B do PHB repete parte dos animais em texto nativo e servirá de gabarito para medir a qualidade da leitura.

## Diferenças de terminologia

O PHB usa outra tradução, e alguns termos de regra não coincidem com os livros oficiais:

| PHB | DMG e MM |
|---|---|
| Condição **Imobilizado** | Condição **agarrado** |
| Mestre | DM |
| Coluna "SG" na ficha | Coluna "SALV" |
| Termos de regra com maiúscula | Termos de regra com minúscula |

O caso de "Imobilizado" é o mais importante. Sem um glossário, uma habilidade do MM que deixa o alvo "agarrado" não encontraria a condição descrita no PHB. A lista completa será levantada na Fase 2.

## Mapa entre módulos e fontes

| Módulo | Fonte principal | Pode começar com os arquivos atuais? |
|---|---|---|
| Fichas, magias, equipamento, condições | PHB | Sim |
| Itens mágicos, tesouro, bastiões, ferramentas | DMG | Sim, com revisão das tabelas |
| Construtor de encontros | DMG, p. 114-115; XP do MM | Sim |
| Bestiário e combate com monstros | MM | Sim |
| Consulta de regras | Os três | Sim |

## Limites desta análise

- As contagens usam padrões de texto. O importador vai confrontá-las com os índices.
- Não foi feita leitura integral das 1.173 páginas.
- Não foi comparado o texto da tradução não oficial com o original em inglês.
