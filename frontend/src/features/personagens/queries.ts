import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '@/services/api';
import type { Comprar, Descansar, MudarPV, PersonagemDetalhe, PersonagemEditar, Vender } from '@/types';

const LISTS = ['personagens', 'lista'];
const detailKey = (id: string) => ['personagens', 'detalhe', id];
/** Campos que o servidor mescla chave a chave, em vez de substituir. */
const MERGED = new Set(['atributos', 'escolhas', 'moedas', 'espacos_gastos', 'recursos_gastos']);

export const usePersonagens = (excluidos = false) =>
  useQuery({ queryKey: [...LISTS, { excluidos }], queryFn: () => api.personagens.listar(excluidos) });

export const usePersonagem = (id: string) =>
  useQuery({ queryKey: detailKey(id), queryFn: () => api.personagens.abrir(id) });

export const useOpcoes = () =>
  useQuery({ queryKey: ['personagens', 'opcoes'], queryFn: api.personagens.opcoes, staleTime: 60_000 });

function usePersonagemMutation<T>(mutationFn: (input: T) => Promise<PersonagemDetalhe>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: (personagem) => {
      client.setQueryData(detailKey(personagem.id), personagem);
      return client.invalidateQueries({ queryKey: LISTS });
    },
  });
}

export const useCriarPersonagem = () => usePersonagemMutation(api.personagens.criar);
export const useImportarPersonagem = () => usePersonagemMutation(api.personagens.importar);
export const useExcluirPersonagem = () => usePersonagemMutation(api.personagens.excluir);
export const useRestaurarPersonagem = () => usePersonagemMutation(api.personagens.restaurar);

export type Acao =
  | ({ acao: 'editar' } & PersonagemEditar)
  | ({ acao: 'pv' } & MudarPV)
  | ({ acao: 'descansar' } & Descansar)
  | ({ acao: 'comprar' } & Comprar)
  | ({ acao: 'vender' } & Vender)
  | { acao: 'equipamento'; refazer: boolean };

function send(id: string, acao: Acao) {
  switch (acao.acao) {
    case 'editar': {
      const { acao: _, ...data } = acao;
      return api.personagens.editar(id, data);
    }
    case 'pv':
      return api.personagens.pv(id, { tipo: acao.tipo, valor: acao.valor, critico: acao.critico });
    case 'descansar':
      return api.personagens.descansar(id, { tipo: acao.tipo, dados: acao.dados });
    case 'comprar': {
      const { acao: _, ...data } = acao;
      return api.personagens.comprar(id, data);
    }
    case 'vender': {
      const { acao: _, ...data } = acao;
      return api.personagens.vender(id, data);
    }
    case 'equipamento':
      return api.personagens.receberEquipamento(id, acao.refazer);
  }
}

function merge<T extends object>(old: T, changes: Partial<T> | undefined): T {
  const next = { ...old, ...changes };
  for (const key of Object.keys(changes ?? {}) as (keyof T)[]) {
    if (MERGED.has(String(key))) next[key] = { ...old[key], ...changes?.[key] };
  }
  return next;
}

/**
 * Altera a ficha. A tela muda na hora, e os números chegam com a resposta.
 * As gravações do mesmo personagem saem uma de cada vez, na ordem dos cliques.
 */
export function useAlterar(id: string) {
  const client = useQueryClient();
  const key = detailKey(id);
  return useMutation({
    mutationKey: key,
    scope: { id: `personagem:${id}` },
    mutationFn: (acao: Acao) => send(id, acao),
    onMutate: async (acao) => {
      if (acao.acao !== 'editar') return;
      await client.cancelQueries({ queryKey: key });
      client.setQueryData<PersonagemDetalhe>(
        key,
        (old) =>
          old && {
            ...old,
            ...(acao.nome && { nome: acao.nome }),
            ficha: merge(old.ficha, acao.ficha),
            estado: merge(old.estado, acao.estado),
          },
      );
    },
    onSuccess: (personagem) => {
      // Com outra gravação na fila, esta resposta já está velha.
      if (client.isMutating({ mutationKey: key }) > 1) return;
      client.setQueryData(key, personagem);
      void client.invalidateQueries({ queryKey: LISTS });
    },
    onError: () => client.invalidateQueries({ queryKey: key }),
  });
}
