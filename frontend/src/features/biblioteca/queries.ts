import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api, type FiltroBusca, type FiltroRegistros } from '@/services/api';
import type { CorrecaoGravar, RegistroDetalhe, RevisaoGravar } from '@/types';

const ROOT = 'biblioteca';
const recordKey = (chave: string) => [ROOT, 'registro', chave];

export const useBiblioteca = () => useQuery({ queryKey: [ROOT, 'situacao'], queryFn: api.biblioteca.situacao });

export const useBusca = (filtro: FiltroBusca) =>
  useQuery({
    queryKey: [ROOT, 'busca', filtro],
    queryFn: () => api.biblioteca.buscar(filtro),
    enabled: filtro.q !== '',
    placeholderData: keepPreviousData,
  });

export const useRegistros = (filtro: FiltroRegistros) =>
  useQuery({
    queryKey: [ROOT, 'registros', filtro],
    queryFn: () => api.biblioteca.registros(filtro),
    placeholderData: keepPreviousData,
  });

export const useBestiario = () => useQuery({ queryKey: [ROOT, 'bestiario'], queryFn: api.criaturas.bestiario });

export const useMagias = () => useQuery({ queryKey: [ROOT, 'magias'], queryFn: api.biblioteca.magias });

export const useEquipamentos = () =>
  useQuery({ queryKey: [ROOT, 'equipamentos'], queryFn: api.biblioteca.equipamentos });

export const useLoja = () => useQuery({ queryKey: [ROOT, 'loja'], queryFn: api.biblioteca.loja });

export const useRegistro = (chave: string) =>
  useQuery({ queryKey: recordKey(chave), queryFn: () => api.biblioteca.registro(chave) });

export const useSecao = (id: string) =>
  useQuery({ queryKey: [ROOT, 'secao', id], queryFn: () => api.biblioteca.secao(id) });

export const useSumario = (livro: string) =>
  useQuery({ queryKey: [ROOT, 'sumario', livro], queryFn: () => api.biblioteca.sumario(livro) });

function useRegistroMutation<T>(mutationFn: (input: T) => Promise<RegistroDetalhe>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: (registro) => {
      client.setQueryData(recordKey(registro.chave), registro);
      // As listas e a contagem de divergências mudam com a revisão.
      return client.invalidateQueries({
        queryKey: [ROOT],
        predicate: ({ queryKey }) => queryKey[1] !== 'registro',
      });
    },
  });
}

export const useRevisar = (chave: string) =>
  useRegistroMutation((data: RevisaoGravar) => api.biblioteca.revisar(chave, data));
export const useDesfazerRevisao = (chave: string) =>
  useRegistroMutation((_: void) => api.biblioteca.desfazerRevisao(chave));
export const useCorrigir = (chave: string) =>
  useRegistroMutation((data: CorrecaoGravar) => api.biblioteca.corrigir(chave, data));
export const useDesfazerCorrecao = (chave: string) =>
  useRegistroMutation((campo: string) => api.biblioteca.desfazerCorrecao(chave, campo));
