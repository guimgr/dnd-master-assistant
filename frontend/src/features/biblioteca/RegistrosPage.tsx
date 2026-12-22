import { Link, useSearchParams } from 'react-router-dom';

import { ErrorMessage, Loading, PageHeader, Panel } from '@/components/ui';
import { Breadcrumb, Citation, Pagination, SituationBadge } from './partes';
import { useRegistros } from './queries';
import { CATEGORIAS, categoryLabel } from './rotulos';

const PAGE_SIZE = 50;

export function RegistrosPage() {
  const [params, setParams] = useSearchParams();
  const categoria = params.get('categoria') ?? '';
  const livro = params.get('livro') ?? '';
  const divergentes = params.has('divergentes');
  const start = Number(params.get('inicio')) || 0;
  const { data, error, isPending, refetch } = useRegistros({
    livro,
    categoria,
    apenas_divergentes: divergentes,
    inicio: start,
  });
  const title = divergentes ? 'Divergências para revisar' : (CATEGORIAS[categoria]?.[1] ?? 'Registros');

  return (
    <>
      <Breadcrumb caminho={[]} />
      <PageHeader title={title} />
      {isPending && <Loading />}
      {error && <ErrorMessage error={error} onRetry={refetch} />}
      {data?.total === 0 && (
        <Panel>
          <p>{divergentes ? 'Nenhuma divergência pendente.' : 'Nenhum registro nesta categoria.'}</p>
        </Panel>
      )}
      <ul className="grid gap-2 sm:grid-cols-2">
        {data?.registros.map((registro) => (
          <li key={registro.chave} className="min-w-0">
            <Link
              to={`/regras/registros/${encodeURIComponent(registro.chave)}`}
              className="block h-full rounded-md border border-borda bg-painel px-4 py-3 hover:border-destaque"
            >
              <span className="flex flex-wrap items-baseline justify-between gap-x-3">
                <strong className="font-medium break-words">{registro.nome}</strong>
                <Citation referencia={registro.referencia} />
              </span>
              <span className="mt-1 flex flex-wrap items-center gap-2 text-sm text-suave">
                {divergentes && categoryLabel(registro.categoria)}
                <SituationBadge situacao={registro.situacao} />
                {registro.divergencias > 0 && (registro.situacao === 'extraido' || registro.situacao === 'consistente') && (
                  <span className="text-perigo">
                    {registro.divergencias} {registro.divergencias === 1 ? 'divergência' : 'divergências'}
                  </span>
                )}
              </span>
            </Link>
          </li>
        ))}
      </ul>
      {data && (
        <Pagination
          total={data.total}
          start={start}
          size={PAGE_SIZE}
          onChange={(inicio) => {
            const next = new URLSearchParams(params);
            next.set('inicio', String(inicio));
            setParams(next);
            window.scrollTo(0, 0);
          }}
        />
      )}
    </>
  );
}
