import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';

import type { EventoIA } from '@/types';
import { useEstadoIA } from './queries';

/** Há um modelo escolhido e baixado neste computador. Fica vazio enquanto não se sabe. */
export function useIAPronta() {
  const { data } = useEstadoIA();
  return data && data.pronto && data.modelo !== null;
}

export const FaltaModelo = () => (
  <p>
    Falta preparar um modelo de IA neste computador.{' '}
    <Link to="/configuracoes" className="text-destaque underline">
      Abrir Configurações
    </Link>
  </p>
);

/** Texto que a IA escreve aos poucos. `escrever` devolve o texto pronto, ou nada se parou antes. */
export function useEscrita() {
  const controle = useRef<AbortController | null>(null);
  const [texto, setTexto] = useState('');
  const [avisos, setAvisos] = useState<string[]>([]);
  const [escrevendo, setEscrevendo] = useState(false);
  const [erro, setErro] = useState<Error | null>(null);
  useEffect(() => () => controle.current?.abort(), []);

  const escrever = async (pedir: (signal: AbortSignal) => AsyncIterable<EventoIA>) => {
    const atual = new AbortController();
    controle.current = atual;
    let pronto: string | undefined;
    setTexto('');
    setAvisos([]);
    setErro(null);
    setEscrevendo(true);
    try {
      for await (const evento of pedir(atual.signal)) {
        if (evento.tipo === 'texto') setTexto((antes) => antes + evento.texto);
        if (evento.tipo === 'erro') throw new Error(evento.detalhe);
        if (evento.tipo === 'fim') {
          pronto = evento.texto;
          setTexto(evento.texto ?? '');
          setAvisos(evento.avisos ?? []);
        }
      }
    } catch (error) {
      if (!atual.signal.aborted) setErro(error as Error);
    } finally {
      setEscrevendo(false);
    }
    return pronto || undefined;
  };
  const limpar = () => {
    setTexto('');
    setAvisos([]);
  };
  return { texto, avisos, escrevendo, erro, escrever, limpar, parar: () => controle.current?.abort() };
}
