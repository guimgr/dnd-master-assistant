# D&D 5.5e Master Assistant

Aplicativo local para jogadores e mestres de D&D 5.5e. Os dados ficam no seu computador, e o uso não depende de internet depois da instalação.

**Situação:** Fase 2B. Já é possível consultar as regras do Livro do Jogador e do Livro do Mestre, com livro e página, além de criar campanhas, fazer e restaurar backups e trocar o tema. Os outros módulos aparecem no menu com a fase prevista.

## Instalar no Windows

1. Instale o [Python 3.12 ou mais novo](https://www.python.org/downloads/) e o [Node.js 22.12 ou mais novo](https://nodejs.org/).
2. Execute `instalar.bat`. Essa etapa usa internet.
3. Execute `iniciar.bat`. O aplicativo abre no navegador.

## Importar os livros

1. Copie os seus PDFs do Livro do Jogador e do Livro do Mestre para a pasta `data\livros`, dentro da pasta do aplicativo. Crie a pasta se ela não existir.
2. Copie `dmg.json.gz` para a mesma pasta. Ele traz as correções do texto digitalizado do Livro do Mestre e só vale para o PDF com que foi feito. Sem ele a importação funciona, com mais erros.
3. Execute `importar_livros.bat`. Também dá para arrastar um PDF para cima desse arquivo.
4. Abra **Biblioteca de regras** no aplicativo.

A importação pode ser repetida: suas conferências e correções são mantidas. O Livro dos Monstros ainda não é importado.

## Encerrar e atualizar

Para encerrar, feche a janela preta. Depois de atualizar os arquivos do aplicativo, execute `instalar.bat` outra vez.

## Onde ficam os dados

| Pasta | Conteúdo |
|---|---|
| `data/database/` | Campanhas e correções (`campanhas.db`) e conteúdo dos livros (`conhecimento.db`) |
| `data/livros/` | Seus PDFs |
| `data/paginas/` | Imagens das páginas, geradas na importação |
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
cd backend  && python -m ingestion    importa os PDFs de data/livros
python scripts/gerar_tipos.py         após mudar rotas ou esquemas da API
```

Use o Python de `backend/.venv` nesses comandos. A documentação está em [docs/](docs/), e o ponto de partida é [CLAUDE.md](CLAUDE.md).

Os livros, os textos extraídos e os dados pessoais nunca entram no Git.
