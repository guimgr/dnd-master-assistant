import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '@/services/api';
import type { CombateDetalhe, CriaturaDados, EventoNovo } from '@/types';

const ROOT = 'combates';
const detailKey = (id: string) => [ROOT, 'detalhe', id];
const CREATURES = ['criaturas'];

export const useCombates = (excluidos = false) =>
  useQuery({ queryKey: [ROOT, 'lista', { excluidos }], queryFn: () => api.combates.listar(excluidos) });

/** Ao voltar para a janela, busca de novo: a ficha pode ter mudado em outra aba. */
export const useCombate = (id: string) =>
  useQuery({ queryKey: detailKey(id), queryFn: () => api.combates.abrir(id), refetchOnWindowFocus: 'always' });

export const useProvisao = (niveis: number[]) =>
  useQuery({ queryKey: [ROOT, 'provisao', niveis], queryFn: () => api.combates.provisao(niveis), placeholderData: keepPreviousData });

function useCombateMutation<T>(mutationFn: (input: T) => Promise<CombateDetalhe>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: (combate) => {
      client.setQueryData(detailKey(combate.id), combate);
      return client.invalidateQueries({ queryKey: [ROOT, 'lista'] });
    },
  });
}

export const useCriarCombate = () => useCombateMutation(api.combates.criar);
export const useExcluirCombate = () => useCombateMutation(api.combates.excluir);
export const useRestaurarCombate = () => useCombateMutation(api.combates.restaurar);

export type Acao = EventoNovo | 'desfazer' | 'refazer';

/** Os eventos do mesmo combate saem um de cada vez, na ordem dos cliques. */
export function useAgir(id: string) {
  const client = useQueryClient();
  return useMutation({
    scope: { id: `combate:${id}` },
    mutationFn: (acao: Acao) => {
      if (acao === 'desfazer') return api.combates.desfazer(id);
      if (acao === 'refazer') return api.combates.refazer(id);
      return api.combates.agir(id, acao);
    },
    onSuccess: (combate) => {
      client.setQueryData(detailKey(id), combate);
      void client.invalidateQueries({ queryKey: [ROOT, 'lista'] });
      // O dano e as condições também mudam a ficha.
      void client.invalidateQueries({ queryKey: ['personagens'] });
    },
    onError: () => client.invalidateQueries({ queryKey: detailKey(id) }),
  });
}

export const useCriaturas = (excluidas = false) =>
  useQuery({ queryKey: [...CREATURES, { excluidas }], queryFn: () => api.criaturas.listar(excluidas) });

function useCriaturaMutation<T, R>(mutationFn: (input: T) => Promise<R>) {
  const client = useQueryClient();
  return useMutation({ mutationFn, onSuccess: () => client.invalidateQueries({ queryKey: CREATURES }) });
}

export const useGravarCriatura = () =>
  useCriaturaMutation(({ id, dados }: { id?: string; dados: CriaturaDados }) =>
    id ? api.criaturas.editar(id, dados) : api.criaturas.criar(dados),
  );
export const useExcluirCriatura = () => useCriaturaMutation(api.criaturas.excluir);
export const useRestaurarCriatura = () => useCriaturaMutation(api.criaturas.restaurar);
