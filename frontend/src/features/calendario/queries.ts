import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '@/services/api';
import type { CalendarioDetalhe } from '@/types';

export type Mes = { ano: number; periodo: number };

const key = (campanhaId: string) => ['calendario', campanhaId];

/** Sem mês, abre no de hoje. Nulo quando a campanha não tem calendário. */
export const useCalendario = (campanhaId: string, mes?: Mes) =>
  useQuery({
    queryKey: [...key(campanhaId), mes ?? 'hoje'],
    queryFn: () => api.calendario.abrir(campanhaId, mes),
    placeholderData: keepPreviousData,
  });

export function useMudarCalendario<T>(campanhaId: string, mutationFn: (input: T) => Promise<CalendarioDetalhe>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn,
    // Uma de cada vez: o servidor grava o calendário inteiro.
    scope: { id: 'calendario' },
    onSuccess: () => client.invalidateQueries({ queryKey: key(campanhaId) }),
  });
}
