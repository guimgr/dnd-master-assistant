# Roteiro

Cada fase termina com algo utilizável e com critérios verificáveis. Uma fase só é considerada pronta quando todos os critérios passam.

## Dependências

```text
Fase 1 Fundação
  └─ Fase 2 Base de conhecimento
       ├─ 2A PHB ──► Fase 3 Regras e fichas ──┐
       ├─ 2B DMG ──► encontros, itens, bastiões ├─► Fase 5 ─► Fase 6 ─► Fase 7
       └─ 2C MM (pausada) ──► Fase 4 ─────────┘
```

A 2C está pausada por decisão de Gab em 22/12/2026 (D-25). A parte da Fase 4 que depende do bestiário espera junto; o combate entre personagens e criaturas digitadas não depende dela.

A busca textual da Fase 2 já entrega consulta de regras sem IA.

## Fase 0. Análise das fontes

- [x] Inspecionar os três PDFs e confirmar as edições
- [x] Medir a qualidade da extração e procurar conteúdo ausente
- [x] Relatório de cobertura, arquitetura e esquema de dados
- [x] Aprovação do plano (22/12/2026)

## Fase 1. Fundação

Entregas: repositório, backend e frontend mínimos, `campanhas.db` com Alembic, barra lateral completa, temas, logs, backup manual e testes automáticos.

Pronta quando:
- [x] Um comando instala e outro inicia o app no Windows. *Verificado no Windows do GitHub Actions.*
- [x] Uma campanha criada na tela continua lá após reiniciar.
- [x] Um backup é restaurado com sucesso em um teste.
- [x] O teste de arquitetura impede `rules_engine` de importar banco ou IA.
- [x] `.gitignore` bloqueia PDFs, bancos e `.env`, com teste.

## Fase 2. Base de conhecimento

**2A. PHB (concluída em 22/12/2026):** classes, subclasses, espécies, antecedentes, talentos, equipamento, magias, condições, glossário e fichas do apêndice B.
**2B. DMG (concluída em 22/12/2026):** tabelas, itens mágicos, bastiões, armadilhas, venenos, perigos, mapas como imagem.
**2C. MM (pausada, fora do escopo atual):** índice, introdução, criaturas, listas do apêndice B, a partir do arquivo de maior resolução.

Inclui a tela de revisão com a imagem da página e a Biblioteca de regras com busca textual.

Situação da 2A e da 2B: contagens conferidas; amostras de 50 e 48 registros comparadas com as páginas; toda busca traz livro, seção e página.

Pronta quando:
- As contagens batem com os índices dos livros: 12 classes, 48 subclasses, 75 talentos, 391 magias, 29 instalações.
- Uma amostra aleatória de 50 registros por livro é conferida contra a página. Meta: nenhum erro numérico nos registros `consistente` ou `validado`.
- Toda busca devolve livro, seção e página impressa corretos.
- Nenhum registro do MM sem revisão aparece como `validado`.

## Fase 3. Motor de regras e fichas

Ordem: atributos e proficiência; CA e PV; ataques; magias; descansos e recursos; progressão; multiclasse; condições. Depois, o criador em 12 etapas, inventário e exportação.

Pronta quando:
- [x] As 12 classes vão do nível 1 ao 20 com testes de progressão.
- [x] Cada regra automatizada tem teste e referência de página.
- [x] Cada número da ficha mostra de onde veio.
- [x] Características que o motor não calcula estão sinalizadas na ficha.
- [x] Exportar e importar uma ficha preserva todos os dados.
- [x] Multiclasse.

## Fase 4. Bestiário, encontros e combate

Pronta quando:
- [ ] (espera a 2C) Todos os filtros pedidos funcionam, e variantes nunca alteram o original.
- [x] Os três exemplos de encontro do DMG (p. 115) são reproduzidos exatamente.
- [x] Um combate com 6 personagens e 12 criaturas roda com instâncias independentes.
- [x] Desfazer e refazer funcionam para todos os tipos de evento.
- [x] Fechar o app no meio do combate não perde o estado.

## Fase 5. Ferramentas do mestre

Ordem: campanhas e relações; sessões; PNJs; aventuras; tesouros e itens; bastiões; armadilhas, viagens, perseguições e geradores.

Prontas: campanhas e relações; sessões; PNJs, com gerador e lealdade; cadastro de aventuras; sorteios e tesouros; itens mágicos, com itens próprios; bastiões; armadilhas; viagens; perseguições; calendário; geradores de aventura, assentamento, taverna e masmorra; regras da casa.

Pronta quando:
- [x] Dados de mestre nunca aparecem na visão de jogador, com teste por tipo de entidade.
- [x] Sorteios em tabelas oficiais e geração criativa têm selos diferentes.
- [x] Um turno de bastião completo é resolvido e registrado para cada tipo de ordem.

## Fase 6. Inteligência artificial

Ordem: busca nos livros; consultor de regras; criação; narrativo; combate.

Prontos: busca nos livros, consultor de regras, criação de páginas da campanha, conversa com PNJ, resumo da sessão e lembretes de combate, estes calculados pelo motor (D-42).

O conjunto de perguntas com resposta e página conhecidas está em `backend/avaliacao/`.

Pronta quando:
- [x] O trecho correto está entre os 5 primeiros em 90% das perguntas do conjunto.
- [x] Toda citação aponta para um trecho que existe e foi enviado ao modelo.
- [ ] Perguntas sem resposta nos livros recebem "não encontrei". *Na medição, 8 de 8 no perfil Médio e 7 de 8 no Leve.*
- [x] Nenhuma alteração é gravada sem confirmação.
- [x] Com o Ollama desligado, o restante do app funciona.

## Fase 7. Finalização

Desempenho, revisão de interface e acessibilidade, backup automático, instalador e manual.

Pronta quando:
- [x] O instalador funciona em um Windows limpo, sem Python nem Node. *Verificado no Windows do GitHub Actions, com os programas da máquina fora do alcance.*
- [x] Os critérios de sucesso da seção 27 da especificação passam em um roteiro completo. *Sem o Livro dos Monstros (D-25). Ver PROGRESS.md.*

## Riscos

| Risco | Efeito | Resposta |
|---|---|---|
| Números errados no MM | Combate e encontros incorretos | Leitura dupla, checagens, selo de revisão |
| Tabelas do DMG com erro de OCR | Tesouros e encontros incorretos | Checagem de faixas e revisão de cada tabela numérica |
| Interações de classe difíceis de automatizar | Ficha incorreta | Efeitos declarativos, lista pública do que não é automatizado |
| Termos diferentes entre livros | Ligações quebradas | Glossário (D-04) |
| Modelo local fraco em português | Respostas ruins | Conjunto de avaliação, respostas só com citação |
| Escopo grande | Fases sem fim | Fatias pequenas e critérios fechados por fase |
