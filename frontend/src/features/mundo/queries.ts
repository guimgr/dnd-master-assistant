import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api, type FiltroEntidades } from '@/services/api';
import type { EntidadeDetalhe, EntidadeEditar, RelacaoEditar } from '@/types';

const ROOT = 'entidades';
const detailKey = (id: string) => [ROOT, 'detalhe', id];

export const useCampos = () =>
  useQuery({ queryKey: ['campos-entidades'], queryFn: api.entidades.campos, staleTime: Infinity });

export const useEntidades = (filtro: FiltroEntidades) =>
  useQuery({ queryKey: [ROOT, 'lista', filtro], queryFn: () => api.entidades.listar(filtro) });

export const useEntidade = (id: string) =>
  useQuery({ queryKey: detailKey(id), queryFn: () => api.entidades.abrir(id) });

/** Sempre lida de novo: é a tela que os jogadores vão ver. */
export const useVisaoDosJogadores = (campanhaId: string) =>
  useQuery({
    queryKey: [ROOT, 'jogadores', campanhaId],
    queryFn: () => api.entidades.visaoDosJogadores(campanhaId),
    gcTime: 0,
  });

function useEntidadeMutation<T>(mutationFn: (input: T) => Promise<EntidadeDetalhe>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn,
    // Uma mudança aparece também nas relações das outras entidades.
    onSuccess: (entidade) => {
      client.setQueryData(detailKey(entidade.id), entidade);
      return client.invalidateQueries({ queryKey: [ROOT] });
    },
  });
}

export const useCriarEntidade = () => useEntidadeMutation(api.entidades.criar);
export const useExcluirEntidade = () => useEntidadeMutation(api.entidades.excluir);
export const useRestaurarEntidade = () => useEntidadeMutation(api.entidades.restaurar);
export const useLigar = () => useEntidadeMutation(api.entidades.ligar);

/** Para quando a entidade acabou de ser criada. */
export function useEditarQualquer() {
  const client = useQueryClient();
  return async (id: string, changes: EntidadeEditar) => {
    const { renome: _, dados, ...base } = changes;
    // Abrir a página durante a gravação já mostra o texto novo.
    client.setQueryData<EntidadeDetalhe>(
      detailKey(id),
      (old) => old && { ...old, ...base, dados: { ...old.dados, ...dados } },
    );
    client.setQueryData(detailKey(id), await api.entidades.editar(id, changes));
    await client.invalidateQueries({ queryKey: [ROOT, 'lista'] });
  };
}

export function useEditarEntidade(id: string) {
  const editar = useEditarQualquer();
  return (changes: EntidadeEditar) => editar(id, changes);
}

export function useMudarRelacao() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ id, mudanca }: { id: string; mudanca: RelacaoEditar | 'desligar' }): Promise<unknown> =>
      mudanca === 'desligar' ? api.entidades.desligar(id) : api.entidades.editarLigacao(id, mudanca),
    onSuccess: () => client.invalidateQueries({ queryKey: [ROOT] }),
  });
}
