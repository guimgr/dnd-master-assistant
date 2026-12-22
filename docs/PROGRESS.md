# Progresso

Última atualização: 22/12/2026

## Situação

Fase 0 concluída e plano aprovado. Fase 1 implementada; falta executar os instaladores em um Windows.

## Concluído

**Fase 1**

- API local com FastAPI, restrita a `127.0.0.1`, com proteção contra escrita por outros sites.
- `campanhas.db` com migrações, histórico de alterações e lixeira.
- Backup manual, backup automático antes de migrar e restauração reversível.
- Interface com os 17 módulos no menu. Funcionam: Painel inicial, Campanhas e Configurações.
- Salvamento automático das campanhas, com aviso e nova tentativa em caso de falha.
- Temas claro, escuro e igual ao do sistema. Layout para telas pequenas.
- Registro de erros em `data/logs/app.log`.
- `instalar.bat` e `iniciar.bat`.
- 40 testes do backend e 11 da interface.

**Fase 0:** ver SOURCE_COVERAGE.md.

## Verificado e não verificado

| Item | Situação |
|---|---|
| Testes automáticos | Passam em Linux |
| Instalação a partir de uma cópia limpa | Funciona em Linux |
| Criar, reiniciar, fazer backup, excluir e restaurar no Chrome | Funciona, sem erros no console e sem acesso à internet |
| `instalar.bat` e `iniciar.bat` | **Não executados em Windows** |
| Testes no GitHub Actions (Windows) | Configurados; rodam quando houver repositório |

## Em desenvolvimento

Nada.

## Próximas tarefas

1. Executar o aplicativo em um Windows.
2. Criar o repositório privado no GitHub.
3. Fase 2A: importador e registros do Livro do Jogador.
4. Fase 2B: Livro do Mestre.
5. Fase 2C: Livro dos Monstros, com o arquivo de maior resolução.

## Problemas conhecidos

| Problema | Impacto |
|---|---|
| Cada pausa ao digitar gera uma linha completa no histórico | O banco cresce mais que o necessário com notas longas. Agrupar edições próximas antes da Fase 5 |
| Backups não são apagados automaticamente | Ocupam espaço; política de retenção na Fase 7 |
| Duas abas editando a mesma campanha | Vale a última gravação em cada campo |
| Dígitos trocados em tabelas do DMG | Revisão obrigatória na Fase 2B |
| Números do MM | Leitura dupla e revisão na Fase 2C |
| Condição "Imobilizado" no PHB e "agarrado" nos outros | Glossário na Fase 2 (D-04) |

## Dependências

- Para usar: Python 3.12+, Node.js 22.12+. O instalador da Fase 7 vai dispensar os dois.
- Para o importador, na Fase 2: PyMuPDF e Tesseract com português.
- Para a Fase 6: Ollama e a configuração do computador de uso.
