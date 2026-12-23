import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api, type FiltroSessoes } from '@/services/api';
import type { SessaoDetalhe, SessaoEditar } from '@/types';

const ROOT = 'sessoes';
const detailKey = (id: string) => [ROOT, 'detalhe', id];

export const useSessoes = (filtro: FiltroSessoes) =>
  useQuery({ queryKey: [ROOT, 'lista', filtro], queryFn: () => api.sessoes.listar(filtro) });

export const useSessao = (id: string) => useQuery({ queryKey: detailKey(id), queryFn: () => api.sessoes.abrir(id) });

function useSessaoMutation<T>(mutationFn: (input: T) => Promise<SessaoDetalhe>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: (sessao) => {
      client.setQueryData(detailKey(sessao.id), sessao);
      return client.invalidateQueries({ queryKey: [ROOT, 'lista'] });
    },
  });
}

export const useCriarSessao = () => useSessaoMutation(api.sessoes.criar);
export const useProximaSessao = () => useSessaoMutation(api.sessoes.proxima);
export const useExcluirSessao = () => useSessaoMutation(api.sessoes.excluir);
export const useRestaurarSessao = () => useSessaoMutation(api.sessoes.restaurar);

const PARTES = ['objetivos', 'cenas', 'pistas', 'recompensas', 'registro'] as const;

export function useEditarSessao(id: string) {
  const client = useQueryClient();
  return async (changes: SessaoEditar) => {
    const partes = Object.fromEntries(PARTES.filter((key) => key in changes).map((key) => [key, changes[key]]));
    const base = Object.fromEntries(Object.entries(changes).filter(([key]) => !(key in partes)));
    // Reabrir a página durante a gravação já mostra o texto novo.
    client.setQueryData<SessaoDetalhe>(
      detailKey(id),
      (old) => old && { ...old, ...base, dados: { ...old.dados, ...partes } },
    );
    client.setQueryData(detailKey(id), await api.sessoes.editar(id, changes));
    await client.invalidateQueries({ queryKey: [ROOT, 'lista'] });
  };
}
