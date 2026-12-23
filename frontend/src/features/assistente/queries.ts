import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef, useState } from 'react';

import { api } from '@/services/api';

const ESTADO = ['assistente'];

export const useEstadoIA = () => useQuery({ queryKey: ESTADO, queryFn: api.assistente.estado });

export function useMudarIA<T = void>(mutationFn: (dados: T) => ReturnType<typeof api.assistente.estado>) {
  const client = useQueryClient();
  return useMutation({ mutationFn, onSuccess: (estado) => client.setQueryData(ESTADO, estado) });
}

/** Baixa um modelo pelo Ollama. Parar e voltar depois continua de onde parou. */
export function useBaixar() {
  const client = useQueryClient();
  const controle = useRef<AbortController | null>(null);
  const [andamento, setAndamento] = useState<{ modelo: string; baixado: number; total: number } | null>(null);
  const [erro, setErro] = useState<Error | null>(null);
  useEffect(() => () => controle.current?.abort(), []);

  const baixar = async (modelo: string) => {
    const atual = new AbortController();
    controle.current = atual;
    setErro(null);
    setAndamento({ modelo, baixado: 0, total: 0 });
    try {
      for await (const evento of api.assistente.baixar(modelo, atual.signal)) {
        if (evento.tipo === 'progresso') setAndamento({ modelo, baixado: evento.baixado, total: evento.total });
        if (evento.tipo === 'erro') setErro(new Error(evento.detalhe));
      }
    } catch (error) {
      if (!atual.signal.aborted) setErro(error as Error);
    } finally {
      setAndamento(null);
      void client.invalidateQueries({ queryKey: ESTADO });
    }
  };
  return { andamento, erro, baixar, parar: () => controle.current?.abort() };
}
