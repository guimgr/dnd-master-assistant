# D&D 5.5e Master Assistant

Aplicativo local para jogadores e mestres de D&D 5.5e (revisão 2024/2025). React e FastAPI, SQLite, IA opcional via Ollama. Windows primeiro.

**Fase atual:** 0, aguardando aprovação do plano. Não implemente funcionalidades antes disso.

## Leia antes de trabalhar

| Assunto | Arquivo |
|---|---|
| Requisitos completos | `docs/ESPECIFICACAO.md` |
| Estado e próximas tarefas | `docs/PROGRESS.md` |
| Fases e critérios de conclusão | `docs/ROADMAP.md` |
| Componentes e limites | `docs/ARCHITECTURE.md` |
| Esquema de dados | `docs/DATABASE.md` |
| Qualidade e limites dos PDFs | `docs/SOURCE_COVERAGE.md` |
| Por que cada escolha foi feita | `docs/DECISIONS.md` |

`docs/RULES_ENGINE.md` será criado na Fase 3.

## Fontes

Página do PDF = página impressa + deslocamento. Cite sempre a página impressa.

| Código | Livro | Deslocamento | Cuidado |
|---|---|---|---|
| `phb` | Livro do Jogador 2024 (tradução não oficial) | 6 | Títulos em glifos `U+F7xx` |
| `dmg` | Livro do Mestre 2024 | 1 | Dígitos trocados em tabelas |
| `mm` | Livro dos Monstros 2025 | 3 | Imagem de baixa resolução; nenhum número é confiável sem conferência |

## Regras inegociáveis

1. Não invente regra nem complete lacuna de memória. Se não está nos livros, diga.
2. Não use regras de 2014. Em encontros, use a provisão de XP do DMG 2024, p. 114-115.
3. Toda regra automatizada tem teste e referência de livro e página.
4. Número vindo de OCR só recebe `validado` depois de revisão humana.
5. Homebrew e variantes nunca alteram o registro original.
6. Diferencie oficial, opcional, interpretação, sugestão da IA e homebrew.
7. `rules_engine` não importa banco, API nem IA.
8. A IA propõe; o usuário confirma antes de gravar.
9. Informação do mestre é filtrada na consulta, nunca só no prompt.
10. PDFs, textos extraídos, bancos e chaves ficam fora do Git.
11. Não apague dados do usuário sem confirmação.

## Forma de trabalho

- Consulte a página do livro antes de implementar uma regra.
- Faça mudanças pequenas e pontuais, com testes.
- Dependência nova exige registro em `DECISIONS.md`.
- Só declare algo concluído depois de executar e verificar.
- Ao terminar, atualize `PROGRESS.md`.
- Código em inglês; interface, documentação e termos de jogo em português.

## Comandos

Serão preenchidos na Fase 1.
