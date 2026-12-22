# Progresso

Última atualização: 22/12/2026

## Situação

Fases 0, 1, 2A e 2B concluídas. Falta usar o aplicativo no Windows de quem vai jogar.

## Concluído

**Fase 2B**

- Importação do Livro do Mestre digitalizado: 457 registros, 242 tabelas e o texto completo na busca.
- Correções do OCR em `dmg.json.gz`, entregue à parte, fora do Git.
- As 36 divergências do Livro do Jogador foram resolvidas: 31 relendo o livro e 5 por escolha de Gab. Cada uma aparece como nota no registro.
- 149 testes do backend e 16 da interface. Os que leem os PDFs só rodam com eles em `data/livros`.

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
| `instalar.bat` e `iniciar.bat` | Executados no Windows do GitHub Actions; o servidor abre e entrega a interface |
| Busca, leitura, correção e conferência no Chrome | Funcionam, sem erros no console |
| Registros contra a página | 50 do PHB e 48 do DMG sorteados, sem número errado; não houve conferência humana |
| `importar_livros.bat` | Executado no Windows do GitHub Actions sem livro. **A importação do livro só foi feita em Linux** |

## Em desenvolvimento

Nada.

## Próximas tarefas

1. Usar o aplicativo e a importação em um Windows.
2. Fase 2C: Livro dos Monstros, com o arquivo de maior resolução.

## Problemas conhecidos

| Problema | Impacto |
|---|---|
| Cada pausa ao digitar gera uma linha completa no histórico | O banco cresce mais que o necessário com notas longas. Agrupar edições próximas antes da Fase 5 |
| Backups não são apagados automaticamente | Ocupam espaço; política de retenção na Fase 7 |
| Duas abas editando a mesma campanha | Vale a última gravação em cada campo |
| Números do MM | Leitura dupla e revisão na Fase 2C |
| Condição "Imobilizado" no PHB e "agarrado" nos outros | A busca já trata os dois como iguais. Glossário completo ao importar os outros livros (D-04) |

## Dependências

- Para usar: Python 3.12+, Node.js 22.12+. O instalador da Fase 7 vai dispensar os dois.
- Para importar o PHB e o DMG: PyMuPDF, já em `requirements.txt`. Para o MM: a definir na 2C.
- Para a Fase 6: Ollama e a configuração do computador de uso.
