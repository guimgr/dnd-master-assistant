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

function Branch({ items, tree }: { items: ItemSumario[]; tree: Map<number | null, ItemSumario[]> }) {
  return (
    <ul className="space-y-1">
      {items.map((item) => {
        const nested = tree.get(item.id);
        const link = (
          <>
            <Link to={`/regras/secoes/${item.id}`} className="text-destaque underline">
              {item.titulo}
            </Link>{' '}
            <span className="text-sm text-suave">p. {item.pagina}</span>
          </>
        );
        return (
          <li key={item.id}>
            {nested ? (
              <details>
                <summary className="cursor-pointer py-1">{link}</summary>
                <div className="ml-2 border-l border-borda pl-4">
                  <Branch items={nested} tree={tree} />
                </div>
              </details>
            ) : (
              <p className="py-1 pl-4">{link}</p>
            )}
          </li>
        );
      })}
    </ul>
  );
}
