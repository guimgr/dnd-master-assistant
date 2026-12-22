import { Link } from 'react-router-dom';

import { ErrorMessage, Loading, PageHeader, Panel } from '@/components/ui';
import { CampanhaGrid } from '@/features/campanhas/CampanhasPage';
import { useCampanhas } from '@/features/campanhas/queries';

export function PainelPage() {
  const { data, error, isPending, refetch } = useCampanhas();
  return (
    <>
      <PageHeader title="Painel inicial" />
      {isPending && <Loading />}
      {error && <ErrorMessage error={error} onRetry={refetch} />}
      {data?.length === 0 && (
        <Panel title="Comece por uma campanha">
          <p>
            Ela vai reunir personagens, sessões e anotações.{' '}
            <Link to="/campanhas" className="text-destaque underline">
              Ir para Campanhas
            </Link>
          </p>
        </Panel>
      )}
      {data && data.length > 0 && (
        <section className="space-y-3">
          <h2 className="text-lg">Campanhas recentes</h2>
          <CampanhaGrid campanhas={data.slice(0, 4)} />
        </section>
      )}
    </>
  );
}
