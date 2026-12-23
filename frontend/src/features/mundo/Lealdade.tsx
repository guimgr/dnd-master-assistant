import { useMutation, useQueryClient } from '@tanstack/react-query';

import { Button, ErrorMessage, Panel } from '@/components/ui';
import { jogar } from '@/features/combate/dados-jogadas';
import { Pagina } from '@/features/personagens/partes';
import { api } from '@/services/api';
import type { EntidadeDetalhe, MudarLealdade } from '@/types';

const LIVRO = { livro: 'dmg', pagina: 97 } as const;
const MUDANCAS = [
  { rotulo: 'Ajudaram ou trataram muito bem', dado: '1d4', sinal: 1 },
  { rotulo: 'Agiram contra o jeito de ser dele', dado: '1d4', sinal: -1 },
  { rotulo: 'Maltrataram ou puseram em perigo por egoísmo', dado: '2d4', sinal: -1 },
];

export function Lealdade({ entidade }: { entidade: EntidadeDetalhe }) {
  const client = useQueryClient();
  const mudar = useMutation({
    mutationFn: (data: MudarLealdade) => api.entidades.lealdade(entidade.id, data),
    onSuccess: ({ lealdade }) =>
      client.setQueryData<EntidadeDetalhe>(['entidades', 'detalhe', entidade.id], (old) => old && { ...old, lealdade }),
  });
  const { lealdade } = entidade;
  return (
    <Panel title="Lealdade">
      <p className="mb-3 text-sm text-suave">
        Regra opcional do Livro do Mestre, <Pagina referencia={LIVRO} />, para PNJs que andam com o grupo. Os jogadores
        nunca veem.
      </p>
      {lealdade ? (
        <div className="space-y-3">
          <p>
            <span className="text-xl font-semibold">{lealdade.valor}</span> de {lealdade.maximo}. {lealdade.significado}
          </p>
          <div className="flex flex-wrap gap-2">
            {MUDANCAS.map(({ rotulo, dado, sinal }) => (
              <Button
                key={rotulo}
                disabled={mudar.isPending}
                onClick={() => mudar.mutate({ acao: 'mudar', valor: sinal * jogar(dado)!.total })}
              >
                {rotulo} ({sinal < 0 ? '−' : '+'}
                {dado})
              </Button>
            ))}
            <Button disabled={mudar.isPending} onClick={() => mudar.mutate({ acao: 'parar' })}>
              Parar de acompanhar
            </Button>
          </div>
        </div>
      ) : (
        <Button disabled={mudar.isPending} onClick={() => mudar.mutate({ acao: 'comecar' })}>
          Acompanhar a lealdade
        </Button>
      )}
      {mudar.error && (
        <div className="mt-3">
          <ErrorMessage error={mudar.error} />
        </div>
      )}
    </Panel>
  );
}
