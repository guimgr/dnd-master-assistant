import { useEffect, useRef, useState } from 'react';

import { api } from '@/services/api';
import type { EventoFim, Fonte, Pergunta } from '@/types';

export interface Troca {
  id: string;
  pergunta: string;
  texto: string;
  fontes: Fonte[];
  fim?: EventoFim;
  erro?: string;
}

const GUARDADA = 'assistente:conversa';

/** A conversa vale enquanto a aba está aberta. Quem quiser guardar copia a resposta. */
function lerGuardada(): Troca[] {
  try {
    return JSON.parse(sessionStorage.getItem(GUARDADA) ?? '[]');
  } catch {
    return [];
  }
}

export function useConversa() {
  const [trocas, setTrocas] = useState<Troca[]>(lerGuardada);
  const [respondendo, setRespondendo] = useState(false);
  const controle = useRef<AbortController | null>(null);

  useEffect(() => () => controle.current?.abort(), []);
  useEffect(() => {
    if (!respondendo) sessionStorage.setItem(GUARDADA, JSON.stringify(trocas));
  }, [trocas, respondendo]);

  const mudar = (id: string, parte: (troca: Troca) => Partial<Troca>) =>
    setTrocas((atuais) => atuais.map((troca) => (troca.id === id ? { ...troca, ...parte(troca) } : troca)));

  const perguntar = async (dados: Pergunta) => {
    const id = `${Date.now()}`;
    const atual = new AbortController();
    controle.current = atual;
    const anterior = trocas.at(-1)?.pergunta ?? '';
    setTrocas([...trocas, { id, pergunta: dados.pergunta, texto: '', fontes: [] }]);
    setRespondendo(true);
    try {
      for await (const evento of api.assistente.perguntar({ ...dados, anterior }, atual.signal)) {
        if (evento.tipo === 'fontes') mudar(id, () => ({ fontes: evento.fontes }));
        if (evento.tipo === 'texto') mudar(id, (troca) => ({ texto: troca.texto + evento.texto }));
        if (evento.tipo === 'fim') mudar(id, () => ({ fim: evento, texto: evento.texto }));
        if (evento.tipo === 'erro') mudar(id, () => ({ erro: evento.detalhe }));
      }
    } catch (error) {
      mudar(id, () => ({ erro: atual.signal.aborted ? 'Resposta interrompida.' : (error as Error).message }));
    } finally {
      setRespondendo(false);
    }
  };

  return {
    trocas,
    respondendo,
    perguntar,
    parar: () => controle.current?.abort(),
    limpar: () => setTrocas([]),
  };
}
