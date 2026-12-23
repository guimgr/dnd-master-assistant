# D&D 5.5e Master Assistant

Aplicativo local para jogadores e mestres de D&D 5.5e. Os dados ficam no seu computador, e o uso não depende de internet depois da instalação.

**Situação:** Já é possível criar personagens do nível 1 ao 20, usar a ficha durante o jogo, conduzir combates, organizar campanhas e sessões, consultar as regras do Livro do Jogador e do Livro do Mestre, com livro e página, fazer e restaurar backups e trocar o tema. Os outros módulos aparecem no menu com a fase prevista.

## Instalar no Windows

1. Instale o [Python 3.12 ou mais novo](https://www.python.org/downloads/) e o [Node.js 22.12 ou mais novo](https://nodejs.org/).
2. Execute `instalar.bat`. Essa etapa usa internet.
3. Execute `iniciar.bat`. O aplicativo abre no navegador.

## Importar os livros

1. Copie os seus PDFs do Livro do Jogador e do Livro do Mestre para a pasta `data\livros`, dentro da pasta do aplicativo. Crie a pasta se ela não existir.
2. Copie `dmg.json.gz` para a mesma pasta. Ele traz as correções do texto digitalizado do Livro do Mestre e só vale para o PDF com que foi feito. Sem ele a importação funciona, com mais erros.
3. Execute `importar_livros.bat`. Também dá para arrastar um PDF para cima desse arquivo.
4. Abra **Biblioteca de regras** no aplicativo.

A importação pode ser repetida: suas conferências e correções são mantidas. O aplicativo usa só esses dois livros por enquanto.

## Criar e usar um personagem

Precisa do Livro do Jogador importado.

1. Em **Personagens**, clique em **Novo personagem** e siga as etapas. O número ao lado de cada etapa diz quantas escolhas faltam. A ficha pode ser usada incompleta.
2. Na ficha, clique em qualquer número sublinhado para ver a conta e a página do livro.
3. **Consultar regras** (ou Ctrl+K) abre a biblioteca por cima da ficha. O botão de informação ao lado de uma opção abre o texto dela.
4. **Subir de nível** soma os Pontos de Vida e leva à próxima escolha.
5. Regras da mesa, itens mágicos sem bônus fixo e o que a ficha não calcula entram na aba **Ajustes**. Características marcadas com "Aplique na mesa" não mudam os números.
6. **Exportar** gera um arquivo que outra pessoa pode importar.

No Inventário, **Abrir a loja** mostra os itens dos livros por categoria, para comprar com o dinheiro do personagem ou pegar de graça.

Para multiclasse, divida os níveis na etapa Classe do criador ou escolha a classe ao subir de nível.

## Conduzir um combate

1. Em **Combate**, crie um combate e adicione personagens com ficha, criaturas dos livros ou criaturas que você digita.
2. Grave a **Iniciativa** e clique em **Começar**. **Próximo turno** segue a ordem.
3. Marque os alvos na lista para aplicar dano, cura ou condições. Clicar nos dados de uma ação joga e já preenche o valor.
4. O que acontece com um personagem vai para a ficha dele na hora. **Desfazer** e **Refazer** valem para tudo, também na ficha.

O combate é gravado a cada ação e continua de onde parou. Em **Encontros** ficam a provisão de XP e as suas criaturas.

## Organizar uma campanha

1. Em **Campanhas**, abra a campanha. A aba **Mundo** guarda PNJs, facções, lugares, missões, eventos e aventuras, e as relações entre eles.
2. Tudo começa escondido. **Mostrar aos jogadores** libera só o quadro "O que os jogadores podem saber". A aba **Visão dos jogadores** mostra exatamente o que está liberado.
3. Em **Sessões**, prepare cenas, pistas e recompensas. Durante o jogo, marque o que foi feito, anote e use **À mão** para consultar alguém sem sair da tela.
4. **Preparar a próxima** cria a sessão seguinte com o que ficou pendente.
5. Os personagens entram na campanha pela aba Detalhes da ficha.

## Sortear e improvisar

Em **Ferramentas do mestre** há um rolador de dados, as CDs e o dano improvisado, as tabelas de sorteio dos dois livros, um gerador de PNJs e um de tesouros. Todo resultado de tabela mostra o dado jogado e a página. Nada é gravado sozinho: use **Guardar** para levar o PNJ à campanha ou o tesouro a uma sessão.

Em **Itens mágicos** você filtra os itens do Livro do Mestre e cria os da sua mesa, que podem ser entregues a um personagem.

Em **Bastiões**, funde um para o personagem, dê ordens às instalações e passe o turno. O aplicativo mostra custo e prazo antes de gastar, joga os eventos e guarda o histórico.

Em **Viagens e perseguições**, monte o caminho por estágios, sorteie o clima, faça os testes e controle comida e água, ou conduza uma perseguição turno a turno. As armadilhas, os perigos e a criação de armadilhas estão em **Ferramentas do mestre**, junto com os geradores de aventura, assentamento, taverna, masmorra, PNJ e tesouro.

Cada campanha tem um **Calendário**: marque datas, passe os dias e veja o que aconteceu no caminho. As **regras da casa** também ficam na campanha, e a biblioteca avisa quando a mesa mudou uma regra do livro.

## Tirar dúvidas e criar com IA

Em **Assistente IA**, pergunte como você falaria na mesa. A resposta mostra o livro e a página, e o texto original fica logo abaixo.

A IA é opcional. Sem ela, o assistente mostra os trechos dos livros que respondem à pergunta, em qualquer computador. Para ligar:

1. Instale o [Ollama](https://ollama.com/download) e deixe aberto.
2. Em **Configurações**, veja o perfil sugerido para o seu computador e clique em **Baixar o modelo**.

Tudo roda no seu computador. Em **Ferramentas do mestre**, a aba **Criar com IA** sugere PNJs, lugares, facções, missões, aventuras e eventos para a campanha. Você revisa e só então guarda. Na página de um PNJ, dá para conversar com ele; na sessão, **Escrever com IA** faz o resumo a partir das anotações.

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
