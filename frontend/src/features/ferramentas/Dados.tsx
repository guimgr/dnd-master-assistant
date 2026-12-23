import { useQuery } from '@tanstack/react-query';
import { useRef, useState, type FormEvent } from 'react';

import { Button, ErrorMessage, Field, Panel } from '@/components/ui';
import { jogar, type Jogada } from '@/features/combate/dados-jogadas';
import { api } from '@/services/api';
import { Oficial } from './Oficial';

const ATALHOS = ['d4', 'd6', 'd8', 'd10', 'd12', 'd20', 'd100'];

export function Dados() {
  const [texto, setTexto] = useState('');
  const [erro, setErro] = useState(false);
  const [jogadas, setJogadas] = useState<(Jogada & { id: number; motivo?: string })[]>([]);
  const proximo = useRef(0);
  const { data, error, refetch } = useQuery({ queryKey: ['improviso'], queryFn: api.sorteios.improviso, staleTime: Infinity });

  const lancar = (expressao: string, motivo?: string) => {
    const jogada = jogar(expressao);
    setErro(!jogada);
    if (jogada) setJogadas((antes) => [{ ...jogada, motivo, id: proximo.current++ }, ...antes].slice(0, 20));
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    lancar(texto);
  };
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Panel title="Jogar dados">
        <div className="mb-3 flex flex-wrap gap-2">
          {ATALHOS.map((dado) => (
            <Button key={dado} className="px-3" onClick={() => lancar(dado)}>
              {dado}
            </Button>
          ))}
        </div>
        <form onSubmit={submit} className="flex items-start gap-2">
          <div className="min-w-0 flex-1">
            <Field
              label="Outra jogada"
              placeholder="2d6 + 3"
              value={texto}
              error={erro ? 'Escreva como 2d6 + 3.' : undefined}
              onChange={(event) => setTexto(event.target.value)}
            />
          </div>
          <Button type="submit" variant="principal" className="mt-6.5" disabled={!texto.trim()}>
            Jogar
          </Button>
        </form>
        <ul aria-live="polite" aria-label="Últimas jogadas" className="mt-4 divide-y divide-borda">
          {jogadas.map(({ id, expressao, total, dados, motivo }, index) => (
            <li key={id} className={`flex items-baseline justify-between gap-3 py-2 ${index ? 'text-suave' : ''}`}>
              <span className="min-w-0 text-sm break-words">
                {motivo && `${motivo}: `}
                {expressao} ({dados.join(', ')})
              </span>
              <span className={index ? '' : 'text-2xl font-semibold'}>{total}</span>
            </li>
          ))}
        </ul>
      </Panel>
      <div className="space-y-6">
        {error && <ErrorMessage error={error} onRetry={refetch} />}
        {data && (
          <>
            <Panel title="Classe de Dificuldade">
              <ul className="mb-3 grid grid-cols-2 gap-x-6">
                {data.cds.map(({ tarefa, cd }) => (
                  <li key={cd} className="flex justify-between border-b border-borda py-1.5">
                    {tarefa} <span className="font-semibold">{cd}</span>
                  </li>
                ))}
              </ul>
              <Oficial referencia={data.ref_cd} />
            </Panel>
            <Panel title="Dano improvisado">
              <table className="mb-3 w-full text-left">
                <thead className="text-sm text-suave">
                  <tr>
                    <th className="py-1 font-normal">Nível</th>
                    <th className="font-normal">Superficial</th>
                    <th className="font-normal">Mortal</th>
                  </tr>
                </thead>
                <tbody>
                  {data.dano.map(({ minimo, maximo, superficial, mortal }) => (
                    <tr key={minimo} className="border-t border-borda">
                      <td className="py-1.5">
                        {minimo} a {maximo}
                      </td>
                      {[superficial, mortal].map((dado, index) => (
                        <td key={dado} className="py-1">
                          <Button className="px-3" onClick={() => lancar(dado, index ? 'Dano mortal' : 'Dano superficial')}>
                            {dado}
                          </Button>
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
              <Oficial referencia={data.ref_dano} />
            </Panel>
          </>
        )}
      </div>
    </div>
  );
}
