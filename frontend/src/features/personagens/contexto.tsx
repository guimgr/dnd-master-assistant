import { createContext, use, type ReactNode } from 'react';

import type { Estado, Ficha, PersonagemDetalhe } from '@/types';
import { useAlterar, type Acao } from './queries';

interface FichaAberta {
  personagem: PersonagemDetalhe;
  alterar: (acao: Acao) => void;
  /** Igual a `alterar`, mas avisa quando terminou. */
  alterarEEsperar: (acao: Acao) => Promise<PersonagemDetalhe>;
  ficha: (mudancas: Partial<Ficha>) => void;
  estado: (mudancas: Partial<Estado>) => void;
  gravando: boolean;
  erro: Error | null;
}

const Contexto = createContext<FichaAberta | null>(null);

export function useFicha() {
  const contexto = use(Contexto);
  if (!contexto) throw new Error('useFicha precisa estar dentro de FichaProvider');
  return contexto;
}

export function FichaProvider({ personagem, children }: { personagem: PersonagemDetalhe; children: ReactNode }) {
  const { mutate, mutateAsync, isPending, error } = useAlterar(personagem.id);
  return (
    <Contexto
      value={{
        personagem,
        alterar: mutate,
        alterarEEsperar: mutateAsync,
        ficha: (ficha) => mutate({ acao: 'editar', ficha }),
        estado: (estado) => mutate({ acao: 'editar', estado }),
        gravando: isPending,
        erro: error,
      }}
    >
      {children}
    </Contexto>
  );
}
