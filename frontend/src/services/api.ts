import type {
  Backup,
  BackupRestaurado,
  Biblioteca,
  CampanhaCriar,
  CampanhaDetalhe,
  CampanhaEditar,
  CampanhaResumo,
  CorrecaoGravar,
  ItemSumario,
  PaginaBusca,
  PaginaRegistros,
  RegistroDetalhe,
  RevisaoGravar,
  SecaoDetalhe,
  Situacao,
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

const campanha = (id: string) => `/campanhas/${encodeURIComponent(id)}`;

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
  biblioteca: {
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
