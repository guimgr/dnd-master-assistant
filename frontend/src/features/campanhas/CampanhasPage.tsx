import { Plus, Trash2 } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';

import { Button, ErrorMessage, Loading, PageHeader, Panel } from '@/components/ui';
import { formatDate } from '@/services/formato';
import type { CampanhaResumo } from '@/types';
import { NovaCampanha } from './NovaCampanha';
import { useCampanhas, useRestaurarCampanha } from './queries';

export function CampanhasPage() {
  const [trash, setTrash] = useState(false);
  const [creating, setCreating] = useState(false);
  const { data, error, isPending, refetch } = useCampanhas(trash);

  return (
    <>
      <PageHeader title={trash ? 'Lixeira de campanhas' : 'Campanhas'}>
        <Button onClick={() => setTrash(!trash)}>
          {trash ? (
            'Voltar às campanhas'
          ) : (
            <>
              <Trash2 aria-hidden className="size-4" /> Lixeira
            </>
          )}
        </Button>
        {!trash && (
          <Button variant="principal" onClick={() => setCreating(true)}>
            <Plus aria-hidden className="size-4" /> Nova campanha
          </Button>
        )}
      </PageHeader>
      {isPending && <Loading />}
      {error && <ErrorMessage error={error} onRetry={refetch} />}
      {data?.length === 0 && (
        <Panel>
          <p className="text-suave">
            {trash ? 'A lixeira está vazia.' : 'Nenhuma campanha ainda. Crie a primeira para começar.'}
          </p>
        </Panel>
      )}
      {trash ? <TrashList campanhas={data ?? []} /> : <CampanhaGrid campanhas={data ?? []} />}
      <NovaCampanha open={creating} onClose={() => setCreating(false)} />
    </>
  );
}

export function CampanhaGrid({ campanhas }: { campanhas: CampanhaResumo[] }) {
  return (
    <ul className="grid gap-4 sm:grid-cols-2">
      {campanhas.map((campanha) => (
        <li key={campanha.id} className="min-w-0">
          <Link
            to={`/campanhas/${campanha.id}`}
            className="block h-full rounded-lg border border-borda bg-painel p-5 transition hover:border-destaque"
          >
            <h2 className="text-lg break-words">{campanha.nome}</h2>
            {campanha.cenario && <p className="text-sm break-words text-destaque">{campanha.cenario}</p>}
            {campanha.descricao && <p className="mt-2 line-clamp-3 break-words">{campanha.descricao}</p>}
            <p className="mt-3 text-sm text-suave">Alterada em {formatDate(campanha.atualizado_em)}</p>
          </Link>
        </li>
      ))}
    </ul>
  );
}

function TrashList({ campanhas }: { campanhas: CampanhaResumo[] }) {
  const restaurar = useRestaurarCampanha();
  return (
    <div className="space-y-3">
      {restaurar.error && <ErrorMessage error={restaurar.error} />}
      <ul className="space-y-2">
        {campanhas.map((campanha) => (
          <li
            key={campanha.id}
            className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-borda bg-painel p-4"
          >
            <div className="min-w-0">
              <p className="font-medium break-words">{campanha.nome}</p>
              {campanha.excluido_em && (
                <p className="text-sm text-suave">Excluída em {formatDate(campanha.excluido_em)}</p>
              )}
            </div>
            <Button disabled={restaurar.isPending} onClick={() => restaurar.mutate(campanha.id)}>
              Restaurar
            </Button>
          </li>
        ))}
      </ul>
    </div>
  );
}
