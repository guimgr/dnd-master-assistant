# Progresso

Última atualização: 22/12/2026

## Situação

Fases 0, 1 e 2A concluídas. Falta importar o livro no Windows de quem vai usar.

## Concluído

**Fase 2A**

- Importação do Livro do Jogador (`importar_livros.bat`): 1.030 registros, árvore de seções e imagens das páginas.
- Checagens automáticas e lista de divergências do próprio livro.
- Biblioteca de regras: busca textual com livro, seção e página; navegação por categoria e sumário; página do livro ao lado do texto.
- Conferência e correção de registros, com histórico. Nova importação mantém as decisões.
- 103 testes do backend (7 só rodam com o PDF presente) e 15 da interface.

**Fase 1:** API local, campanhas, histórico, lixeira, backups, 17 módulos no menu, temas, registro de erros e instaladores.

**Fase 0:** ver SOURCE_COVERAGE.md.

## Verificado e não verificado

| Item | Situação |
|---|---|
| Testes automáticos | Passam em Linux e no Windows do GitHub Actions |
| `instalar.bat` e `iniciar.bat` | Executados no Windows do GitHub Actions; o servidor abre e entrega a interface |
| Busca, leitura, correção e conferência no Chrome | Funcionam, sem erros no console |
| Registros contra a página | 50 sorteados, sem erro encontrado; não houve conferência humana |
| `importar_livros.bat` | Executado no Windows do GitHub Actions sem livro. **A importação do livro só foi feita em Linux** |

## Em desenvolvimento

Nada.

## Próximas tarefas

1. Usar o aplicativo e a importação em um Windows.
2. Revisar as 36 divergências do Livro do Jogador.
3. Fase 2B: Livro do Mestre.
4. Fase 2C: Livro dos Monstros, com o arquivo de maior resolução.

## Problemas conhecidos

| Problema | Impacto |
|---|---|
| Cada pausa ao digitar gera uma linha completa no histórico | O banco cresce mais que o necessário com notas longas. Agrupar edições próximas antes da Fase 5 |
| Backups não são apagados automaticamente | Ocupam espaço; política de retenção na Fase 7 |
| Duas abas editando a mesma campanha | Vale a última gravação em cada campo |
| Dígitos trocados em tabelas do DMG | Revisão obrigatória na Fase 2B |
| Números do MM | Leitura dupla e revisão na Fase 2C |
| Condição "Imobilizado" no PHB e "agarrado" nos outros | A busca já trata os dois como iguais. Glossário completo ao importar os outros livros (D-04) |
| Fantasia aparece como dois equipamentos | O livro usa nomes diferentes na tabela e no texto; está entre as divergências |

## Dependências

- Para usar: Python 3.12+, Node.js 22.12+. O instalador da Fase 7 vai dispensar os dois.
- Para importar o PHB: PyMuPDF, já em `requirements.txt`. Para o DMG e o MM: Tesseract com português.
- Para a Fase 6: Ollama e a configuração do computador de uso.
