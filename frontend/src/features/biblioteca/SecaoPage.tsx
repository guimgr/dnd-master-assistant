import { Link, useParams } from 'react-router-dom';

import { ErrorMessage, Loading, PageHeader, Panel } from '@/components/ui';
import { Blocos } from './Blocos';
import { BookPage, Breadcrumb, Citation } from './partes';
import { useSecao } from './queries';

export function SecaoPage() {
  const { id = '' } = useParams();
  const { data, error, isPending, refetch } = useSecao(id);
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  return (
    <>
      <Breadcrumb caminho={data.caminho} />
      <PageHeader title={data.titulo}>
        <Citation referencia={data.referencia} />
      </PageHeader>
      <div className="space-y-6">
        {data.blocos.length > 0 && (
          <Panel>
            <Blocos blocos={data.blocos} />
          </Panel>
        )}
        {data.filhas.length > 0 && (
          <Panel title="Nesta seção">
            <ul className="space-y-1">
              {data.filhas.map((filha) => (
                <li key={filha.id} className="flex justify-between gap-3">
                  <Link to={`/regras/secoes/${filha.id}`} className="text-destaque underline">
                    {filha.titulo}
                  </Link>
                  <span className="text-sm whitespace-nowrap text-suave">p. {filha.pagina}</span>
                </li>
              ))}
            </ul>
          </Panel>
        )}
        <BookPage key={id} referencia={data.referencia} />
      </div>
    </>
  );
}
