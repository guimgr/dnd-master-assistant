import { useMutation, useQuery } from '@tanstack/react-query';
import { useState } from 'react';

import { Button, ErrorMessage, Field, Loading, NumberInput, Panel } from '@/components/ui';
import { api } from '@/services/api';
import { normalize } from '@/services/formato';
import type { Sorteio, TabelaResumo } from '@/types';
import { Oficial } from './Oficial';

export function Tabelas() {
  const { data, error, isPending, refetch } = useQuery({ queryKey: ['tabelas-sorteio'], queryFn: api.sorteios.tabelas });
  const [busca, setBusca] = useState('');
  const [aberta, setAberta] = useState<TabelaResumo | null>(null);
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  if (!data.length) {
    return (
      <Panel>
        <p className="text-suave">Importe o Livro do Mestre para sortear nas tabelas dele.</p>
      </Panel>
    );
  }
  const termo = normalize(busca.trim());
  const visiveis = data.filter(({ titulo, secao }) => normalize(`${titulo} ${secao}`).includes(termo));
  return (
    <div className="grid gap-6 lg:grid-cols-[20rem_minmax(0,1fr)]">
      <section className={`space-y-3 ${aberta ? 'order-last lg:order-none' : ''}`}>
        <Field
          label={`Procurar em ${data.length} tabelas`}
          type="search"
          placeholder="taverna, clima, gancho…"
          value={busca}
          onChange={(event) => setBusca(event.target.value)}
        />
        <ul className="max-h-[32rem] overflow-y-auto rounded-lg border border-borda bg-painel">
          {visiveis.map((tabela) => (
            <li key={tabela.id} className="border-b border-borda last:border-0">
              <button
                type="button"
                aria-current={aberta?.id === tabela.id ? 'true' : undefined}
                onClick={() => setAberta(tabela)}
                className={`flex w-full items-baseline justify-between gap-2 px-3 py-2 text-left text-sm hover:bg-borda/40 ${aberta?.id === tabela.id ? 'font-semibold text-destaque' : ''}`}
              >
                <span className="min-w-0 break-words">{tabela.titulo}</span>
                <span className="shrink-0 text-suave">{tabela.dado}</span>
              </button>
            </li>
          ))}
          {!visiveis.length && <li className="p-3 text-sm text-suave">Nenhuma tabela com esse nome.</li>}
        </ul>
      </section>
      {aberta ? (
        <Aberta key={aberta.id} tabela={aberta} />
      ) : (
        <Panel>
          <p className="text-suave">Escolha uma tabela para sortear. O resultado traz o dado jogado e a página.</p>
        </Panel>
      )}
    </div>
  );
}

function Aberta({ tabela }: { tabela: TabelaResumo }) {
  const { data, error, refetch } = useQuery({
    queryKey: ['tabelas-sorteio', tabela.id],
    queryFn: () => api.sorteios.tabela(tabela.id),
  });
  const [modificador, setModificador] = useState(0);
  const [porColuna, setPorColuna] = useState(false);
  const [sorteios, setSorteios] = useState<Sorteio[]>([]);
  const sortear = useMutation({
    mutationFn: () => api.sorteios.sortear({ tabela: tabela.id, modificador, por_coluna: porColuna }),
    onSuccess: (sorteio) => setSorteios((antes) => [sorteio, ...antes].slice(0, 10)),
  });
  return (
    <Panel title={tabela.titulo}>
      <div className="space-y-4">
        <Oficial referencia={tabela.ref} />
        <div className="flex flex-wrap items-center gap-4">
          <Button variant="principal" disabled={sortear.isPending} onClick={() => sortear.mutate()}>
            Sortear {tabela.dado}
          </Button>
          <label className="flex items-center gap-2 text-sm">
            Modificador
            <NumberInput className="w-16" min={-50} max={50} value={modificador} onCommit={setModificador} />
          </label>
          {tabela.colunas.length > 1 && (
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                className="size-4 accent-destaque"
                checked={porColuna}
                onChange={(event) => setPorColuna(event.target.checked)}
              />
              Um dado para cada coluna
            </label>
          )}
        </div>
        {(sortear.error ?? error) && <ErrorMessage error={(sortear.error ?? error)!} onRetry={error ? refetch : undefined} />}
        <ul aria-live="polite" aria-label="Resultados" className="space-y-2 empty:hidden">
          {sorteios.map(({ resultados }, index) => (
            <li key={sorteios.length - index} className={index ? 'text-suave' : 'rounded-md border border-destaque p-3 text-lg'}>
              {resultados.map(({ coluna, texto, valor, modificador: soma }) => (
                <p key={coluna} className="break-words">
                  <span className="text-sm text-suave">
                    {valor}
                    {soma ? ` ${soma > 0 ? '+' : '−'} ${Math.abs(soma)}` : ''}
                    {resultados.length > 1 && ` · ${coluna}`}:
                  </span>{' '}
                  {texto}
                </p>
              ))}
            </li>
          ))}
        </ul>
        {data && (
          <details>
            <summary className="cursor-pointer text-sm">Ver a tabela inteira</summary>
            <div className="mt-2 overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr>
                    <th className="p-1.5">{data.dado}</th>
                    {data.colunas.map((coluna) => (
                      <th key={coluna} className="p-1.5">
                        {coluna}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.linhas.map(({ faixa, celulas }) => (
                    <tr key={faixa} className="border-t border-borda align-top">
                      <td className="p-1.5 whitespace-nowrap">{faixa}</td>
                      {celulas.map((texto, index) => (
                        <td key={index} className="p-1.5">
                          {texto}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        )}
      </div>
    </Panel>
  );
}
