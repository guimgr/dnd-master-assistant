# Decisões técnicas

Estados: **proposta** (vale se você aprovar o plano), **aberta** (depende de você), **adotada**.
Versões consultadas em 22/12/2026 no PyPI e no npm.

## Abertas

### D-01. Livro dos Monstros

O arquivo atual tem cerca de 72 dpi, e só 1 em cada 4 linhas de PV sai bem formada no OCR ([dados](SOURCE_COVERAGE.md#livro-dos-monstros)).

- **A. Trocar pelo arquivo sem compressão (recomendada).** Reduz a revisão manual e o risco de número errado.
- **B. Seguir com o atual.** Leitura dupla, checagens aritméticas e revisão humana das divergências.

As duas opções usam o mesmo código. As fases 1 a 3 não dependem desta escolha.

### D-02. Tradução do Livro do Jogador

O PHB enviado é uma tradução não oficial. O DMG e o MM são os oficiais em português.

- **A. Usar o arquivo atual e identificar a origem em cada citação (recomendada).** O livro está completo e o texto é limpo.
- **B. Trocar pela edição oficial em português, se você a tiver.** Elimina as diferenças de termos.

Trocar depois exige reimportar o livro e conferir as chaves dos registros. Não afeta fichas nem campanhas já salvas, desde que as chaves sejam mantidas.

## Propostas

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

Versão 0.1.9, com pacote para Windows, licença MIT/Apache. Mantém tudo em SQLite e evita um segundo banco. O projeto ainda está antes da versão 1.0, por isso fica atrás de uma interface. O volume é pequeno (milhares de trechos), e uma busca exata em memória serve de reserva.

### D-08. Modelo de embeddings

Candidato inicial: `embeddinggemma-300m`. No [MTEB-BR](https://arxiv.org/pdf/2607.04581), um benchmark de português brasileiro, ele fica próximo de modelos muito maiores em recuperação, com 308 milhões de parâmetros. A escolha final sai de um teste com perguntas reais sobre os três livros, na Fase 6, contra pelo menos um concorrente (`bge-m3`).

O modelo de conversa depende da memória e da placa de vídeo do seu computador, e será escolhido na Fase 6.

### D-09. Execução no Windows

Durante o desenvolvimento, FastAPI e Vite separados. Na versão instalada, o FastAPI serve o frontend já compilado e o app abre no navegador ou em uma janela própria. Empacotamento com PyInstaller e instalador. Tauri foi considerado e adiado: acrescenta Rust e a gestão de um processo auxiliar sem benefício imediato.

### D-10. Bibliotecas do frontend

Além do que a especificação pede: TanStack Query (dados do servidor), um componente acessível de base (Radix) e Vitest com Playwright para testes. Nada além disso sem uma decisão registrada aqui.

### D-11. Regras da edição correta

- Encontros usam a provisão de XP por personagem com três dificuldades (DMG 2024, p. 114-115). Não há multiplicador por número de monstros.
- Na criação, os aumentos de atributo vêm do antecedente, e não da espécie (PHB, cap. 4).
- Um teste automático impede que tabelas de 2014 entrem como oficiais.

### D-12. Conteúdo dos livros fora do Git

PDFs, textos extraídos, bancos e índices nunca são versionados. Testes que precisam do conteúdo leem os arquivos locais e são ignorados quando eles não existem. Os testes do motor usam valores mínimos com referência de página.

### D-13. Ordem de desenvolvimento

O PHB é importado primeiro, e a Fase 3 começa assim que ele estiver validado. O MM segue em paralelo. Assim o problema de D-01 não bloqueia as fichas.

## Adotadas

### D-14. Especificação preservada

O CLAUDE.md enviado está copiado sem alteração em `docs/ESPECIFICACAO.md`. O novo CLAUDE.md do repositório é um resumo operacional. O arquivo original na raiz do projeto não foi alterado.
