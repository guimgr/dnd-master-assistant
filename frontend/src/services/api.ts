import type {
  Backup,
  BackupRestaurado,
  CampanhaCriar,
  CampanhaDetalhe,
  CampanhaEditar,
  CampanhaResumo,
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
  backups: {
    listar: () => request<Backup[]>('/backups'),
    criar: () => request<Backup>('/backups', 'POST'),
    restaurar: (nome: string) =>
      request<BackupRestaurado>(`/backups/${encodeURIComponent(nome)}/restaurar`, 'POST'),
  },
};
