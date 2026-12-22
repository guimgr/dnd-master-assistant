# Progresso

Última atualização: 22/12/2026

## Situação

Fase 0 concluída na parte técnica. Aguardando aprovação do plano. Nenhum código do aplicativo foi escrito.

## Concluído

- Leitura da especificação e inspeção dos três PDFs.
- Confirmação das edições pelo conteúdo.
- Correspondência entre página impressa e página do PDF.
- Contagem de registros do PHB e estimativa do DMG.
- Teste de OCR nas 391 páginas do MM.
- Documentos de planejamento.

## Em desenvolvimento

Nada.

## Próximas tarefas

1. Resolver D-01 (arquivo do MM) e D-02 (tradução do PHB).
2. Aprovar o plano.
3. Criar o repositório privado.
4. Iniciar a Fase 1.

## Problemas conhecidos

| Problema | Impacto | Onde |
|---|---|---|
| MM a cerca de 72 dpi, sem camada de texto | Números não confiáveis | D-01 |
| PHB com títulos em glifos especiais | Resolvido no teste; falta implementar | SOURCE_COVERAGE |
| Dígitos trocados em tabelas do DMG | Revisão obrigatória | SOURCE_COVERAGE |
| Condição "Imobilizado" no PHB e "agarrado" nos outros | Glossário necessário | D-04 |

## Dependências externas

- Python, Node e Ollama no computador de desenvolvimento.
- Tesseract com idioma português, apenas para o pipeline.
- Memória e placa de vídeo do computador de uso, para escolher o modelo de conversa na Fase 6.

## Decisões

Ver [DECISIONS.md](DECISIONS.md).
