import type {
  ConfiguracaoIA,
  EstadoIA,
  Fala,
  EventoIA,
  PedidoCriacao,
  Pergunta,
  Proposta,
  ArmadilhaGravar,
  ArmadilhaPropria,
  AvancarCalendario,
  Backup,
  BackupRestaurado,
  BastiaoCriar,
  BastiaoDetalhe,
  BastiaoEditar,
  BastiaoResumo,
  Biblioteca,
  CalendarioCriar,
  CalendarioDetalhe,
  CalendarioEditar,
  CampanhaCriar,
  CampanhaDetalhe,
  CampanhaEditar,
  CampanhaResumo,
  Campo,
  CombateCriar,
  CombateDetalhe,
  CombateEditar,
  CombateResumo,
  Comprar,
  CorrecaoGravar,
  CorredorEditar,
  CorredorNovo,
  CriarNaCampanha,
  CriaturaDados,
  CriaturaDetalhe,
  Descansar,
  Dificuldade,
  EntidadeCriar,
  EstruturaDoCalendario,
  MarcoPedido,
  EntidadeDetalhe,
  EntidadeEditar,
  EntidadeResumo,
  EquipamentoLista,
  EstagioEditar,
  EventoNovo,
  FugaPedida,
  Gerado,
  Gerar,
  GerarPnj,
  GerarTesouro,
  Improviso,
  InstalacaoDisponivel,
  InstalacaoEditar,
  InstalacaoNova,
  ItemMagicoLista,
  ItemProprio,
  ItemProprioGravar,
  ItemSumario,
  LojaLista,
  MonstroLista,
  MagiaLista,
  MudarLealdade,
  MudarPV,
  OpcoesCriacao,
  OrdemDada,
  PaginaBusca,
  PaginaRegistros,
  PerigosLista,
  PerseguicaoDetalhe,
  PerseguicaoEditar,
  PersonagemCriar,
  PersonagemDetalhe,
  PersonagemEditar,
  PersonagemExportado,
  PersonagemResumo,
  PnjGerado,
  RegistroDetalhe,
  RelacaoCriar,
  RelacaoDetalhe,
  RelacaoEditar,
  ResumoDeEstrada,
  RevisaoGravar,
  SecaoDetalhe,
  SessaoCriar,
  SessaoDetalhe,
  SessaoEditar,
  SessaoResumo,
  Situacao,
  Sortear,
  Sorteio,
  TabelaDetalhe,
  TabelaResumo,
  Tesouro,
  TesteDeViagem,
  TipoEntidade,
  TurnoDePerseguicao,
  TurnoNovo,
  Vender,
  ViagemDetalhe,
  ViagemEditar,
  ViajanteNovo,
  VisaoJogadores,
} from '@/types';

async function send(path: string, method: string, body?: unknown, signal?: AbortSignal): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new Error('O aplicativo não está respondendo. Verifique se a janela dele continua aberta.');
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new Error(typeof data?.detail === 'string' ? data.detail : 'Não foi possível concluir. Confira os dados.');
  }
  return response;
}

const request = async <T,>(path: string, method = 'GET', body?: unknown): Promise<T> =>
  (await send(path, method, body)).json();

/** Resposta que chega aos poucos, com um evento em JSON por linha. */
async function* events(path: string, body: unknown, signal: AbortSignal): AsyncGenerator<EventoIA> {
  const response = await send(path, 'POST', body, signal);
  const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader();
  let pending = '';
  for (;;) {
    const { done, value } = await reader.read();
    const lines = (pending + (value ?? '')).split('\n');
    pending = lines.pop()!;
    for (const line of lines) if (line) yield JSON.parse(line);
    if (done) return;
  }
}

const bastiao = (id: string) => `/bastioes/${encodeURIComponent(id)}`;

const viagem = (id: string) => `/viagens/${encodeURIComponent(id)}`;

const perseguicao = (id: string) => `/perseguicoes/${encodeURIComponent(id)}`;

const campanha = (id: string) => `/campanhas/${encodeURIComponent(id)}`;

const personagem = (id: string) => `/personagens/${encodeURIComponent(id)}`;

const combate = (id: string) => `/combates/${encodeURIComponent(id)}`;

const criatura = (id: string) => `/criaturas/${encodeURIComponent(id)}`;

const entidade = (id: string) => `/entidades/${encodeURIComponent(id)}`;

const relacao = (id: string) => `/relacoes/${encodeURIComponent(id)}`;

const sessao = (id: string) => `/sessoes/${encodeURIComponent(id)}`;

const registro = (chave: string) => `/biblioteca/registros/${encodeURIComponent(chave)}`;

/** Monta a parte "?a=1&b=2" só com os filtros preenchidos. */
function query(params: Record<string, string | number | boolean | undefined>) {
  const filled = Object.entries(params).filter(([, value]) => value !== undefined && value !== '' && value !== false);
  return filled.length ? `?${new URLSearchParams(filled.map(([key, value]) => [key, String(value)]))}` : '';
}

export interface FiltroBusca {
  q: string;
  categoria?: string;
  inicio?: number;
}

export interface FiltroRegistros {
  livro?: string;
  categoria?: string;
  apenas_divergentes?: boolean;
  inicio?: number;
}

export interface FiltroEntidades {
  campanha_id?: string;
  tipo?: TipoEntidade;
  excluidas?: boolean;
}

export type FiltroSessoes = Pick<FiltroEntidades, 'campanha_id' | 'excluidas'>;

export const api = {
  situacao: () => request<Situacao>('/situacao'),
  campanhas: {
    listar: (excluidas: boolean) => request<CampanhaResumo[]>(`/campanhas?excluidas=${excluidas}`),
    abrir: (id: string) => request<CampanhaDetalhe>(campanha(id)),
    criar: (data: CampanhaCriar) => request<CampanhaDetalhe>('/campanhas', 'POST', data),
    editar: (id: string, data: CampanhaEditar) => request<CampanhaDetalhe>(campanha(id), 'PATCH', data),
    excluir: (id: string) => request<CampanhaDetalhe>(campanha(id), 'DELETE'),
    restaurar: (id: string) => request<CampanhaDetalhe>(`${campanha(id)}/restaurar`, 'POST'),
  },
  personagens: {
    listar: (excluidos: boolean) => request<PersonagemResumo[]>(`/personagens?excluidos=${excluidos}`),
    opcoes: () => request<OpcoesCriacao>('/personagens/opcoes'),
    abrir: (id: string) => request<PersonagemDetalhe>(personagem(id)),
    criar: (data: PersonagemCriar) => request<PersonagemDetalhe>('/personagens', 'POST', data),
    editar: (id: string, data: PersonagemEditar) => request<PersonagemDetalhe>(personagem(id), 'PATCH', data),
    excluir: (id: string) => request<PersonagemDetalhe>(personagem(id), 'DELETE'),
    restaurar: (id: string) => request<PersonagemDetalhe>(`${personagem(id)}/restaurar`, 'POST'),
    pv: (id: string, data: MudarPV) => request<PersonagemDetalhe>(`${personagem(id)}/pv`, 'POST', data),
    descansar: (id: string, data: Descansar) =>
      request<PersonagemDetalhe>(`${personagem(id)}/descanso`, 'POST', data),
    receberEquipamento: (id: string, refazer: boolean) =>
      request<PersonagemDetalhe>(`${personagem(id)}/equipamento-inicial`, 'POST', { refazer }),
    comprar: (id: string, data: Comprar) =>
      request<PersonagemDetalhe>(`${personagem(id)}/compra`, 'POST', data),
    vender: (id: string, data: Vender) => request<PersonagemDetalhe>(`${personagem(id)}/venda`, 'POST', data),
    exportar: (id: string) => request<PersonagemExportado>(`${personagem(id)}/exportar`),
    importar: (data: unknown) => request<PersonagemDetalhe>('/personagens/importar', 'POST', data),
  },
  combates: {
    listar: (excluidos: boolean) => request<CombateResumo[]>(`/combates?excluidos=${excluidos}`),
    abrir: (id: string) => request<CombateDetalhe>(combate(id)),
    criar: (data: CombateCriar) => request<CombateDetalhe>('/combates', 'POST', data),
    editar: (id: string, data: CombateEditar) => request<CombateDetalhe>(combate(id), 'PATCH', data),
    excluir: (id: string) => request<CombateDetalhe>(combate(id), 'DELETE'),
    restaurar: (id: string) => request<CombateDetalhe>(`${combate(id)}/restaurar`, 'POST'),
    agir: (id: string, data: EventoNovo) => request<CombateDetalhe>(`${combate(id)}/eventos`, 'POST', data),
    desfazer: (id: string) => request<CombateDetalhe>(`${combate(id)}/desfazer`, 'POST'),
    refazer: (id: string) => request<CombateDetalhe>(`${combate(id)}/refazer`, 'POST'),
    provisao: (niveis: number[]) => request<Dificuldade>('/combates/provisao', 'POST', { niveis }),
  },
  criaturas: {
    bestiario: () => request<MonstroLista[]>('/criaturas/bestiario'),
    listar: (excluidas: boolean) => request<CriaturaDetalhe[]>(`/criaturas?excluidas=${excluidas}`),
    criar: (data: CriaturaDados) => request<CriaturaDetalhe>('/criaturas', 'POST', data),
    editar: (id: string, data: CriaturaDados) => request<CriaturaDetalhe>(criatura(id), 'PUT', data),
    excluir: (id: string) => request<CriaturaDetalhe>(criatura(id), 'DELETE'),
    restaurar: (id: string) => request<CriaturaDetalhe>(`${criatura(id)}/restaurar`, 'POST'),
  },
  entidades: {
    campos: () => request<Record<TipoEntidade, Campo[]>>('/entidades/campos'),
    listar: (filtro: FiltroEntidades) => request<EntidadeResumo[]>(`/entidades${query({ ...filtro })}`),
    abrir: (id: string) => request<EntidadeDetalhe>(entidade(id)),
    criar: (data: EntidadeCriar) => request<EntidadeDetalhe>('/entidades', 'POST', data),
    editar: (id: string, data: EntidadeEditar) => request<EntidadeDetalhe>(entidade(id), 'PATCH', data),
    excluir: (id: string) => request<EntidadeDetalhe>(entidade(id), 'DELETE'),
    restaurar: (id: string) => request<EntidadeDetalhe>(`${entidade(id)}/restaurar`, 'POST'),
    lealdade: (id: string, data: MudarLealdade) => request<EntidadeDetalhe>(`${entidade(id)}/lealdade`, 'POST', data),
    ligar: (data: RelacaoCriar) => request<EntidadeDetalhe>('/relacoes', 'POST', data),
    editarLigacao: (id: string, data: RelacaoEditar) => request<RelacaoDetalhe>(relacao(id), 'PATCH', data),
    desligar: (id: string) => request<{ ok: boolean }>(relacao(id), 'DELETE'),
    visaoDosJogadores: (campanhaId: string) => request<VisaoJogadores>(`${campanha(campanhaId)}/jogadores`),
  },
  bastioes: {
    listar: (excluidos = false) => request<BastiaoResumo[]>(`/bastioes${query({ excluidos })}`),
    abrir: (id: string) => request<BastiaoDetalhe>(bastiao(id)),
    disponiveis: (personagemId: string) =>
      request<InstalacaoDisponivel[]>(`/bastioes/disponiveis/${encodeURIComponent(personagemId)}`),
    criar: (data: BastiaoCriar) => request<BastiaoDetalhe>('/bastioes', 'POST', data),
    editar: (id: string, data: BastiaoEditar) => request<BastiaoDetalhe>(bastiao(id), 'PATCH', data),
    excluir: (id: string) => request<BastiaoDetalhe>(bastiao(id), 'DELETE'),
    restaurar: (id: string) => request<BastiaoDetalhe>(`${bastiao(id)}/restaurar`, 'POST'),
    adicionar: (id: string, data: InstalacaoNova) =>
      request<BastiaoDetalhe>(`${bastiao(id)}/instalacoes`, 'POST', data),
    editarInstalacao: (id: string, instalacao: string, data: InstalacaoEditar) =>
      request<BastiaoDetalhe>(`${bastiao(id)}/instalacoes/${instalacao}`, 'PATCH', data),
    removerInstalacao: (id: string, instalacao: string) =>
      request<BastiaoDetalhe>(`${bastiao(id)}/instalacoes/${instalacao}`, 'DELETE'),
    ampliar: (id: string, instalacao: string, descontar: boolean) =>
      request<BastiaoDetalhe>(`${bastiao(id)}/instalacoes/${instalacao}/ampliar`, 'POST', { descontar }),
    cancelarOrdem: (id: string, instalacao: string) =>
      request<BastiaoDetalhe>(`${bastiao(id)}/instalacoes/${instalacao}/ordem`, 'DELETE'),
    muralha: (id: string, quadrados: number, descontar: boolean) =>
      request<BastiaoDetalhe>(`${bastiao(id)}/muralha`, 'POST', { quadrados, descontar }),
    cancelarObra: (id: string, obra: string) => request<BastiaoDetalhe>(`${bastiao(id)}/obras/${obra}`, 'DELETE'),
    reivindicar: (id: string, item: string, quantidade: number) =>
      request<BastiaoDetalhe>(`${bastiao(id)}/guardados/${item}/reivindicar`, 'POST', { quantidade }),
    orcar: (id: string, data: TurnoNovo) => request<OrdemDada[]>(`${bastiao(id)}/orcamento`, 'POST', data),
    turno: (id: string, data: TurnoNovo) => request<BastiaoDetalhe>(`${bastiao(id)}/turnos`, 'POST', data),
    evento: (id: string, turno: string, resposta: string, descontar: boolean) =>
      request<BastiaoDetalhe>(`${bastiao(id)}/turnos/${turno}/evento`, 'POST', { resposta, descontar }),
    anotar: (id: string, turno: string, notas: string) =>
      request<BastiaoDetalhe>(`${bastiao(id)}/turnos/${turno}`, 'PATCH', { notas }),
  },
  itensMagicos: {
    listar: () => request<ItemMagicoLista[]>('/itens-magicos'),
    proprios: (excluidos = false) => request<ItemProprio[]>(`/itens-magicos/proprios${query({ excluidos })}`),
    criar: (data: ItemProprioGravar) => request<ItemProprio>('/itens-magicos/proprios', 'POST', data),
    editar: (id: string, data: ItemProprioGravar) => request<ItemProprio>(`/itens-magicos/proprios/${id}`, 'PUT', data),
    excluir: (id: string) => request<ItemProprio>(`/itens-magicos/proprios/${id}`, 'DELETE'),
    restaurar: (id: string) => request<ItemProprio>(`/itens-magicos/proprios/${id}/restaurar`, 'POST'),
    entregar: (id: string, personagem_id: string) =>
      request<PersonagemDetalhe>(`/itens-magicos/proprios/${id}/entregar`, 'POST', { personagem_id }),
  },
  armadilhas: {
    doLivro: () => request<PerigosLista>('/armadilhas'),
    proprias: (excluidos = false) => request<ArmadilhaPropria[]>(`/armadilhas/proprias${query({ excluidos })}`),
    criar: (data: ArmadilhaGravar) => request<ArmadilhaPropria>('/armadilhas/proprias', 'POST', data),
    editar: (id: string, data: ArmadilhaGravar) => request<ArmadilhaPropria>(`/armadilhas/proprias/${id}`, 'PUT', data),
    excluir: (id: string) => request<ArmadilhaPropria>(`/armadilhas/proprias/${id}`, 'DELETE'),
    restaurar: (id: string) => request<ArmadilhaPropria>(`/armadilhas/proprias/${id}/restaurar`, 'POST'),
  },
  calendario: {
    abrir: (id: string, mes?: { ano: number; periodo: number }) =>
      request<CalendarioDetalhe | null>(`${campanha(id)}/calendario${query({ ...mes })}`),
    criar: (id: string, data: CalendarioCriar) => request<CalendarioDetalhe>(`${campanha(id)}/calendario`, 'POST', data),
    editar: (id: string, data: CalendarioEditar) =>
      request<CalendarioDetalhe>(`${campanha(id)}/calendario`, 'PATCH', data),
    mudarEstrutura: (id: string, data: EstruturaDoCalendario) =>
      request<CalendarioDetalhe>(`${campanha(id)}/calendario/estrutura`, 'PUT', data),
    avancar: (id: string, data: AvancarCalendario) =>
      request<CalendarioDetalhe>(`${campanha(id)}/calendario/avancar`, 'POST', data),
    marcar: (id: string, data: MarcoPedido) =>
      request<CalendarioDetalhe>(`${campanha(id)}/calendario/marcos`, 'POST', data),
    editarMarco: (id: string, marco: string, data: MarcoPedido) =>
      request<CalendarioDetalhe>(`${campanha(id)}/calendario/marcos/${marco}`, 'PUT', data),
    apagarMarco: (id: string, marco: string) =>
      request<CalendarioDetalhe>(`${campanha(id)}/calendario/marcos/${marco}`, 'DELETE'),
  },
  viagens: {
    listar: (excluidos = false) => request<ResumoDeEstrada[]>(`/viagens${query({ excluidos })}`),
    abrir: (id: string) => request<ViagemDetalhe>(viagem(id)),
    criar: (data: CriarNaCampanha) => request<ViagemDetalhe>('/viagens', 'POST', data),
    editar: (id: string, data: ViagemEditar) => request<ViagemDetalhe>(viagem(id), 'PATCH', data),
    excluir: (id: string) => request<ViagemDetalhe>(viagem(id), 'DELETE'),
    restaurar: (id: string) => request<ViagemDetalhe>(`${viagem(id)}/restaurar`, 'POST'),
    adicionarViajante: (id: string, data: ViajanteNovo) =>
      request<ViagemDetalhe>(`${viagem(id)}/viajantes`, 'POST', data),
    retirarViajante: (id: string, viajante: string) =>
      request<ViagemDetalhe>(`${viagem(id)}/viajantes/${viajante}`, 'DELETE'),
    novoEstagio: (id: string) => request<ViagemDetalhe>(`${viagem(id)}/estagios`, 'POST'),
    editarEstagio: (id: string, estagio: string, data: EstagioEditar) =>
      request<ViagemDetalhe>(`${viagem(id)}/estagios/${estagio}`, 'PATCH', data),
    retirarEstagio: (id: string, estagio: string) =>
      request<ViagemDetalhe>(`${viagem(id)}/estagios/${estagio}`, 'DELETE'),
    acao: (id: string, estagio: string, acao: 'clima' | 'distancia' | 'concluir') =>
      request<ViagemDetalhe>(`${viagem(id)}/estagios/${estagio}/${acao}`, 'POST'),
    testar: (id: string, estagio: string, data: TesteDeViagem) =>
      request<ViagemDetalhe>(`${viagem(id)}/estagios/${estagio}/testes`, 'POST', data),
  },
  perseguicoes: {
    listar: (excluidos = false) => request<ResumoDeEstrada[]>(`/perseguicoes${query({ excluidos })}`),
    abrir: (id: string) => request<PerseguicaoDetalhe>(perseguicao(id)),
    criar: (data: CriarNaCampanha) => request<PerseguicaoDetalhe>('/perseguicoes', 'POST', data),
    editar: (id: string, data: PerseguicaoEditar) => request<PerseguicaoDetalhe>(perseguicao(id), 'PATCH', data),
    excluir: (id: string) => request<PerseguicaoDetalhe>(perseguicao(id), 'DELETE'),
    restaurar: (id: string) => request<PerseguicaoDetalhe>(`${perseguicao(id)}/restaurar`, 'POST'),
    entrar: (id: string, data: CorredorNovo) =>
      request<PerseguicaoDetalhe>(`${perseguicao(id)}/participantes`, 'POST', data),
    editarParticipante: (id: string, corredor: string, data: CorredorEditar) =>
      request<PerseguicaoDetalhe>(`${perseguicao(id)}/participantes/${corredor}`, 'PATCH', data),
    retirar: (id: string, corredor: string) =>
      request<PerseguicaoDetalhe>(`${perseguicao(id)}/participantes/${corredor}`, 'DELETE'),
    turno: (id: string, data: TurnoDePerseguicao) =>
      request<PerseguicaoDetalhe>(`${perseguicao(id)}/turno`, 'POST', data),
    fuga: (id: string, fugas: FugaPedida[]) => request<PerseguicaoDetalhe>(`${perseguicao(id)}/fuga`, 'POST', { fugas }),
    desfazer: (id: string) => request<PerseguicaoDetalhe>(`${perseguicao(id)}/desfazer`, 'POST'),
  },
  sorteios: {
    tabelas: () => request<TabelaResumo[]>('/sorteios/tabelas'),
    tabela: (id: string) => request<TabelaDetalhe>(`/sorteios/tabelas/${encodeURIComponent(id)}`),
    sortear: (data: Sortear) => request<Sorteio>('/sorteios', 'POST', data),
    gerar: (data: Gerar) => request<Gerado>('/sorteios/gerar', 'POST', data),
    pnj: (data: GerarPnj) => request<PnjGerado>('/sorteios/pnj', 'POST', data),
    tesouro: (data: GerarTesouro) => request<Tesouro>('/sorteios/tesouro', 'POST', data),
    improviso: () => request<Improviso>('/sorteios/improviso'),
  },
  sessoes: {
    listar: (filtro: FiltroSessoes) => request<SessaoResumo[]>(`/sessoes${query({ ...filtro })}`),
    abrir: (id: string) => request<SessaoDetalhe>(sessao(id)),
    criar: (data: SessaoCriar) => request<SessaoDetalhe>('/sessoes', 'POST', data),
    editar: (id: string, data: SessaoEditar) => request<SessaoDetalhe>(sessao(id), 'PATCH', data),
    proxima: (id: string) => request<SessaoDetalhe>(`${sessao(id)}/proxima`, 'POST'),
    excluir: (id: string) => request<SessaoDetalhe>(sessao(id), 'DELETE'),
    restaurar: (id: string) => request<SessaoDetalhe>(`${sessao(id)}/restaurar`, 'POST'),
  },
  biblioteca: {
    magias: () => request<MagiaLista[]>('/biblioteca/magias'),
    equipamentos: () => request<EquipamentoLista[]>('/biblioteca/equipamentos'),
    loja: () => request<LojaLista>('/biblioteca/loja'),
    situacao: () => request<Biblioteca>('/biblioteca'),
    buscar: (filtro: FiltroBusca) => request<PaginaBusca>(`/biblioteca/busca${query({ ...filtro })}`),
    registros: (filtro: FiltroRegistros) => request<PaginaRegistros>(`/biblioteca/registros${query({ ...filtro })}`),
    registro: (chave: string) => request<RegistroDetalhe>(registro(chave)),
    secao: (id: string) => request<SecaoDetalhe>(`/biblioteca/secoes/${encodeURIComponent(id)}`),
    sumario: (livro: string) => request<ItemSumario[]>(`/biblioteca/livros/${encodeURIComponent(livro)}/sumario`),
    revisar: (chave: string, data: RevisaoGravar) =>
      request<RegistroDetalhe>(`${registro(chave)}/revisao`, 'PUT', data),
    desfazerRevisao: (chave: string) => request<RegistroDetalhe>(`${registro(chave)}/revisao`, 'DELETE'),
    corrigir: (chave: string, data: CorrecaoGravar) =>
      request<RegistroDetalhe>(`${registro(chave)}/correcoes`, 'PUT', data),
    desfazerCorrecao: (chave: string, campo: string) =>
      request<RegistroDetalhe>(`${registro(chave)}/correcoes${query({ campo })}`, 'DELETE'),
  },
  assistente: {
    estado: () => request<EstadoIA>('/assistente'),
    configurar: (data: ConfiguracaoIA) => request<EstadoIA>('/assistente/configuracao', 'PUT', data),
    liberar: () => request<EstadoIA>('/assistente/liberar', 'POST'),
    criar: (data: PedidoCriacao) => request<Proposta>('/assistente/criar', 'POST', data),
    baixar: (modelo: string, signal: AbortSignal) => events('/assistente/baixar', { modelo }, signal),
    falar: (data: Fala, signal: AbortSignal) => events('/assistente/pnj', data, signal),
    resumir: (texto: string, signal: AbortSignal) => events('/assistente/resumo', { texto }, signal),
    perguntar: (data: Pergunta, signal: AbortSignal) => events('/assistente/perguntar', data, signal),
  },
  backups: {
    listar: () => request<Backup[]>('/backups'),
    criar: () => request<Backup>('/backups', 'POST'),
    restaurar: (nome: string) =>
      request<BackupRestaurado>(`/backups/${encodeURIComponent(nome)}/restaurar`, 'POST'),
  },
};
