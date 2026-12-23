import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '@/services/api';
import type { BastiaoDetalhe } from '@/types';

const ROOT = 'bastioes';
const detailKey = (id: string) => [ROOT, 'detalhe', id];

export const useBastioes = (excluidos = false) =>
  useQuery({ queryKey: [ROOT, 'lista', excluidos], queryFn: () => api.bastioes.listar(excluidos) });

export const useBastiao = (id: string) => useQuery({ queryKey: detailKey(id), queryFn: () => api.bastioes.abrir(id) });

export const useDisponiveis = (personagemId: string) =>
  useQuery({
    queryKey: [ROOT, 'disponiveis', personagemId],
    queryFn: () => api.bastioes.disponiveis(personagemId),
    enabled: personagemId !== '',
  });

/** Todas as alterações devolvem o bastião inteiro. O dinheiro e os itens também mudam a ficha do dono. */
export function useMudarBastiao<T>(mutationFn: (input: T) => Promise<BastiaoDetalhe>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn,
    // Uma de cada vez: o servidor grava o estado inteiro, e duas juntas perderiam uma das mudanças.
    scope: { id: ROOT },
    onSuccess: (bastiao) => {
      client.setQueryData(detailKey(bastiao.id), bastiao);
      void client.invalidateQueries({ queryKey: ['personagens'] });
      return client.invalidateQueries({ queryKey: [ROOT, 'lista'] });
    },
  });
}
