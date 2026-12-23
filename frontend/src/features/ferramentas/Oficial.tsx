import type { ReactNode } from 'react';

import type { TabelaResumo } from '@/types';

const LIVRO: Record<string, string> = { dmg: 'Livro do Mestre', phb: 'Livro do Jogador' };

/** Diz de onde veio um resultado. O que é inventado ou sorteado sem tabela usa `SemTabela`. */
export const Oficial = ({ referencia }: { referencia: TabelaResumo['ref'] }) => (
  <span className="inline-block rounded border border-destaque px-1.5 py-0.5 text-xs text-destaque">
    Tabela oficial · {LIVRO[referencia.livro] ?? referencia.livro}, p. {referencia.pagina}
  </span>
);

export const SemTabela = ({ children }: { children: ReactNode }) => (
  <span className="inline-block rounded border border-dashed border-suave px-1.5 py-0.5 text-xs text-suave">{children}</span>
);
