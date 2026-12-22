import { Link } from 'react-router-dom';

import { ErrorMessage, Loading, PageHeader, Panel } from '@/components/ui';
import { CampanhaGrid } from '@/features/campanhas/CampanhasPage';
import { useCampanhas } from '@/features/campanhas/queries';
import { PersonagemGrid } from '@/features/personagens/PersonagensPage';
import { usePersonagens } from '@/features/personagens/queries';

const link = 'text-destaque underline';

export function PainelPage() {
  const personagens = usePersonagens();
  const campanhas = useCampanhas();
  const failed = [personagens, campanhas].find((query) => query.error);
  return (
    <>
      <PageHeader title="Painel inicial" />
      {(personagens.isPending || campanhas.isPending) && <Loading />}
      {failed?.error && <ErrorMessage error={failed.error} onRetry={failed.refetch} />}
      <div className="space-y-8">
        {personagens.data?.length === 0 && (
          <Panel title="Crie um personagem">
            <p>
              A ficha é montada em etapas, com as regras do Livro do Jogador.{' '}
              <Link to="/personagens" className={link}>
                Ir para Personagens
              </Link>
            </p>
          </Panel>
        )}
        {personagens.data && personagens.data.length > 0 && (
          <section className="space-y-3">
            <h2 className="text-lg">Personagens recentes</h2>
            <PersonagemGrid personagens={personagens.data.slice(0, 4)} />
          </section>
        )}
        {campanhas.data?.length === 0 && (
          <Panel title="Comece por uma campanha">
            <p>
              Ela vai reunir personagens, sessões e anotações.{' '}
              <Link to="/campanhas" className={link}>
                Ir para Campanhas
              </Link>
            </p>
          </Panel>
        )}
        {campanhas.data && campanhas.data.length > 0 && (
          <section className="space-y-3">
            <h2 className="text-lg">Campanhas recentes</h2>
            <CampanhaGrid campanhas={campanhas.data.slice(0, 4)} />
          </section>
        )}
      </div>
    </>
  );
}
