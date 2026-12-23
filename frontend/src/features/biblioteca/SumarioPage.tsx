import { ChevronRight } from 'lucide-react';
import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';

import { ErrorMessage, Loading, PageHeader } from '@/components/ui';
import type { ItemSumario } from '@/types';
import { Breadcrumb } from './partes';
import { useSumario } from './queries';

export function SumarioPage() {
  const { livro = '' } = useParams();
  const { data, error, isPending, refetch } = useSumario(livro);
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;

  const children = new Map<number | null, ItemSumario[]>();
  for (const item of data) {
    children.set(item.secao_mae_id, [...(children.get(item.secao_mae_id) ?? []), item]);
  }
  return (
    <>
      <Breadcrumb caminho={[]} />
      <PageHeader title="Sumário" />
      <Branch items={children.get(null) ?? []} tree={children} />
    </>
  );
}

type Tree = Map<number | null, ItemSumario[]>;

function Branch({ items, tree }: { items: ItemSumario[]; tree: Tree }) {
  return (
    <ul className="space-y-1">
      {items.map((item) => (
        <Item key={item.id} item={item} tree={tree} />
      ))}
    </ul>
  );
}

/** O botão abre as partes de dentro; o título leva ao texto. */
function Item({ item, tree }: { item: ItemSumario; tree: Tree }) {
  const [open, setOpen] = useState(false);
  const nested = tree.get(item.id);
  return (
    <li>
      <div className="flex items-start gap-1">
        {nested ? (
          <button
            type="button"
            aria-expanded={open}
            aria-label={`Partes de ${item.titulo}`}
            onClick={() => setOpen(!open)}
            className="grid size-8 shrink-0 place-items-center rounded-md hover:bg-borda/40"
          >
            <ChevronRight aria-hidden className={`size-4 transition-transform ${open ? 'rotate-90' : ''}`} />
          </button>
        ) : (
          <span className="w-8 shrink-0" />
        )}
        <p className="min-w-0 py-1">
          <Link to={`/regras/secoes/${item.id}`} className="text-destaque underline">
            {item.titulo}
          </Link>{' '}
          <span className="text-sm text-suave">p. {item.pagina}</span>
        </p>
      </div>
      {nested && open && (
        <div className="ml-4 border-l border-borda pl-2">
          <Branch items={nested} tree={tree} />
        </div>
      )}
    </li>
  );
}
