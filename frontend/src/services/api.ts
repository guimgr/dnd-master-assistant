import type {
  Backup,
  BackupRestaurado,
  BastiaoCriar,
  BastiaoDetalhe,
  BastiaoEditar,
  BastiaoResumo,
  Biblioteca,
  CampanhaCriar,
  CampanhaDetalhe,
  CampanhaEditar,
  CampanhaResumo,
  Campo,
  CorrecaoGravar,
  CombateCriar,
  CombateDetalhe,
  CombateEditar,
  CombateResumo,
  Comprar,
  CriaturaDados,
  CriaturaDetalhe,
  Descansar,
  Dificuldade,
  EntidadeCriar,
  EntidadeDetalhe,
  EntidadeEditar,
  EntidadeResumo,
  EquipamentoLista,
  EventoNovo,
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
  MagiaLista,
  MudarLealdade,
  MudarPV,
  OpcoesCriacao,
  OrdemDada,
  PaginaBusca,
  PaginaRegistros,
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
  TipoEntidade,
  TurnoNovo,
  Vender,
  VisaoJogadores,
} from '@/types';

async function request<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error('O aplicativo não está respondendo. Verifique se a janela dele continua aberta.');
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new Error(typeof data?.detail === 'string' ? data.detail : 'Não foi possível concluir. Confira os dados.');
  }
  return response.json();
}

const bastiao = (id: string) => `/bastioes/${encodeURIComponent(id)}`;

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
  sorteios: {
    tabelas: () => request<TabelaResumo[]>('/sorteios/tabelas'),
    tabela: (id: string) => request<TabelaDetalhe>(`/sorteios/tabelas/${encodeURIComponent(id)}`),
    sortear: (data: Sortear) => request<Sorteio>('/sorteios', 'POST', data),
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
  backups: {
    listar: () => request<Backup[]>('/backups'),
    criar: () => request<Backup>('/backups', 'POST'),
    restaurar: (nome: string) =>
      request<BackupRestaurado>(`/backups/${encodeURIComponent(nome)}/restaurar`, 'POST'),
  },
};
