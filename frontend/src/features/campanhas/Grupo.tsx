import { Link } from 'react-router-dom';

import { ErrorMessage, Loading, Panel } from '@/components/ui';
import { CombatesLista } from '@/features/combate/CombatesPage';
import { useCombates } from '@/features/combate/queries';
import { PersonagemGrid } from '@/features/personagens/PersonagensPage';
import { usePersonagens } from '@/features/personagens/queries';

export function Grupo({ campanhaId }: { campanhaId: string }) {
  const personagens = usePersonagens();
  const combates = useCombates();
  const failed = [personagens, combates].find((query) => query.error);
  if (failed?.error) return <ErrorMessage error={failed.error} onRetry={failed.refetch} />;
  if (!personagens.data || !combates.data) return <Loading />;
  const grupo = personagens.data.filter((item) => item.campanha_id === campanhaId);
  const lutas = combates.data.filter((item) => item.campanha_id === campanhaId);
  return (
    <div className="space-y-8">
      <section className="space-y-3">
        <h2 className="text-lg">{grupo.length ? `Personagens, ${niveis(grupo.map(({ nivel }) => nivel))}` : 'Personagens'}</h2>
        {grupo.length ? (
          <PersonagemGrid personagens={grupo} />
        ) : (
          <Panel>
            <p className="text-suave">
              Nenhum personagem nesta campanha. Na{' '}
              <Link to="/personagens" className="text-destaque underline">
                ficha
              </Link>
              , escolha a campanha em Detalhes.
            </p>
          </Panel>
        )}
      </section>
      <section className="space-y-3">
        <h2 className="text-lg">Combates</h2>
        {lutas.length ? (
          <CombatesLista combates={lutas} />
        ) : (
          <Panel>
            <p className="text-suave">
              Nenhum combate nesta campanha. Crie um em{' '}
              <Link to="/combate" className="text-destaque underline">
                Combate
              </Link>{' '}
              e escolha a campanha.
            </p>
          </Panel>
        )}
      </section>
    </div>
  );
}

function niveis(lista: number[]) {
  const [menor, maior] = [Math.min(...lista), Math.max(...lista)];
  return menor === maior ? `nível ${menor}` : `níveis ${menor} a ${maior}`;
}
