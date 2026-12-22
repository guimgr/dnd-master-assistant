import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '@/services/api';
import type { CampanhaDetalhe, CampanhaEditar } from '@/types';

const LISTS = ['campanhas', 'lista'];
const detailKey = (id: string) => ['campanhas', 'detalhe', id];

export const useCampanhas = (excluidas = false) =>
  useQuery({ queryKey: [...LISTS, { excluidas }], queryFn: () => api.campanhas.listar(excluidas) });

export const useCampanha = (id: string) =>
  useQuery({ queryKey: detailKey(id), queryFn: () => api.campanhas.abrir(id) });

function useCampanhaMutation<T>(mutationFn: (input: T) => Promise<CampanhaDetalhe>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: (campanha) => {
      client.setQueryData(detailKey(campanha.id), campanha);
      return client.invalidateQueries({ queryKey: LISTS });
    },
  });
}

export const useCriarCampanha = () => useCampanhaMutation(api.campanhas.criar);
export const useExcluirCampanha = () => useCampanhaMutation(api.campanhas.excluir);
export const useRestaurarCampanha = () => useCampanhaMutation(api.campanhas.restaurar);

export function useEditarCampanha(id: string) {
  const client = useQueryClient();
  return async (changes: CampanhaEditar) => {
    // Reabrir a campanha durante a gravação já mostra o texto novo.
    client.setQueryData<CampanhaDetalhe>(detailKey(id), (old) => old && { ...old, ...changes });
    await api.campanhas.editar(id, changes);
    await client.invalidateQueries({ queryKey: LISTS });
  };
}
