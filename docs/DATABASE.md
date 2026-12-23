# Banco de dados

Status: esquema aprovado. As outras tabelas entram com seus módulos. Criadas até agora:

- `campanhas.db`: `campanha`, `historico` (migração 0001), `revisao` e `correcao` (migração 0002).
- `conhecimento.db`: `livro`, `pagina`, `secao`, `registro`, `pendencia` e o índice FTS5 `busca`. A versão do formato fica em `PRAGMA user_version`; se ela mudar, basta importar de novo.

Diferenças em relação ao plano abaixo, explicadas em D-19: os campos por categoria ficam em `registro.conteudo` até que um filtro precise de coluna própria, `busca` substitui `trecho_fts`, e `trecho` e `trecho_vetor` não existem, porque os trechos ficam em memória (D-38).

## Regras gerais

- SQLite em modo WAL, chaves estrangeiras ligadas, acesso por SQLAlchemy.
- Tipos compatíveis com PostgreSQL: UUID em texto, datas em UTC, JSON validado por Pydantic.
- Coluna própria para o que é filtrado, ordenado ou calculado. JSON para estruturas aninhadas que só são lidas em conjunto.
- Dois arquivos, sem chave estrangeira entre eles. A ligação usa a `chave` estável do registro, por exemplo `mm:criatura:aranha-gigante`.
- Medidas no sistema métrico, como nos livros. Dinheiro em peças de cobre, como inteiro.

## `conhecimento.db`

### Proveniência

| Tabela | Campos principais |
|---|---|
| `livro` | `codigo` (phb, dmg, mm), título, edição, `origem_traducao`, `sha256`, páginas, `deslocamento_pagina` |
| `pagina` | livro, `pagina_pdf`, `pagina_impressa`, tipo, método de extração, confiança, texto |
| `secao` | livro, seção-mãe, título, nível, página inicial e final |
| `trecho` | seção, texto, página inicial e final, tokens |
| `trecho_fts` | tabela virtual FTS5, sem acentos |
| `trecho_vetor` | tabela virtual sqlite-vec, com modelo e dimensão |
| `execucao_importacao` | versão do pipeline, início, fim, resultado, relatório |

### Registro comum

Toda entidade extraída tem uma linha em `registro`:

| Campo | Uso |
|---|---|
| `id`, `chave` | identificador interno e chave estável |
| `nome`, `nome_normalizado` | exibição e busca |
| `categoria` | magia, criatura, item_magico, classe, talento, condicao, regra... |
| `livro_id`, `edicao`, `secao_id` | origem |
| `pagina_impressa`, `pagina_pdf` | referência citável e localização no arquivo |
| `natureza` | regra, regra_opcional, orientacao, tabela |
| `conteudo` | JSON validado pelo esquema da categoria |
| `status_validacao`, `confianca` | ver ARCHITECTURE.md |
| `versao_extrator` | reprodutibilidade |

`registro_alias` guarda nomes alternativos. `registro_relacao` guarda ligações, como magia que aplica condição. `pendencia` guarda cada checagem que falhou, com campo, valor lido e valor esperado.

### Tabelas por categoria

| Tabela | Colunas além de `registro` |
|---|---|
| `magia` | círculo, escola, tempo, alcance, componentes V/S/M, custo do material, duração, concentração, ritual, salvaguarda, tipo de ataque, dano, cura, escalonamento |
| `magia_classe` | magia, classe |
| `classe`, `subclasse` | dado de vida, atributos primários, salvaguardas, tipo de conjuração, nível da subclasse |
| `progressao_classe` | classe, nível, bônus de proficiência, colunas específicas em JSON |
| `caracteristica` | dono (classe, subclasse, espécie, talento), nível, texto, efeitos, recurso e recarga |
| `especie`, `antecedente`, `talento` | traços; atributos, talento e perícias do antecedente; categoria e pré-requisitos do talento |
| `equipamento` | tipo, custo, peso, dano, propriedades, maestria, CA, requisito de Força |
| `item_magico` | categoria, raridade, sintonização e requisito, cargas, recarga, maldição, senciência, efeitos |
| `criatura` | tamanho, tipo, rótulos, alinhamento, CA, iniciativa, PV, fórmula de PV, seis atributos, seis salvaguardas, ND, XP, BP, sentidos, idiomas |
| `criatura_deslocamento`, `criatura_defesa`, `criatura_habitat` | uma linha por valor, para os filtros |
| `criatura_acao` | seção (traço, ação, bônus, reação, lendária), nome, texto, bônus de ataque, dano, CD, uso, recarga |
| `criatura_covil` | efeitos regionais e alterações de XP ou usos no covil |
| `instalacao_bastiao` | nível, pré-requisito, espaço, ordens, contratados, efeitos |
| `tabela_oficial`, `tabela_linha` | dado, faixa mínima e máxima, resultado |
| `parametro_regra` | nome, chave (como nível), valor: XP por nível, provisão de XP, espaços de magia |

Uma tabela oficial só é usada em sorteio se as faixas cobrirem o dado inteiro, sem buracos nem sobreposição.

## `campanhas.db`

### Conteúdo próprio e correções

| Tabela | Uso |
|---|---|
| `homebrew` | tipo (item mágico ou armadilha), nome, `dados` (JSON), `derivado_de` com a chave do original e exclusão |
| `correcao` | chave, campo, valor original, valor corrigido, motivo, data |
| `revisao` | chave, decisão (`validado` ou `rejeitado`), observação e `impressao_digital` do conteúdo conferido |
| `favorito`, `configuracao` | preferências |

Uma variante é sempre uma cópia em `homebrew`. O original fica em um banco aberto só para leitura.

### Personagens

| Tabela | Uso |
|---|---|
| `personagem` | nome, jogador, campanha, `ficha` (JSON), `estado` (JSON), datas e exclusão |

- `ficha`: nível, XP, classe, subclasse, `outras_classes` (classe, subclasse e níveis do personagem ganhos nela), espécie, antecedente, atributos base, `escolhas` (uma lista por vaga, como `classe.pericias`), PV jogados, inventário, moedas, ajustes e textos. Cada item do inventário pode trazer `chave` (registro do livro), `base` (item comum em que o mágico é feito, ou a magia do pergaminho), `variante` (`+1`, por exemplo) e `sintonizado`.
- `estado`: PV, temporários, Dados de Vida, espaços e recursos gastos, morte, condições, exaustão, Concentração e Inspiração. `pv_atual` vazio quer dizer PV cheio.

Os esquemas estão em `app/schemas/personagem.py` (D-26). Valores derivados, como CA e bônus de ataque, são calculados pelo motor e não são gravados. As mudanças da ficha vão para `historico`.

### Campanhas

| Tabela | Uso |
|---|---|
| `campanha` | nome, descrição, cenário, notas do mestre, exclusão |
| `entidade` | PNJ, facção, lugar, missão, evento, aventura ou regra da casa: tipo, nome, resumo, `dados` (JSON), `renome` (JSON), `lealdade`, notas, visibilidade |
| `relacao` | entidade de origem, verbo, destino (entidade ou personagem), descrição, visibilidade |
| `sessao` | número, título, data, situação, `dados` (JSON: objetivos, cenas, pistas, recompensas, registro), resumo, notas, visibilidade |

Os personagens e combates apontam para a campanha. Visibilidade: `mestre` (padrão) ou `grupo`. Os campos de cada tipo e quais deles são públicos ficam em `CAMPOS`, em `app/schemas/entidade.py` (D-32).

Ainda previsto: o que cada PNJ sabe com grau de certeza.

### Encontros e combate

| Tabela | Uso |
|---|---|
| `combate` | nome, campanha, situação e rodada para a lista, exclusão |
| `combate_evento` | sequência, tipo, dados e situação: `ativo`, `desfeito` ou `descartado` |
| `criatura` | criatura digitada pela pessoa: nome, `dados` (JSON), exclusão |

O estado do combate não é gravado: resulta dos eventos ativos (D-31). O evento `adicionar` guarda uma cópia das estatísticas, e por isso uma correção na criatura não muda um combate em andamento. O evento `ficha` registra o que mudou na ficha do personagem fora do combate. Os esquemas estão em `app/schemas/combate.py`.

### Bastiões

| Tabela | Uso |
|---|---|
| `bastiao` | dono (personagem), nome, descrição, `estado` (JSON), exclusão |
| `bastiao_turno` | número, ordens, resultados e eventos do turno, custo, renda e anotações |

O estado traz instalações com o trabalho em andamento, obras, defensores, depósito e muralha. O esquema é `Bastiao`, em `app/rules_engine/bastiao.py` (D-34).

### Calendário

| Tabela | Campos principais |
|---|---|
| `calendario` | campanha (uma só), `estado` (JSON) com meses, semana, estações, luas, data de hoje, datas marcadas e passagens de tempo |

O esquema é `Calendario`, em `app/rules_engine/calendario.py` (D-36).

### Viagens e perseguições

| Tabela | Campos principais |
|---|---|
| `viagem` | campanha, nome, `estado` (JSON) com viajantes, suprimentos e estágios, exclusão |
| `perseguicao` | campanha, nome, `estado` (JSON) com participantes, rodada e registro, `anteriores` com os últimos 30 estados para desfazer, exclusão |

Os esquemas são `Viagem` e `Perseguicao`, em `app/rules_engine/` (D-35).

### IA e auditoria

A conversa com o assistente vive só na aba do navegador, e a sugestão da IA só vira registro quando a pessoa guarda, por isso não há tabelas para elas. A escolha de modelo fica em `data/assistente.json`, porque vale para o computador e não para as campanhas.

`historico` guarda entidade, ação, campos antes, campos depois e data. Edições seguidas dos mesmos campos dividem uma linha (D-44). O autor entra com o modo multiplayer.

## Migrações e backup

- Alembic apenas em `campanhas.db`. `conhecimento.db` é recriado quando o esquema muda.
- Backup automático antes de migrar. A migração é testada em uma cópia de banco da versão anterior.
- O backup leva `campanhas.db` e os anexos. `conhecimento.db` pode ser refeito a partir dos PDFs.
