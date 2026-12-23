import { ErrorMessage, Loading, Panel } from '@/components/ui';
import { formatDay } from '@/services/formato';
import { useVisaoDosJogadores } from './queries';
import { ORDEM, TIPOS } from './rotulos';

/** O servidor só envia o que os jogadores podem ver. Aqui não há nada a esconder. */
export function VisaoDosJogadores({ campanhaId }: { campanhaId: string }) {
  const { data, error, isPending, refetch } = useVisaoDosJogadores(campanhaId);
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  const vazia = !data.entidades.length && !data.sessoes.length && !data.calendario;
  return (
    <div className="space-y-8">
      {(data.cenario || data.descricao) && (
        <Panel title={data.cenario || undefined}>
          <p className="break-words whitespace-pre-line">{data.descricao}</p>
        </Panel>
      )}
      {vazia && (
        <Panel>
          <p className="text-suave">
            Nada liberado ainda. Marque “Mostrar aos jogadores” em um PNJ, lugar, missão ou no resumo de uma sessão.
          </p>
        </Panel>
      )}
      {data.calendario && (
        <Panel title="Calendário">
          {data.calendario.hoje && <p>Hoje: {[data.calendario.hoje, data.calendario.estacao].filter(Boolean).join(' · ')}</p>}
          <ul className="mt-1 list-disc pl-5">
            {data.calendario.marcos.map((marco) => (
              <li key={marco}>{marco}</li>
            ))}
          </ul>
        </Panel>
      )}
      {data.sessoes.length > 0 && (
        <section className="space-y-3">
          <h2 className="text-lg">O que já aconteceu</h2>
          {data.sessoes.map(({ numero, titulo, data: dia, resumo }) => (
            <Panel key={numero} title={[`Sessão ${numero}`, titulo].filter(Boolean).join(': ')}>
              {dia && <p className="text-sm text-suave">{formatDay(dia)}</p>}
              <p className="break-words whitespace-pre-line">{resumo}</p>
            </Panel>
          ))}
        </section>
      )}
      {ORDEM.map((tipo) => {
        const itens = data.entidades.filter((item) => item.tipo === tipo);
        return itens.length ? (
          <section key={tipo} className="space-y-3">
            <h2 className="text-lg">{TIPOS[tipo].varios}</h2>
            <ul className="grid gap-3 sm:grid-cols-2">
              {itens.map((item) => (
                <li key={item.id} className="min-w-0 rounded-lg border border-borda bg-painel p-4 break-words">
                  <h3 className="font-medium">{item.nome}</h3>
                  {item.resumo && <p className="whitespace-pre-line">{item.resumo}</p>}
                  <dl className="mt-1 text-sm">
                    {item.campos.map(({ rotulo, texto }) => (
                      <div key={rotulo}>
                        <dt className="inline font-medium">{rotulo}: </dt>
                        <dd className="inline whitespace-pre-line">{texto}</dd>
                      </div>
                    ))}
                    {item.renome.map(({ nome, valor }) => (
                      <div key={nome}>
                        <dt className="inline font-medium">Renome ({nome}): </dt>
                        <dd className="inline">{valor}</dd>
                      </div>
                    ))}
                  </dl>
                  <ul className="mt-1 text-sm text-suave">
                    {data.relacoes
                      .filter(({ origem, destino }) => origem.id === item.id || destino.id === item.id)
                      .map(({ origem, tipo: liga, destino }) => (
                        <li key={`${origem.id}${liga}${destino.id}`}>
                          {origem.nome} {liga} {destino.nome}
                        </li>
                      ))}
                  </ul>
                </li>
              ))}
            </ul>
          </section>
        ) : null;
      })}
    </div>
  );
}
