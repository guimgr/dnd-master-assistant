export interface Capitulo {
  id: string;
  titulo: string;
  resumo: string;
  abrir?: { rotulo: string; path: string };
  passos: string[];
}

/** Texto do manual. Aceita **negrito**. Cada passo cita os botões como estão na tela. */
export const MANUAL: Capitulo[] = [
  {
    id: 'livros',
    titulo: 'Trazer os livros',
    resumo: 'As regras, as fichas e as tabelas vêm dos seus PDFs do Livro do Jogador, do Livro do Mestre e do Livro dos Monstros.',
    abrir: { rotulo: 'Biblioteca de regras', path: '/regras' },
    passos: [
      'Copie os PDFs para a pasta **livros**, dentro da pasta dos dados. O endereço dela está em **Configurações**, no quadro Sistema.',
      'Arraste o arquivo **dmg.json.gz** para cima de **importar_livros.bat**. Ele corrige a leitura do Livro do Mestre, que é digitalizado. Sem ele, faltam registros e há números errados.',
      'Faça o mesmo com o arquivo **mm.json.gz**. O Livro dos Monstros é feito de fotos, sem texto, e só entra com ele.',
      'A importação começa sozinha. Para repetir, execute **importar_livros.bat**, na pasta do aplicativo, ou o atalho **Importar livros** do menu Iniciar.',
      'Recarregue a página. Se quiser repetir a importação depois, suas correções continuam valendo.',
    ],
  },
  {
    id: 'consultar',
    titulo: 'Consultar regras',
    resumo: 'A busca funciona de qualquer tela e mostra livro e página.',
    abrir: { rotulo: 'Biblioteca de regras', path: '/regras' },
    passos: [
      'Aperte **Ctrl+K** ou clique em **Consultar regras**. A consulta abre por cima do que você está fazendo.',
      'Magias, equipamentos, itens mágicos e o **Bestiário** têm páginas próprias, com filtros. O Bestiário filtra por tipo, Nível de Desafio, habitat e tamanho.',
      'Achou um erro de leitura? Abra o registro, compare com a imagem da página e corrija. O texto original continua guardado.',
    ],
  },
  {
    id: 'personagens',
    titulo: 'Criar e usar um personagem',
    resumo: 'A ficha é montada em etapas e faz as contas sozinha.',
    abrir: { rotulo: 'Personagens', path: '/personagens' },
    passos: [
      'Clique em **Novo personagem**. O número ao lado de cada etapa diz quantas escolhas faltam. Dá para jogar com a ficha incompleta.',
      'Clique em um número sublinhado para ver a conta e a página do livro.',
      '**Subir de nível** soma os Pontos de Vida e leva à próxima escolha. É ali que se começa outra classe.',
      'No Inventário, **Abrir a loja** compra com o dinheiro do personagem ou dá o item de graça.',
      'Regras da mesa e bônus que a ficha não conhece entram na aba **Ajustes**. O que aparece com "Aplique na mesa" não muda os números.',
    ],
  },
  {
    id: 'combate',
    titulo: 'Conduzir um combate',
    resumo: 'Iniciativa, dano, condições e mortes, com tudo gravado a cada ação.',
    abrir: { rotulo: 'Combate', path: '/combate' },
    passos: [
      'Crie o combate e use **Adicionar** para trazer personagens, criaturas dos livros ou criaturas que você digita. Em **Encontros** você escolhe criaturas dentro da provisão de XP do grupo.',
      'Preencha a **Iniciativa** e clique em **Começar**. **Próximo turno** segue a ordem.',
      'Marque os alvos na lista e aplique dano, cura ou condição. Clicar nos dados de uma ação joga e preenche o valor.',
      '**O que lembrar neste turno** mostra o que as condições e resistências mudam, com a página.',
      'Ações lendárias, usos por dia e habilidades com recarga viram quadradinhos na ficha da criatura. As ações lendárias voltam sozinhas; as outras você desmarca.',
      'O dano vai para a ficha do personagem na hora. **Desfazer** volta tudo, também na ficha.',
    ],
  },
  {
    id: 'campanha',
    titulo: 'Organizar a campanha',
    resumo: 'PNJs, lugares, facções, missões, calendário e regras da casa em um lugar só.',
    abrir: { rotulo: 'Campanhas', path: '/campanhas' },
    passos: [
      'Na aba **Mundo**, crie as páginas e ligue umas às outras.',
      'Tudo começa escondido. **Mostrar aos jogadores** libera só o quadro "O que os jogadores podem saber". A aba **Visão dos jogadores** mostra o que está liberado.',
      'Personagens entram na campanha pela aba **Detalhes** da ficha.',
      'As **regras da casa** ficam na campanha, e a biblioteca avisa quando uma delas muda a regra do livro.',
    ],
  },
  {
    id: 'sessoes',
    titulo: 'Preparar e jogar uma sessão',
    resumo: 'O que você planeja, o que aconteceu e o resumo para a próxima vez.',
    abrir: { rotulo: 'Sessões', path: '/sessoes' },
    passos: [
      'Prepare cenas, pistas e recompensas. Durante o jogo, marque o que foi feito e anote o resto.',
      '**À mão** mostra PNJs e lugares sem sair da sessão.',
      'No fim, junte as anotações no **Resumo**. Ele abre a sessão seguinte.',
      '**Preparar a próxima** leva o que ficou pendente.',
    ],
  },
  {
    id: 'improviso',
    titulo: 'Improvisar',
    resumo: 'Dados, tabelas, geradores e armadilhas do Livro do Mestre.',
    abrir: { rotulo: 'Ferramentas do mestre', path: '/ferramentas' },
    passos: [
      'Os geradores criam PNJs, tesouros, tavernas, assentamentos, masmorras e aventuras. Mostram o dado jogado e a página.',
      'Nada é gravado sozinho. Use **Guardar** para levar à campanha ou à sessão.',
      'Em **Viagens e perseguições** você acompanha estágios, clima, comida e fugas.',
      'Em **Bastiões** você dá ordens e passa o turno. O custo aparece antes de gastar.',
    ],
  },
  {
    id: 'ia',
    titulo: 'Usar a IA',
    resumo: 'É opcional e roda no seu computador. Sem ela, o assistente mostra os trechos dos livros.',
    abrir: { rotulo: 'Configurações', path: '/configuracoes' },
    passos: [
      'Instale o Ollama, de **ollama.com/download**, e deixe aberto.',
      'Em **Configurações**, escolha o perfil sugerido e clique em **Baixar o modelo**.',
      'No **Assistente IA**, pergunte como falaria na mesa. Confira o trecho do livro que vem abaixo da resposta: a IA pode errar.',
      '**Criar com IA**, em Ferramentas do mestre, sugere PNJs, lugares e missões. Na página de um PNJ dá para conversar com ele, e na sessão **Escrever com IA** faz o resumo.',
      'Se o computador ficar lento, use **Liberar a memória agora**, em Configurações.',
    ],
  },
  {
    id: 'dados',
    titulo: 'Guardar e levar os dados',
    resumo: 'Tudo fica no seu computador. Nada é enviado para a internet.',
    abrir: { rotulo: 'Configurações', path: '/configuracoes' },
    passos: [
      'O aplicativo faz um backup por dia quando algo muda, e outro antes de atualizar o banco. Em **Configurações** você cria um na hora ou volta a um anterior.',
      'Os backups ficam no mesmo computador. De vez em quando, copie a pasta dos dados para um pendrive ou outro disco.',
      'Para trocar de computador, feche o aplicativo e copie a pasta dos dados inteira.',
      'Para passar um só personagem, use **Exportar** na ficha.',
      'Para encerrar o aplicativo, feche a janela preta.',
    ],
  },
];
