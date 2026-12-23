import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '@/services/api';
import type { PerseguicaoDetalhe, ViagemDetalhe } from '@/types';

export type TipoDeEstrada = 'viagens' | 'perseguicoes';
type Detalhes = { viagens: ViagemDetalhe; perseguicoes: PerseguicaoDetalhe };

const detailKey = (tipo: TipoDeEstrada, id: string) => [tipo, 'detalhe', id];

export const useLista = (tipo: TipoDeEstrada, excluidos: boolean) =>
  useQuery({ queryKey: [tipo, 'lista', excluidos], queryFn: () => api[tipo].listar(excluidos) });

export const useViagem = (id: string) => useQuery({ queryKey: detailKey('viagens', id), queryFn: () => api.viagens.abrir(id) });

export const usePerseguicao = (id: string) =>
  useQuery({ queryKey: detailKey('perseguicoes', id), queryFn: () => api.perseguicoes.abrir(id) });

/** Toda alteração devolve a viagem ou a perseguição inteira. */
export function useMudar<T, K extends TipoDeEstrada>(tipo: K, mutationFn: (input: T) => Promise<Detalhes[K]>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn,
    // Uma de cada vez: o servidor grava o estado inteiro, e duas juntas perderiam uma das mudanças.
    scope: { id: tipo },
    onSuccess: (item) => {
      client.setQueryData(detailKey(tipo, item.id), item);
      return client.invalidateQueries({ queryKey: [tipo, 'lista'] });
    },
  });
}
