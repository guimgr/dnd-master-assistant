# D&D 5.5e Master Assistant

Aplicativo local para jogadores e mestres de D&D 5.5e (revisão 2024/2025). React e FastAPI, SQLite, IA opcional via Ollama. Windows primeiro.

**Fase atual:** fichas (3) prontas; da 4, combate e encontros sem o bestiário. Falta a conferência com personagens reais da mesa. Da 5, prontas campanhas, sessões, sorteios, PNJs, tesouros, itens mágicos, bastiões, armadilhas, viagens, perseguições, calendário e geradores. Também as regras da casa. Fase 6 pronta: consultor de regras, criação, conversa com PNJ, resumo de sessão e lembretes de combate. Fase 7 pronta: backup automático, instalador, manual e roteiro completo. O Livro dos Monstros (2C) está fora do escopo por enquanto, por decisão de Gab (D-25): não retome sem pedido. Veja `docs/PROGRESS.md`.

## Leia antes de trabalhar

| Assunto | Arquivo |
|---|---|
| Requisitos completos | `docs/ESPECIFICACAO.md` |
| Estado e próximas tarefas | `docs/PROGRESS.md` |
| Fases e critérios de conclusão | `docs/ROADMAP.md` |
| Componentes e limites | `docs/ARCHITECTURE.md` |
| Esquema de dados | `docs/DATABASE.md` |
| Qualidade e limites dos PDFs | `docs/SOURCE_COVERAGE.md` |
| O que o motor de regras calcula | `docs/RULES_ENGINE.md` |
| Por que cada escolha foi feita | `docs/DECISIONS.md` |

## Fontes

Página do PDF = página impressa + deslocamento. Cite sempre a página impressa.

| Código | Livro | Deslocamento | Cuidado |
|---|---|---|---|
| `phb` | Livro do Jogador 2024 (tradução não oficial) | 6 | Títulos em glifos `U+F7xx` |
| `dmg` | Livro do Mestre 2024 | 1 | Digitalizado; o OCR troca números. As correções ficam em `data/livros/dmg.json.gz` (D-23) |
| `mm` | Livro dos Monstros 2025 (fora do escopo por enquanto) | 3 | Fotos sem texto; nenhum número é confiável sem conferência. Use o arquivo **sem** `_compressed` no nome |

Registros do livro têm situação `extraido`, `consistente`, `validado` ou `rejeitado`. Só uma pessoa muda para as duas últimas.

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
- Termos do domínio (tabelas, campos, rotas) em português, como em `DATABASE.md`. Funções, variáveis e termos técnicos em inglês. Interface e documentação em português.

## Comandos

Use o Python de `backend/.venv` (`Scripts\python.exe` no Windows, `bin/python` nos demais).

| Tarefa | Comando |
|---|---|
| Instalar com ferramentas de teste | `python scripts/instalar.py --dev` |
| Importar livros de `data/livros` | em `backend/`: `python -m ingestion` |
| Medir o assistente | em `backend/`: `python -m avaliacao --perfil medio` |
| Iniciar | em `backend/`: `python -m app --sem-navegador` |
| Testes do backend | em `backend/`: `python -m pytest` |
| Estilo do backend | em `backend/`: `python -m ruff check .` |
| Testes da interface | em `frontend/`: `npm test` |
| Tipos e build | em `frontend/`: `npm run build` |
| Atualizar tipos da API | `python scripts/gerar_tipos.py` |
| Montar o pacote do Windows | `python scripts/empacotar.py`, depois do build |
| Nova migração | em `backend/`: `python -m alembic revision --autogenerate -m "descrição"` |

Migração nova é revisada à mão antes de entrar. Nunca edite uma migração já entregue.
