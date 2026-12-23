# D&D 5.5e Master Assistant

Aplicativo local para jogadores e mestres de D&D 5.5e. Os dados ficam no seu computador, e o uso não depende de internet depois da instalação.

## Instalar no Windows

O jeito mais simples é o instalador `DnD-Master-Assistant-…-instalador.exe`, que já traz o Python e não pede senha de administrador. Ele não tem assinatura digital, por isso o Windows pode mostrar um aviso: clique em **Mais informações** e em **Executar assim mesmo**. Quem prefere não instalar pode descompactar `DnD-Master-Assistant-…-windows.zip` e abrir `iniciar.bat`.

Para rodar a partir do código:

1. Instale o [Python 3.12 ou mais novo](https://www.python.org/downloads/) e o [Node.js 22.12 ou mais novo](https://nodejs.org/).
2. Execute `instalar.bat`. Essa etapa usa internet.
3. Execute `iniciar.bat`. O aplicativo abre no navegador.

## Importar os livros

1. Copie os seus PDFs do Livro do Jogador, do Livro do Mestre e do Livro dos Monstros para a pasta `livros`, dentro da pasta dos dados. O atalho **Pasta dos dados e dos livros** ou `abrir_pasta_dos_dados.bat` abre o lugar certo.
2. Arraste `dmg.json.gz` para cima de `importar_livros.bat`, ou copie para a mesma pasta. Ele traz as correções do texto digitalizado do Livro do Mestre e só vale para o PDF com que foi feito. Sem ele o livro entra incompleto e com números errados.
3. Faça o mesmo com `mm.json.gz`. O Livro dos Monstros é feito de fotos, sem texto, e só entra com esse arquivo.
4. Execute `importar_livros.bat`, se a importação ainda não rodou. Também dá para arrastar um PDF para cima desse arquivo.
5. Abra **Biblioteca de regras** no aplicativo.

A importação pode ser repetida: suas conferências e correções são mantidas.

## Usar

O item **Manual**, no menu, explica cada parte do aplicativo: personagens, combate, campanhas, sessões, improviso, IA e backups.

## Encerrar e atualizar

Para encerrar, feche a janela preta. Para atualizar, execute o instalador novo por cima; os dados são mantidos. A partir do código, troque os arquivos e execute `instalar.bat` outra vez.

## Onde ficam os dados

Com o instalador ou com a pasta compactada, os dados ficam em `%LOCALAPPDATA%\DnD Master Assistant`. A partir do código, ficam em `data`, na pasta do projeto. Uma pasta `data` ao lado de `iniciar.bat` tem preferência sobre as duas.

| Pasta | Conteúdo |
|---|---|
| `database/` | Campanhas e correções (`campanhas.db`) e conteúdo dos livros (`conhecimento.db`) |
| `livros/` | Seus PDFs |
| `paginas/` | Imagens das páginas, geradas na importação |
| `backups/` | Backups |
| `logs/` | Registro de erros |

Para levar tudo para outro computador, feche o aplicativo e copie a pasta dos dados. Para passar da versão a partir do código para o instalador, copie o que está dentro de `data` para a pasta nova.

## Desenvolvimento

```text
python scripts/instalar.py --dev      ambiente com ferramentas de teste
cd backend  && python -m app --sem-navegador
cd frontend && npm run dev            interface com recarga automática

cd backend  && python -m pytest       testes do backend
cd frontend && npm test               testes da interface
cd backend  && python -m ingestion    importa os PDFs de data/livros
python scripts/gerar_tipos.py         após mudar rotas ou esquemas da API
python scripts/empacotar.py           monta a versão com o Python dentro, em dist/
```

Use o Python de `backend/.venv` nesses comandos. A documentação está em [docs/](docs/), e o ponto de partida é [CLAUDE.md](CLAUDE.md).

Os livros, os textos extraídos e os dados pessoais nunca entram no Git.
