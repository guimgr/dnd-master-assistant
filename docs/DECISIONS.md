# Decisões técnicas

Estados: **aberta** (depende de você), **aprovada** (com o plano, em 22/12/2026) e **adotada** (tomada durante a implementação).
Versões consultadas em 22/12/2026 no PyPI e no npm.

## Abertas

### D-02. Tradução do Livro do Jogador

O PHB enviado é uma tradução não oficial. O DMG e o MM são os oficiais em português.

Enquanto não houver resposta, o trabalho segue pela opção A.

- **A. Usar o arquivo atual e identificar a origem em cada citação (recomendada).** O livro está completo e o texto é limpo.
- **B. Trocar pela edição oficial em português, se você a tiver.** Elimina as diferenças de termos.

Trocar depois exige reimportar o livro e conferir as chaves dos registros. Não afeta fichas nem campanhas já salvas, desde que as chaves sejam mantidas.

## Aprovadas

### D-01. Livro dos Monstros

Resolvida em 22/12/2026: Gab enviou o arquivo sem compressão, com cerca de três vezes a resolução. Ele passa a ser a fonte do `mm`, e o comprimido não é mais usado. As linhas de PV bem formadas no OCR simples passaram de 25% para 63% ([dados](SOURCE_COVERAGE.md#livro-dos-monstros)). A leitura dupla e a revisão humana continuam necessárias.

### D-03. Dois arquivos SQLite

Conteúdo dos livros separado dos dados do usuário. Permite reimportar um livro sem risco para as campanhas, mantém os originais somente para leitura e deixa o backup pequeno. Custo: não há chave estrangeira entre os arquivos, e a integridade é conferida pela aplicação.

### D-04. Termos canônicos

Os termos do DMG e do MM oficiais são os canônicos na interface. Os do PHB viram sinônimos na busca e na ligação entre regras. Citações literais mantêm o texto do livro citado.

### D-05. Extração

| Livro | Método |
|---|---|
| PHB | PyMuPDF, com conversão dos glifos de versalete |
| DMG | OCR embutido para texto; novo OCR e revisão nas tabelas |
| MM | OCR e segunda leitura por modelo de visão, com checagens |

PyMuPDF 2.3 usa AGPL-3.0 ou licença comercial. Para uso pessoal não há impedimento. Para distribuir o aplicativo, o pipeline deve ficar como ferramenta separada, ou o PyMuPDF deve ser trocado por pypdfium2 (BSD/Apache). O código de extração ficará atrás de uma interface para permitir a troca.

### D-06. Combate por eventos

Histórico, desfazer, refazer e recuperação saem do mesmo mecanismo. Restringe-se ao combate; o restante do sistema usa tabelas comuns com histórico de alterações.

### D-07. Busca vetorial com sqlite-vec

Substituída por D-38.

Versão 0.1.9, com pacote para Windows, licença MIT/Apache. Mantém tudo em SQLite e evita um segundo banco. O projeto ainda está antes da versão 1.0, por isso fica atrás de uma interface. O volume é pequeno (milhares de trechos), e uma busca exata em memória serve de reserva.

### D-08. Modelo de embeddings

Substituída por D-38 e D-39.

Candidato inicial: `embeddinggemma-300m`. No [MTEB-BR](https://arxiv.org/pdf/2607.04581), um benchmark de português brasileiro, ele fica próximo de modelos muito maiores em recuperação, com 308 milhões de parâmetros. A escolha final sai de um teste com perguntas reais sobre os três livros, na Fase 6, contra pelo menos um concorrente (`bge-m3`).

O modelo de conversa depende da memória e da placa de vídeo do seu computador, e será escolhido na Fase 6.

### D-09. Execução no Windows

Durante o desenvolvimento, FastAPI e Vite separados. Na versão instalada, o FastAPI serve o frontend já compilado e o app abre no navegador ou em uma janela própria. Empacotamento com PyInstaller e instalador. Tauri foi considerado e adiado: acrescenta Rust e a gestão de um processo auxiliar sem benefício imediato.

### D-10. Bibliotecas do frontend

Além do que a especificação pede: React Router (rotas), TanStack Query (dados do servidor), Lucide (ícones), a fonte Cinzel servida localmente e Vitest com Testing Library para testes. As janelas usam o elemento `<dialog>` do navegador, o que dispensou o Radix. Playwright entra quando houver testes de ponta a ponta no repositório. Nada além disso sem uma decisão registrada aqui.

### D-11. Regras da edição correta

- Encontros usam a provisão de XP por personagem com três dificuldades (DMG 2024, p. 114-115). Não há multiplicador por número de monstros.
- Na criação, os aumentos de atributo vêm do antecedente, e não da espécie (PHB, cap. 4).
- Um teste automático impede que tabelas de 2014 entrem como oficiais.

### D-12. Conteúdo dos livros fora do Git

PDFs, textos extraídos, bancos e índices nunca são versionados. Testes que precisam do conteúdo leem os arquivos locais e são ignorados quando eles não existem. Os testes do motor usam valores mínimos com referência de página.

### D-13. Ordem de desenvolvimento

O PHB é importado primeiro, e a Fase 3 começa assim que ele estiver validado. O MM segue em paralelo. Assim a revisão do MM não bloqueia as fichas.

## Adotadas

### D-14. Especificação preservada

O CLAUDE.md enviado está copiado sem alteração em `docs/ESPECIFICACAO.md`. O novo CLAUDE.md do repositório é um resumo operacional. O arquivo original na raiz do projeto não foi alterado.

### D-15. Tipos da interface gerados da API

`scripts/gerar_tipos.py` grava o contrato em `frontend/src/types/`. Um teste do backend falha se ele ficar desatualizado. O gerador roda por `npx` porque ainda não aceita TypeScript 7 como dependência.

### D-16. Restauração sem trocar o arquivo

A restauração copia o backup para dentro do banco aberto, pela API do SQLite. No Windows, trocar um arquivo em uso falharia. Antes, o estado atual é guardado em outro backup; se algo falhar, ele volta.

### D-17. Porta 8765

Evita conflito com a porta 8000, comum em outros programas. Pode ser alterada em `.env`.

### D-18. PyMuPDF só na importação

PyMuPDF dá posição, fonte e áreas pintadas, que são o que separa colunas, tabelas e fichas. A licença é AGPL: serve ao uso pessoal, mas distribuir o aplicativo exigiria abrir o código ou trocar a biblioteca. Por isso ela fica em um único módulo, `ingestion/pdf.py`. Entra em `requirements.txt` para que a pessoa instale tudo de uma vez.

### D-19. Conteúdo por categoria em JSON, por enquanto

`registro.conteudo` é validado por um esquema Pydantic por categoria. As tabelas próprias (magia, criatura e outras) entram quando houver filtros e cálculos que precisem delas, nas Fases 3 e 4. Trechos e vetores ficam para a Fase 6, quando o modelo de embeddings for escolhido.

### D-20. Conferências e correções em `campanhas.db`

`conhecimento.db` pode ser refeito a qualquer momento; decisões da pessoa, não. Cada conferência guarda a impressão digital do conteúdo visto. Uma correção guarda o valor original e só é aplicada enquanto ele for o mesmo. O texto do livro aparece sempre como foi impresso.

### D-21. Imagens das páginas geradas na importação

O aplicativo mostra a página ao lado do texto sem precisar do PDF nem do PyMuPDF. Custa cerca de 90 MB por livro.

### D-22. Divergências do próprio livro não são corrigidas sozinhas

Quando duas partes do livro discordam, o registro mostra as duas leituras e espera a decisão da pessoa.

A pedido de Gab (22/12/2026), a importação resolve as que o próprio livro esclarece em outra página. Cada decisão fica em `conferencias.py`, cita a página, vale só para o valor lido e aparece no registro como nota. O que o livro não esclarece espera a escolha da pessoa, que é registrada no mesmo arquivo. No Livro do Jogador, Gab já decidiu as cinco que restavam.

### D-23. Leitura conferida do Livro do Mestre em arquivo separado

O PDF é digitalizado, e o OCR dele troca números e pula trechos. As correções feitas olhando as páginas ficam em `data/livros/dmg.json.gz`, que contém texto do livro e por isso não entra no Git. O arquivo só vale para o PDF com a mesma soma SHA-256. Sem ele a importação funciona, com mais erros.

### D-24. O papel de cada linha digitalizada vem da imagem

O OCR do PDF não informa fonte. A importação mede a tinta de cada linha (altura, espessura, fundo) e dá a ela uma fonte fictícia. O resto do caminho é o mesmo dos livros com texto nativo, sem dependência nova.

### D-25. Livro dos Monstros fora do escopo por enquanto

Pedido de Gab em 22/12/2026, para concentrar o trabalho nas fichas e na consulta. O Bestiário saiu do menu, e o aplicativo só pede o Livro do Jogador e o do Mestre. O PDF e o que já foi lido ficam guardados fora do repositório. Volta quando Gab pedir.

Encerrada em 23/12/2026, quando Gab pediu o livro inteiro (D-48).

### D-26. Personagem em uma tabela, com ficha e estado em JSON

O plano previa oito tabelas. A ficha é sempre lida e gravada inteira pelo motor, e nada consulta seus pedaços em separado. `ficha` guarda as escolhas e `estado` o que muda no jogo, os dois validados por esquema. Números calculados nunca são gravados. O histórico registra mudanças da ficha e descansos, não cada ponto de dano.

### D-27. Efeitos de características em Python, e não em dados

O texto do livro não traz efeitos em forma que a máquina leia. Cada característica automatizada é uma função curta em `efeitos.py`, ligada ao nome do registro. O que não tem função aparece como texto, com aviso.

### D-28. O motor segue o livro importado

Quando o texto em português difere do que se conhece da edição em inglês, vale o texto importado, e a diferença vai para PROGRESS.md. Exemplo: Acerto Crítico contra quem está com 0 PV dobra o dano (p. 28), confirmado por Gab em 23/12/2026.

### D-29. Multiclasse guarda os níveis de cada classe extra

A ordem dos níveis importa para o pré-requisito, os Pontos de Vida e o dado jogado em cada nível. Por isso `outras_classes` guarda a lista de níveis, e não só a quantidade. O campo é vazio por padrão: fichas antigas continuam válidas, sem migração. Os Dados de Vida gastos passaram a ser contados por tipo de dado; o número único das fichas antigas vira o dado da classe inicial na leitura.

### D-30. A loja usa o preço do livro, e a pessoa pode trocar

Pedido de Gab em 22/12/2026. As ofertas são montadas na leitura a partir dos registros dos dois livros, sem tabela nova. Compra e venda acontecem no servidor, em uma só gravação com o dinheiro, e entram no histórico. O pagamento usa primeiro as Peças de Ouro e devolve troco. "De graça" é uma compra por zero. O livro deixa com o mestre a disponibilidade e o preço, por isso a tela aceita outro valor.

O preço de item mágico é o valor por raridade do Livro do Mestre (p. 216-217). As interpretações estão em RULES_ENGINE.md.

### D-31. Combate reaplica os eventos, sem instantâneos

Detalha a D-06. Um combate longo tem poucas centenas de eventos, e reaplicá-los é rápido, então não há instantâneo periódico nem tabela de combatentes. Desfazer marca o evento como `desfeito`; uma ação nova depois disso marca a fila como `descartado`, sem apagar.

O personagem continua tendo uma só fonte: a ficha. Cada evento leva PV, condições, morte, Exaustão e Concentração para ela. O que muda na ficha por fora entra no combate como evento `ficha`. Quando só os números calculados mudam, como a CA, esse evento não conta para desfazer nem refazer. Depois de encerrado, o combate deixa de acompanhar as fichas.

### D-32. Uma tabela para tudo o que existe na campanha

PNJs, facções, lugares, missões, eventos e aventuras ficam em `entidade`, com os campos de cada tipo em JSON, em vez de uma tabela por tipo. São textos que a pessoa escreve, sem cálculo, e as relações precisam ligar qualquer tipo a qualquer outro.

A lista `CAMPOS` é a fonte única: valida o que chega, monta os formulários e diz o que é público. A visão dos jogadores é uma rota própria, que filtra pela visibilidade na consulta e devolve modelos próprios. Uma relação só aparece quando ela e os dois lados estão liberados. Tudo começa escondido.

### D-33. Tabelas de sorteio lidas do livro, só quando completas

As tabelas vêm do livro importado, sem cópia no código. Uma tabela só é oferecida se os seus resultados cobrem o dado inteiro, sem falta nem repetição; uma leitura ruim some da lista em vez de sortear errado. As tabelas curtas de que o cálculo de tesouro depende ficam em `rules_engine/tesouro.py` e são comparadas com o livro nos testes.

O alinhamento de um PNJ não tem tabela no livro. Quando a pessoa não escolhe, qualquer um dos nove pode sair, e a tela diz que foi "sorteado sem tabela".

Na lealdade, o livro diz "10 ou mais" e "entre 1 e 10". O 10 fica na faixa de cima.

### D-34. Bastião em JSON, com um registro por turno

O plano previa seis tabelas. O bastião é sempre lido e gravado inteiro pelo motor, como a ficha (D-26), e por isso o estado fica em JSON. Cada turno vira uma linha em `bastiao_turno`, que guarda o que foi pedido e o que aconteceu, com os dados jogados. Um evento que pede escolha segura o próximo turno até a resposta.

As ordens são escritas em Python e comparadas com o livro nos testes. A pessoa confere custo e prazo antes de gastar, e pode trocar os dois pelo que combinou com o Mestre. As interpretações estão em RULES_ENGINE.md.

Itens criados pela mesa ficam em `homebrew`. Uma variante copia os dados do original e guarda a chave dele; o registro do livro não muda.

### D-35. Viagens e perseguições em JSON, armadilhas como homebrew

Viagem e perseguição são lidas e gravadas inteiras pelo motor, como o bastião (D-34). A perseguição é curta e desfaz com cópias do estado anterior, até 30; o combate continua com eventos (D-31), porque mexe na ficha.

A posição na perseguição é um número em uma linha, contado do ponto de partida. O livro só usa a distância entre os participantes, e um mapa não mudaria nenhuma regra.

Armadilhas criadas pela mesa ficam em `homebrew`, como os itens. A tabela da p. 55 sugere os números, e a pessoa pode mudar todos.

Na interface, as edições de uma mesma viagem, perseguição ou bastião são enviadas uma de cada vez. Duas juntas gravariam o estado inteiro uma por cima da outra.

### D-36. Calendário com dias contados e geradores só com o livro

Cada dia é um número contado desde o ano 0, e a data é calculada a partir dele. Somar dias, repetir datas e achar a fase da lua viram contas simples. Quando a mesa muda o tamanho de um mês, as datas são convertidas para continuar no mesmo dia do mês.

O calendário comum não vem do livro e aparece assim na tela. Mudar qualquer parte do de Greyhawk também tira dele o selo do livro, menos dizer o dia da lua cheia.

Os geradores juntam tabelas do Livro do Mestre e não completam o que falta. O livro não tem nomes de vilas nem mapa sorteado de masmorra, por isso o nome é escrito pela pessoa e o mapa não é desenhado.

### D-37. Regra da casa é uma entidade da campanha

A regra da casa usa a tabela `entidade`, com o tipo `regra`. Assim já tem lixeira, histórico, relações e o filtro da visão dos jogadores. O campo `registro` guarda a chave do livro que ela muda; o registro continua igual e só ganha um aviso ao lado.

Ela não altera cálculos. Uma regra escrita em texto livre não pode ser aplicada com segurança, e o motor segue o livro.

### D-38. Busca do assistente por palavras, sem embeddings

Substitui D-07 e D-08. O plano era juntar busca textual e vetorial. Com 125 perguntas de resposta conhecida (`backend/avaliacao/perguntas.tsv`), a busca por palavras deixou o trecho certo entre os 5 primeiros em 118 (94%), acima dos 90% pedidos. Ela responde em milésimos de segundo, não baixa nada e funciona em qualquer computador.

Os embeddings pediriam um segundo modelo na memória e minutos de preparação em um PC sem placa de vídeo. Ficam para quando houver perguntas reais que a busca não resolva. As sete que faltam estão no resultado de `python -m avaliacao`.

O número tem um limite: a lista de termos da mesa foi escrita olhando parte dessas perguntas. Perguntas novas, feitas por outra pessoa, são o teste que falta.

### D-39. Modelos locais por perfil de computador

Um PC fraco não pode ficar sem o assistente. O aplicativo lê a memória e a placa de vídeo e sugere um de quatro perfis, que a pessoa pode trocar:

| Perfil | Modelo | Sugerido para |
|---|---|---|
| Só os livros | nenhum | menos de 7 GB de memória |
| Leve | `ministral-3:3b` (3,0 GB) | 8 GB de memória |
| Médio | `qwen3.5:4b-q4_K_M` (3,3 GB) | 12 GB de memória ou mais, ou placa de 6 a 8 GB |
| Alto | `qwen3.5:9b-q4_K_M` (6,6 GB) | placa de 10 GB ou mais |

Medidos em 4 núcleos, sem placa de vídeo, com 14 perguntas com resposta e 8 sem:

| Modelo | Dado certo | Citou o trecho certo | Recusou o que não está nos livros | Tempo por resposta | Memória |
|---|---|---|---|---|---|
| `qwen3.5:4b-q4_K_M` | 12 de 14 | 13 de 14 | 8 de 8 | 23,8 s | 4,2 GB |
| `ministral-3:3b` | 12 de 14 | 12 de 14 | 7 de 8 | 21,7 s | 3,8 GB |
| `granite4.1:3b` | 13 de 14 | 10 de 14 | 3 de 8 | 22,0 s | não medida |
| `qwen3.5:2b-q4_K_M` | 11 de 14 | 12 de 14 | 2 de 8 | 15,3 s | 2,6 a 3,0 GB |

A memória é a da primeira resposta e cresce um pouco até a renovação. O "dado certo" é conferido por palavras, por isso não pega uma resposta certa misturada com um erro. O que decidiu foi a recusa: o Granite e o Qwen de 2B inventam quando o livro não responde, o que a regra 1 proíbe. São poucas perguntas, e o perfil Alto não foi medido.

O modo de pensar antes de responder fica desligado, porque multiplica o tempo.

O Ollama guarda cada pergunta na memória, até 8 GB. No modelo de 4B são cerca de 200 MB por pergunta, e depois de umas 25 o processo passou de 11 GB e foi encerrado pelo sistema. Por isso o aplicativo tira o modelo da memória a cada 5 respostas; carregar de novo leva de 3 a 5 segundos.

### D-40. Criação com IA como sugestão

O modelo recebe os campos da campanha como formato obrigatório, e nada é gravado até a pessoa revisar e guardar. Espécie e alinhamento só aceitam opções do Livro do Jogador, porque os modelos pequenos inventavam os dois. Blocos de estatísticas, níveis e situação ficam de fora: são regra ou andamento do jogo.

O modelo escreve primeiro uma frase com o pedido do mestre, que é descartada. Sem ela, "uma ferreira" virava jardineira. Cada campo tem limite de tamanho, para não passar de um ou dois minutos sem placa de vídeo.

### D-41. Conversa com PNJ sem o que é do mestre

O modelo não recebe o segredo do PNJ, as relações só do mestre nem as descrições delas, a menos que o mestre marque a permissão naquela conversa. Notas do mestre, estatísticas e páginas ocultas da campanha nunca vão. Pedir ao modelo que guarde um segredo não garante nada; não enviar garante. Motivação, objetivos e medos vão, porque guiam a atitude, e por isso podem aparecer na fala: o mestre lê antes de dizer à mesa.

A conversa só entra no histórico do PNJ quando a pessoa guarda. O resumo da sessão usa apenas o que foi anotado, revelado e entregue, com limite de frases conforme o tamanho das anotações, e aponta nomes e números que não estavam nelas. Ele não percebe outros enfeites do modelo, mais comuns no perfil Leve.

### D-42. Lembretes de combate pelo motor, e não pela IA

As sugestões de turno foram feitas com IA e descartadas. Mesmo presa às ações e aos alvos do combate, ela justificava com regras erradas nos dois modelos testados, como atacar para ganhar movimento e se levantar. Isso contraria a regra 1 e levava cerca de 35 segundos por turno.

No lugar, `rules_engine/tatica.py` lista o que as regras mudam no turno: condições de quem age e dos alvos, Concentração, aliado morrendo e tipos de dano. Cada lembrete traz a página, sai na hora e funciona sem IA. O combate não guarda posições, então o que depende de distância é dito no texto.

### D-43. Backup automático que nunca apaga

Ao abrir e a cada hora, o aplicativo faz um backup se algo mudou e o último tem mais de 24 horas (`DND_BACKUP_HOURS`; 0 desliga). Os antigos ficam: a regra 11 proíbe apagar dados sem confirmação, e cada arquivo tem poucos megabytes. A tela de Configurações mostra os seis mais novos e o resto a pedido.

### D-44. Edições seguidas em uma linha do histórico

A tela salva a cada pausa de quem digita, e cada gravação repetia o texto inteiro no histórico. Uma nota de 50 mil letras editada por uma hora podia passar de 100 MB. Agora as edições dos mesmos campos feitas em até 5 minutos dividem uma linha, com o valor de antes da primeira. Compras, descansos, exclusões e correções da biblioteca continuam com uma linha cada.

### D-45. Pacote do Windows com o Python dentro

`scripts/empacotar.py` monta uma pasta com o Python 3.13 do pacote oficial no NuGet, conferido por SHA-256, as bibliotecas do `requirements.txt` e a interface compilada. Foi preferido a PyInstaller porque não empacota o código em um executável que antivírus costumam barrar, e porque dá para montar no Linux. O PyMuPDF precisa de `msvcp140.dll`, que um Windows limpo não tem; ela vem do pacote `msvc-runtime`, só na montagem.

O instalador é feito com Inno Setup, por usuário, sem senha de administrador. Os dados ficam em `%LOCALAPPDATA%\DnD Master Assistant`, fora da pasta do programa, para sobreviver a atualizações e à desinstalação. Uma pasta `data` ao lado do programa tem preferência, para quem usa em pendrive. O instalador não tem assinatura digital, que é paga.

### D-46. Interface sem divisão em partes

O aplicativo inteiro tem 678 kB (194 kB compactados) e vem do próprio computador. Com o processador 6 vezes mais lento, a primeira tela abre em cerca de meio segundo e as outras em um quarto. Dividir o código traria erros ao atualizar com a página aberta, sem ganho perceptível.

### D-47. Livro do Mestre sem o arquivo de correções

Com `dmg.json.gz`, uma falha de leitura é erro do programa e interrompe a importação do livro. Sem ele, o que o OCR estragou fica de fora e vira aviso, e os registros são procurados no livro todo, porque os títulos de capítulo não são confiáveis. A pessoa é avisada de que o livro está incompleto. O arquivo tem texto do livro, por isso não vai no pacote nem no repositório.

### D-48. Livro dos Monstros pela transcrição conferida

Gab pediu o livro inteiro em 23/12/2026, o que encerra a D-25. O PDF tem só fotos curvas, e reconhecer o texto no computador de quem usa levaria horas e deixaria números errados. O texto foi lido antes, por dois programas de OCR, conferido com as fotos e guardado em `mm.json.gz`. A importação lê esse arquivo e tira do PDF só as imagens das páginas. Ele contém texto do livro: não vai ao repositório nem ao pacote, e é entregue à parte. Sem ele, a importação explica o que falta e não grava nada.

O PDF não tem uma soma única que sirva de prova: outra cópia do mesmo livro é aceita, com aviso. Ele é reconhecido por ter 391 páginas e nenhum texto.

As fichas passam pelas contas do próprio livro (p. 7-10) e são comparadas com o índice (p. 3-4) e as listas do apêndice B. Doze divergências são do livro impresso, e não da leitura. Quando o livro mostra qual é o número certo, vale esse; quando não mostra, vale o impresso. As duas situações aparecem como nota no registro. Nenhuma ficha é marcada como `validado`: isso continua sendo de uma pessoa.

No combate e no Bestiário, um animal que está no Livro do Jogador e no dos Monstros aparece uma vez, com a ficha do segundo. A biblioteca mantém os dois. "Agarrado", nas fichas, vira "Imobilizado", o nome da condição no Livro do Jogador importado (D-04).

Usos por dia, recarga e ações lendárias viram contadores ao entrar no combate. O número é o de fora do covil, e o do covil fica no nome. As ações lendárias voltam no início do turno da criatura. O dado da recarga é da mesa: o aplicativo lembra de jogar e a pessoa marca.
