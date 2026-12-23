import { createContext, use, type ReactNode } from 'react';

import type { CombateDetalhe, Combatente } from '@/types';
import { useAgir, type Acao } from './queries';

interface CombateAberto {
  combate: CombateDetalhe;
  agir: (acao: Acao) => void;
  agirEEsperar: (acao: Acao) => Promise<CombateDetalhe>;
  gravando: boolean;
  erro: Error | null;
}

const Contexto = createContext<CombateAberto | null>(null);

export function useCombateAberto() {
  const contexto = use(Contexto);
  if (!contexto) throw new Error('useCombateAberto precisa estar dentro de CombateProvider');
  return contexto;
}

export function CombateProvider({ combate, children }: { combate: CombateDetalhe; children: ReactNode }) {
  const { mutate, mutateAsync, isPending, error } = useAgir(combate.id);
  return (
    <Contexto value={{ combate, agir: mutate, agirEEsperar: mutateAsync, gravando: isPending, erro: error }}>
      {children}
    </Contexto>
  );
}

/** Quem já tem Iniciativa, na ordem, e depois quem ainda não tem. */
export function naOrdem({ batalha }: CombateDetalhe): Combatente[] {
  const { ordem = [], combatentes = [] } = batalha;
  const porId = new Map(combatentes.map((item) => [item.id, item]));
  return [...ordem.flatMap((id) => porId.get(id) ?? []), ...combatentes.filter(({ id }) => !ordem.includes(id))];
}

/** Está com 0 PV e joga contra a morte, em vez de morrer na hora. */
export const morrendo = ({ morto, pv_atual, personagem_id, cai_inconsciente }: Combatente) =>
  !morto && pv_atual === 0 && Boolean(personagem_id || cai_inconsciente);
