# D&D 5.5e Master Assistant

Aplicativo local para jogadores e mestres de D&D 5.5e. Os dados ficam no seu computador, e o uso não depende de internet depois da instalação.

**Situação:** Fase 1 (fundação). Já é possível criar e editar campanhas, usar a lixeira, fazer e restaurar backups e trocar o tema. Os outros módulos aparecem no menu com a fase prevista.

## Instalar no Windows

1. Instale o [Python 3.12 ou mais novo](https://www.python.org/downloads/) e o [Node.js 22.12 ou mais novo](https://nodejs.org/).
2. Execute `instalar.bat`. Essa etapa usa internet.
3. Execute `iniciar.bat`. O aplicativo abre no navegador.

Para encerrar, feche a janela preta. Depois de atualizar os arquivos do aplicativo, execute `instalar.bat` outra vez.

## Onde ficam os dados

| Pasta | Conteúdo |
|---|---|
| `data/database/` | Banco com campanhas e histórico |
| `data/backups/` | Backups |
| `data/logs/` | Registro de erros |

Para levar tudo para outro computador, feche o aplicativo e copie a pasta `data`.

## Desenvolvimento

```text
python scripts/instalar.py --dev      ambiente com ferramentas de teste
cd backend  && python -m app --sem-navegador
cd frontend && npm run dev            interface com recarga automática

cd backend  && python -m pytest       testes do backend
cd frontend && npm test               testes da interface
python scripts/gerar_tipos.py         após mudar rotas ou esquemas da API
```

Use o Python de `backend/.venv` nesses comandos. A documentação está em [docs/](docs/), e o ponto de partida é [CLAUDE.md](CLAUDE.md).

Os livros, os textos extraídos e os dados pessoais nunca entram no Git.
