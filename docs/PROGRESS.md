# Progresso

Última atualização: 23/12/2026

## Situação

Fases 0, 1, 2, 4, 5, 6 e 7 concluídas. Fase 3 pronta para uso, com multiclasse, loja e inventário por categoria. O Livro dos Monstros entrou na versão 0.2.0 (D-48). Gab já usa o aplicativo no próprio Windows.

## Concluído

**Versão 0.2.0, Livro dos Monstros (Fases 2C e 4)**

- 503 fichas com os textos, as tabelas, a introdução e as listas do livro, na biblioteca e na busca, com página. O texto vem de `mm.json.gz`, entregue à parte, fora do Git (D-48).
- Página do Bestiário com filtros por nome, tipo, ND, habitat, tamanho e ações lendárias. A ficha leva ao texto do livro sobre a criatura.
- Todas as criaturas com números entram em encontros e combates, com filtro por nome e ND. Ações lendárias, usos por dia e recarga viram contadores.
- Lembrete, no turno da criatura, das habilidades com recarga já usadas.
- O assistente e a consulta de regras incluem o livro.

**Correção 0.1.2**

- Sem `dmg.json.gz`, a importação do Livro do Mestre parava em um título lido errado pelo OCR. Agora ele entra com o que dá para ler (399 de 457 registros, com tabelas e números errados), e a importação e a Biblioteca de regras avisam o que falta e o que fazer.
- O arquivo de correções pode ser arrastado para cima de `importar_livros.bat`, e vale mesmo se o navegador mudou o nome ou descompactou.

**Correção 0.1.1**

- A importação parava no Windows ao gerar as imagens das páginas, e os livros seguintes não eram lidos. Ela só tinha sido testada em Linux. Agora os processos funcionam do mesmo modo em todos os sistemas, um erro em um livro não impede os outros, e o pacote é testado no Windows importando dois livros falsos do começo ao fim.

**Fase 7**

- Backup automático por dia de uso, sem apagar os antigos (D-43).
- Instalador e pasta compactada para Windows com o Python dentro (D-45).
- Manual dentro do aplicativo.
- Acessibilidade: as telas passam no axe, em tema claro e escuro, tela larga e de celular. O foco vai para o conteúdo ao trocar de página, e cada página tem título próprio.
- Histórico de edições sem repetir o texto a cada pausa (D-44).
- Roteiro completo da seção 27 da especificação, abaixo.

**Fase 6, durante o jogo**

- Conversar com um PNJ na página dele. A IA só recebe o que ele pode saber, e o segredo só com permissão do mestre (D-41).
- Resumo da sessão escrito a partir das anotações, como sugestão, com aviso de nomes e números que não estavam nelas (D-41).
- No combate, o que lembrar no turno de cada um, com a página do livro e sem precisar de IA (D-42).

**Fase 6, assistente de regras e criação com IA**

- Consultor de regras: pergunta em português, resposta com livro e página e o trecho original ao lado. Avisa quando falta citação ou quando um número não está nos trechos (D-38).
- Funciona sem IA em qualquer computador, mostrando os trechos. Com o Ollama, quatro perfis conforme a memória e a placa de vídeo, com o download feito pela tela (D-39).
- Usa as correções da pessoa e as regras da casa que estão valendo na campanha escolhida.
- Criar com IA: PNJ, lugar, facção, missão, aventura ou evento, coerente com a campanha, para revisar e guardar (D-40).
- Conjunto de 125 perguntas com página conhecida e 15 sem resposta nos livros, e um comando que mede busca e modelos.

**Fase 5, regras da casa**

- Regras da casa por campanha, com situação (em teste, valendo, abandonada), natureza e o que os jogadores leem (D-37).
- A partir de um registro da biblioteca, cria-se a regra ligada a ele. A biblioteca e a consulta (Ctrl+K) avisam que a mesa mudou aquela regra.

**Fase 5, calendário e geradores**

- Calendário por campanha: o de Greyhawk (Mestre, p. 145-146) ou um comum, com meses, semana, estações e luas que a mesa pode mudar (D-36).
- Datas marcadas, com duração, repetição e ligação com PNJs, lugares e eventos. Passar o tempo mostra o que aconteceu no caminho, também a partir de uma viagem.
- Geradores de aventura ou missão, assentamento, taverna e masmorra com as tabelas do Livro do Mestre. Cada item pode ser jogado de novo, e o conjunto vira uma página da campanha.
- As tabelas de sorteio citam a página em que estão, e não a do começo da seção: 30 citações corrigidas.

**Fase 5, armadilhas, viagens e perseguições**

- Viagens por estágios, com terreno, ritmo, veículo, clima, testes, atraso, viagem prolongada, comida e água (D-35).
- Perseguições com distância, Iniciativa, Correr e Exaustão, complicações urbanas e naturais, fuga e desfazer.
- Armadilhas, perigos, doenças e venenos do livro reunidos por nível do grupo, e armadilhas criadas pela mesa com os números da p. 55 do Livro do Mestre.

**Fase 5, itens mágicos e bastiões**

- Bastiões com as 29 instalações do Livro do Mestre: fundação, construção, ampliação, muralha, defensores, depósito e turnos com todas as ordens (D-34).
- Turno com conferência antes de gastar, dinheiro na ficha do dono, tabela de eventos (p. 350-352) e histórico com anotações.
- Página de itens mágicos com filtros por categoria, raridade, sintonização e cargas.
- Itens criados pela mesa, do zero ou a partir de um do livro, com selo de homebrew e entrega ao inventário.

**Fase 5, sorteios, PNJs e tesouros**

- 142 tabelas de sorteio lidas dos dois livros, com dado, modificador e página (D-33).
- Gerador de PNJs com nome, aparência, personalidade, segredo e atitude; cada campo pode ser jogado de novo.
- Tesouro individual e de covil, com raridade pelo nível do grupo e item das tabelas por tema, ligado à descrição.
- Lealdade de PNJs que andam com o grupo, CDs típicas e dano improvisado.

**Fase 5, campanhas e sessões**

- PNJs, facções, lugares, missões, eventos e aventuras, com campos próprios, lixeira e relações entre si e com os personagens (D-32).
- Visão dos jogadores montada no servidor só com o que o mestre liberou, com teste para cada tipo.
- Renome por grupo e por personagem, com os benefícios da p. 101 do Livro do Mestre.
- Sessões com cenas, pistas, recompensas, registro, resumo e consulta rápida; a sessão seguinte herda o que ficou pendente.

**Fase 4, parte sem o bestiário**

- Combate com Iniciativa, empates, surpresa, rodadas, turnos, dano em vários alvos, defesas, cura, morte, condições com prazo, Concentração, Exaustão, ação, Reação e usos limitados (D-31).
- Desfazer e refazer para todos os eventos, com a ficha do personagem acompanhando. O combate continua depois de fechar o aplicativo.
- Criaturas digitadas pela pessoa, com lixeira, e 52 criaturas dos dois livros com números prontos.
- Provisão de XP do Livro do Mestre, com os três exemplos da p. 115 reproduzidos.

**Fase 3**

- Motor de regras com as 12 classes, 48 subclasses, 10 espécies, 16 antecedentes e os talentos, do nível 1 ao 20. Ver RULES_ENGINE.md.
- Criador em 8 etapas, com motivo para cada opção indisponível e lista do que falta.
- Ficha de jogo: PV, morte, descansos, espaços, recursos, condições, Concentração, inventário, moedas, ajustes, XP e subida de nível. Cada número mostra a conta e a página.
- Exportar, importar, imprimir, lixeira e histórico.
- Multiclasse no criador e na subida de nível, com pré-requisitos, vida, proficiências e espaços de magia (D-29).
- Loja em 13 seções com 574 itens dos dois livros: comprar pelo preço do livro, por outro preço ou de graça, e vender. Itens mágicos com raridade e sintonização; os de bônus fixo mudam a ficha (D-30).
- Testes de todo o aplicativo: 595 do backend e 79 da interface.
- Consulta da biblioteca por cima de qualquer tela (Ctrl+K) e páginas de Magias e Equipamentos com filtros.

**Fase 2B**

- Importação do Livro do Mestre digitalizado: 457 registros, 242 tabelas e o texto completo na busca.
- Correções do OCR em `dmg.json.gz`, entregue à parte, fora do Git.
- As 36 divergências do Livro do Jogador foram resolvidas: 31 relendo o livro e 5 por escolha de Gab. Cada uma aparece como nota no registro.
- 150 testes do backend e 16 da interface. Os que leem os PDFs só rodam com eles em `data/livros`.

**Fase 2A**

- Importação do Livro do Jogador (`importar_livros.bat`): 1.029 registros, árvore de seções e imagens das páginas.
- Checagens automáticas e lista de divergências do próprio livro.
- Biblioteca de regras: busca textual com livro, seção e página; navegação por categoria e sumário; página do livro ao lado do texto.
- Conferência e correção de registros, com histórico. Nova importação mantém as decisões.

**Fase 1:** API local, campanhas, histórico, lixeira, backups, 17 módulos no menu, temas, registro de erros e instaladores.

**Fase 0:** ver SOURCE_COVERAGE.md.

## Verificado e não verificado

| Item | Situação |
|---|---|
| Testes automáticos | Passam em Linux e no Windows do GitHub Actions |
| Instalador e pasta compactada | No Windows do GitHub Actions, sem usar o Python nem o Node da máquina: abrir em caminho com espaço e acento, instalar por cima, atalho, dados mantidos e desinstalação. **O aviso do Windows e os livros não foram testados ali** |
| `instalar.bat` e `iniciar.bat` | Executados no Windows do GitHub Actions; o servidor abre e entrega a interface |
| Busca, leitura, correção e conferência no Chrome | Funcionam, sem erros no console |
| Fichas | 24 personagens (as 12 classes nos níveis 5 e 20) criados pela API e abertos no Chrome sem erro; um Mago criado do início ao fim pela tela. Multiclasse: as 66 duplas de classes completadas pelo motor, o exemplo do livro (p. 45) e um Guardião/Feiticeiro montado, descansado e com nível novo pela tela. Loja: compras, itens de graça, sintonização e venda feitas pela tela, com CA, Força, ataque e troco conferidos. **Não houve comparação com fichas feitas à mão por uma pessoa** |
| Campanha e sessão | Criadas no Chrome do começo ao fim, em tela larga e de celular, sem erro no console; nenhum segredo na visão dos jogadores |
| Livro dos Monstros | Contas, índice e listas do próprio livro conferidos em todas as fichas. As 511 criaturas com números postas em combate pela API, sem erro; um combate com dragão, lich e goblins no Chrome, sem erro no console. **Não houve conferência humana, nem teste no Windows com o PDF de verdade** |
| Combate | 6 personagens e 12 criaturas em teste automático, com todos os eventos desfeitos e refeitos; um combate com 7 participantes conduzido no Chrome, recarregado no meio, sem erro no console |
| Bastiões | Todas as ordens das 29 instalações dadas e concluídas em teste com o livro, e todo resultado do d100 de eventos resolvido. Um bastião fundado e dois turnos jogados no Chrome, com o dinheiro conferido na ficha, em tela larga e de celular |
| Viagens, perseguições e armadilhas | Tabelas e números comparados com o livro em teste. Uma viagem de dois estágios, uma perseguição até a fuga e uma armadilha criada no Chrome, sem erro no console, em tela larga e de celular |
| Calendário e geradores | Os quatro geradores usados e guardados no Chrome. Um calendário de Greyhawk criado, com datas, luas e tempo passado, em tela larga e de celular, sem erro no console |
| Assistente | Modelos executados em Linux, sem placa de vídeo. Perguntas e criação pela tela no Chrome, com o Médio e o Leve; o Alto não foi executado. **Não foi testado em Windows nem em placa AMD** |
| Conversa com PNJ, resumo e lembretes | Os três usados no Chrome com o modelo do Médio, em tela larga ou de celular, sem erro no console. O Leve foi testado só pela API |
| Registros contra a página | 50 do PHB e 48 do DMG sorteados, sem número errado; não houve conferência humana |
| `importar_livros.bat` | No Windows do GitHub Actions, o comando importa dois PDFs falsos com o tamanho dos livros: abrir, ler, gravar e gerar as imagens. Os dois livros verdadeiros foram importados com a 0.1.1 no PC de Gab, em Windows |

### Roteiro da seção 27

Feito em 23/12/2026 no Chrome, em Linux **sem rede**, com pasta de dados vazia e os dois livros importados na hora (41 segundos). Os 15 passos terminaram sem erro no console e sem nenhum pedido para fora do computador.

| Critério | Resultado |
|---|---|
| Personagens válidos | Um Mago criado pelas etapas, sem pendência; dano, loja e subida de nível |
| Campanhas e sessões | Criadas e preenchidas pela tela |
| Consultar os livros com referência | Jogador e Mestre. O Livro dos Monstros entrou depois |
| Encontros com criaturas disponíveis | Provisão de XP e as criaturas dos dois livros ou digitadas. O bestiário entrou depois |
| Combates | Iniciativa, dano, morte, turno, recarregar no meio e desfazer |
| Cálculos confiáveis | Testes com referência de página. **Falta comparar com uma ficha da mesa** |
| Magias, equipamentos e itens mágicos | Listas, loja e inventário |
| PNJs e aventuras | PNJ gerado e guardado; aventura criada |
| Bastiões | Fundado por um personagem de nível 5 |
| IA local | Resposta com página, usando o modelo do perfil Médio |
| Salvar e restaurar | Backup criado, dado alterado e restaurado |
| Sem internet | Todo o roteiro |

## Em desenvolvimento

Nada.

## Próximas tarefas

1. Usar o instalador em um Windows de verdade. A pasta compactada já foi usada por Gab.
2. Comparar uma ficha com a de um personagem real da mesa.
3. Importar o Livro dos Monstros no PC de Gab, com o `mm.json.gz`.
4. Usar o assistente em um PC com placa de vídeo: a RX 7600 de Gab ainda não foi testada.

## Problemas conhecidos

| Problema | Impacto |
|---|---|
| Backups não são apagados automaticamente | Ocupam poucos megabytes cada um. A pessoa pode apagar os antigos na pasta `backups` |
| Instalador sem assinatura digital | O Windows mostra um aviso ao abrir. A assinatura é paga |
| Duas abas editando a mesma campanha ou ficha | Vale a última gravação em cada campo |
| Características só em texto | 190 das 416 características de classe, subclasse e espécie não mudam a ficha, e 152 mudam só em parte. A ficha avisa em cada uma |
| Baralho das Pluralidades, Idiomas Comuns | Tabelas em formato próprio, fora do sorteio. Continuam na biblioteca |
| Covil e recarga no combate | O contador usa o número de fora do covil, e o do covil aparece no nome. O dado da recarga é jogado pela pessoa |
| 16 criaturas do Bestiário sem uso no combate | A ficha não tem número fixo, como as invocadas por magia |
| Bastiões combinados (Mestre, p. 334) | Cada bastião tem um dono. Os jogadores que juntam os seus controlam cada um a sua parte |
| Mapa de masmorra | O gerador descreve as áreas; não desenha o mapa. O livro não traz um método de sorteio |
| Anos bissextos | O calendário tem sempre o mesmo número de dias por ano |
| Regras da casa | São texto. Os cálculos da ficha seguem o livro; use Ajustes para mudar um número |
| Exaustão ganha em perseguição | Aparece no fim, e a pessoa marca na ficha |
| Montaria em ritmo dobrado (Jogador, p. 20) | A hora com o dobro da distância não é calculada |
| Efeitos de itens criados pela mesa | Não entram sozinhos na ficha. Use Ajustes |
| Preço de item mágico | Vem da raridade (Mestre, p. 216-217). O livro não traz preço para artefatos; a pessoa escreve o valor combinado |
| Kit de Explorador do Druida | O livro não traz esse item na tabela; entra no inventário sem peso |
| Condição "Imobilizado" no PHB e "agarrado" nos outros | A busca já trata os dois como iguais. Glossário completo ao importar os outros livros (D-04) |
| Assistente e contas | O modelo responde com o texto do livro e não calcula. Para números da ficha, use a ficha |
| Assistente, perguntas de fora do vocabulário | Sete das 125 perguntas de teste não trazem o trecho certo entre os cinco primeiros |

## Dependências

- Para usar: nada, com o instalador. A partir do código, Python 3.12+ e Node.js 22.12+.
- Para importar o PHB e o DMG: PyMuPDF, já em `requirements.txt`.
- Para a IA, opcional: Ollama. Sem ele, o assistente mostra só os trechos.
