import { Dices } from 'lucide-react';
import type { ReactNode } from 'react';

import { Button } from '@/components/ui';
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

/** Um resultado em uma lista `dl`, com o selo da origem e o botão de jogar de novo. */
export const LinhaSorteada = ({
  rotulo,
  texto,
  grande,
  ocupado,
  onJogar,
  children,
}: {
  rotulo: string;
  texto: string;
  grande: boolean;
  ocupado: boolean;
  onJogar: () => void;
  children: ReactNode;
}) => (
  <div className="flex items-start justify-between gap-3 py-3">
    <div className="min-w-0">
      <dt className="text-sm text-suave">{rotulo}</dt>
      <dd className={`break-words ${grande ? 'text-xl' : ''}`}>{texto}</dd>
      <dd className="mt-1 flex flex-wrap gap-2">{children}</dd>
    </div>
    <Button className="shrink-0 px-3" aria-label={`Jogar de novo: ${rotulo}`} disabled={ocupado} onClick={onJogar}>
      <Dices aria-hidden className="size-4" />
    </Button>
  </div>
);
