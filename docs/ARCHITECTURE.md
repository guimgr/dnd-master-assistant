# Arquitetura

Status: aprovada em 22/12/2026. O que existe de fato está em [PROGRESS.md](PROGRESS.md).
As razões de cada escolha estão em [DECISIONS.md](DECISIONS.md); os códigos `D-xx` apontam para lá.

## Visão geral

```text
Navegador ou janela do app (React)
        │  HTTP em 127.0.0.1 
        ▼
API FastAPI ──► serviços ──► repositórios ──► campanhas.db    (dados do usuário)
                  │                      └──► conhecimento.db (livros, só leitura)
                  ├──► motor de regras (Python puro, sem banco e sem rede)
                  └──► camada de IA (opcional) ──► Ollama

PDFs ──► pipeline de importação (processo separado) ──► conhecimento.db
```

Regras de dependência, verificadas por teste automático na Fase 1:

1. `rules_engine` não importa banco, API nem IA.
2. `ai` lê por meio dos serviços e só grava depois de confirmação do usuário.
3. O aplicativo funciona por completo com a IA desligada, exceto as telas do assistente.
4. O pipeline é o único componente que escreve em `conhecimento.db`.

## Dois bancos separados (D-03)

| Banco | Conteúdo | Ciclo de vida |
|---|---|---|
| `conhecimento.db` | Texto, registros estruturados, índices e vetores dos três livros | Recriado pelo pipeline. Aberto somente para leitura pelo app |
| `campanhas.db` | Fichas, campanhas, combates, homebrew, correções manuais, configurações | Migrado com Alembic e incluído nos backups |

Reimportar um livro nunca toca nos dados do usuário. As correções manuais ficam em `campanhas.db` e são reaplicadas após cada importação.

## Pipeline de importação

Ferramenta de linha de comando independente: `python -m ingestion`, ou `importar_livros.bat`. Lê os PDFs de `data/livros`, grava em `conhecimento.db` e gera as imagens em `data/paginas/<livro>/`. O PHB leva menos de um minuto, então as etapas rodam em sequência, sem arquivos intermediários. O texto do MM vem pronto em `mm.json.gz` (D-48).

| Módulo | Papel |
|---|---|
| `pdf.py` | Único que usa o PyMuPDF. Entrega linhas, fontes e áreas pintadas |
| `texto.py`, `layout.py` | Hifenização, ordem de leitura, parágrafos, tabelas e quadros |
| `estrutura.py`, `fichas.py` | Árvore de seções; fichas de criatura e suas contas |
| `phb/` | Tipografia, registros e checagens próprias do Livro do Jogador |
| `mm/` | Leitura da transcrição, fichas, checagens e divergências do Livro dos Monstros |
| `gravacao.py` | Troca só as linhas do livro importado |

O aplicativo nunca importa este pacote, e um teste garante isso. As etapas planejadas para os três livros:

| Etapa | Entrada e saída | Observação vinda da análise |
|---|---|---|
| 1. Identificar | PDF para manifesto (SHA-256, edição, páginas) | Edição lida da página de créditos, nunca do nome do arquivo |
| 2. Classificar páginas | texto nativo, OCR embutido ou só imagem | Um método por livro, com exceções por página |
| 3. Extrair | página para blocos com posição, fonte e confiança | PHB: texto nativo. DMG: camada de OCR existente e novo OCR nas tabelas. MM: transcrição conferida, feita fora do aplicativo |
| 4. Normalizar | blocos para texto limpo | Conversão dos glifos `U+F7xx` do PHB, colunas, hifenização, capitulares, cabeçalhos |
| 5. Segmentar | texto para árvore de capítulos e seções | Usa tamanho e fonte no PHB, sumário conferido no DMG e no MM |
| 6. Estruturar | seções para registros tipados (Pydantic) | Um extrator por categoria |
| 7. Validar | registros para status e pendências | Ver abaixo |
| 8. Indexar | registros para FTS5 e vetores | |
| 9. Relatar | cobertura por livro e categoria | Falha se faltar um registro esperado |

### Validação

| Status | Significado | Uso no aplicativo |
|---|---|---|
| `extraido` | Lido da página, sem conferência | Visível com aviso; fora dos cálculos automáticos |
| `consistente` | Passou em todas as checagens automáticas | Usável, com selo "não revisado" |
| `validado` | Conferido por uma pessoa contra a imagem da página | Usável sem ressalva |
| `rejeitado` | Leitura comprovadamente errada | Oculto e na fila de revisão |

Um número vindo de OCR nunca chega a `validado` sem revisão humana.

Checagens automáticas de um bloco de estatísticas:

- PV médio igual à fórmula de dados mais o bônus.
- Modificador igual a `piso((atributo - 10) / 2)`.
- Salvaguarda igual ao modificador, com ou sem bônus de proficiência.
- ND, XP e BP coerentes com as tabelas do MM, p. 8.
- Valor de iniciativa igual a 10 mais o modificador de iniciativa.
- Dano médio igual à fórmula de dados.
- Nome e página presentes no índice de blocos do MM, p. 3-4.
- Leitura dupla: dois métodos independentes precisam concordar em cada número.

Exceção legítima às regras acima vira pendência de revisão, e não correção automática.

A tela de revisão mostra a imagem da página ao lado dos campos, com os campos suspeitos em destaque.

`consistente` vale para classes, antecedentes, talentos, magias e criaturas do PHB e do MM e para itens mágicos e instalações de bastião do DMG, comparados com listas ou contas do próprio livro. As outras categorias ficam em `extraido`, porque não há segunda fonte para comparar. Uma conferência humana vale enquanto o conteúdo do registro não mudar; se uma nova importação o mudar, ela é pedida de novo.

## Motor de regras

Pacote Python puro. Recebe um estado imutável e devolve um resultado com o rastro do cálculo:

```python
Resultado(
    valor=17,
    parcelas=[
        Parcela("Base da armadura", 14, Ref("phb", ...)),
        Parcela("Modificador de Destreza", 2, Ref("phb", ...)),
        Parcela("Ajuste: anel do mestre", 1),
    ],
)
```

- **Efeitos.** Cada característica automatizada é uma função em `efeitos.py`, ligada ao nome do registro (D-27).
- **Efeitos não automatizáveis** ficam como texto. O sistema declara que não os calculou.
- **Regras como dados.** Tabelas de nível, magias e equipamento vêm de `conhecimento.db`.
- **Ajustes manuais** entram como parcela própria, com o motivo escrito pela pessoa.
- **Dados** são jogados na tela ou digitados; o motor só recebe o resultado.
- **Disponibilidade explicada.** As validações devolvem o motivo ("requer Força 13; você tem 11"), usado pelo criador de personagens.

O que é calculado está em RULES_ENGINE.md.

## Combate

O combate é uma sequência de eventos (`dano`, `passar_turno`, `efeito`). O estado atual resulta da aplicação dos eventos por `rules_engine/batalha.py`. Dados jogados chegam prontos no evento, por isso o resultado é sempre o mesmo. Isso fornece histórico, desfazer, refazer e recuperação após falha com o mesmo mecanismo (D-06).

## Busca e IA

1. Na primeira pergunta, `ai/trechos.py` divide os livros em trechos de até 1.100 caracteres, cada um com a sua página. Uma tabela cortada repete o cabeçalho. Tudo fica em memória e é refeito só quando os livros são importados de novo.
2. `ai/lexico.py` procura por palavras (BM25), com peso maior para o título, os nomes que a mesa usa ("agarrar" para "imobilizar") e tolerância a erro de digitação. Não usa IA (D-38).
3. Registros rejeitados pela pessoa ficam de fora, e as correções dela vão junto do trecho. Com uma campanha escolhida, as regras da casa que estão valendo também entram, identificadas.
4. O perfil do computador (`ai/perfis.py`) define o modelo, quantos trechos vão e o tamanho do contexto.
5. O modelo responde citando o número do trecho. O servidor retira citações de trechos que não existem, troca o número por livro e página e avisa quando a resposta não cita nada ou traz um número que não está nos trechos (`ai/consultor.py`).

Sem trecho que sustente a resposta, o assistente diz que não encontrou a regra. Sem o Ollama ou sem o modelo, ele mostra os trechos.

**Criação.** O modelo recebe o pedido, a campanha e os nomes e resumos mais recentes dela, e preenche os campos de um PNJ, lugar, facção, missão, aventura ou evento. A resposta é uma sugestão na tela. A pessoa edita e guarda pelo mesmo caminho das outras páginas da campanha.

**Fornecedores.** A interface `ai/fornecedor.py` (`gerar`, `gerar_estruturado`, `modelos`, `baixar`, `liberar`) tem o Ollama como primeira implementação, e só aceita um Ollama deste computador. APIs externas não existem, porque usá-las enviaria trechos dos livros e da campanha para fora.

**Sigilo do mestre.** O filtro de visibilidade é aplicado na consulta ao banco, antes de montar o contexto. O modelo que interpreta um PNJ recebe apenas o que esse PNJ sabe; não depende de instrução no prompt.

## Frontend

- Organização por funcionalidade em `features/`, com os tipos gerados do OpenAPI do backend.
- Estado do servidor com TanStack Query. Estado local só onde for necessário, a começar pelo combate.
- Barra lateral com os itens da especificação. A biblioteca abre por cima de qualquer tela com Ctrl+K. As telas de sessão e combate têm um modo focado, com busca global por atalho.
- Tema claro e escuro por variáveis CSS. A identidade medieval fica em molduras e títulos; tabelas e números usam fonte neutra.
- Todo dado oficial mostra livro e página. Homebrew, sugestão da IA e conteúdo não revisado têm selos diferentes.

## Segurança

- O servidor escuta apenas em `127.0.0.1`, com verificação de `Origin`. Acesso em rede é etapa futura e exigirá autenticação.
- Chaves de API no Gerenciador de Credenciais do Windows, fora do banco e dos logs.
- Backup pela API de backup do SQLite, antes de cada migração e uma vez por dia de uso (D-43).
- No Windows, o pacote traz o próprio Python e guarda os dados em `%LOCALAPPDATA%` (D-45).
- Exclusão lógica com lixeira para entidades importantes.

## Estrutura de diretórios

A da especificação, com três ajustes:

- `backend/ingestion/`: o pipeline, fora de `app/`.
- `backend/app/rules_engine/`: sem dependências de outros módulos do app.
- `docs/ESPECIFICACAO.md`: o CLAUDE.md original, preservado na íntegra.

`data/`, `*.pdf`, `*.db` e `.env` ficam no `.gitignore` desde o primeiro commit.
