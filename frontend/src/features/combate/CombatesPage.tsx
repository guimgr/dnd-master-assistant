import { Plus, Trash2 } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { Button, Dialog, ErrorMessage, Field, Loading, PageHeader, Panel, Select } from '@/components/ui';
import { useCampanhas } from '@/features/campanhas/queries';
import { formatDate } from '@/services/formato';
import type { CombateResumo } from '@/types';
import { useCombates, useCriarCombate, useRestaurarCombate } from './queries';

export const descreverSituacao = ({ situacao, rodada }: { situacao: string; rodada?: number }) =>
  situacao === 'preparacao'
    ? 'Em preparação'
    : situacao === 'andamento'
      ? `Em andamento, rodada ${rodada}`
      : `Encerrado na rodada ${rodada}`;

export function CombatesPage() {
  const [trash, setTrash] = useState(false);
  const [creating, setCreating] = useState(false);
  const { data, error, isPending, refetch } = useCombates(trash);
  return (
    <>
      <PageHeader title={trash ? 'Lixeira de combates' : 'Combate'}>
        <Button onClick={() => setTrash(!trash)}>
          {trash ? (
            'Voltar aos combates'
          ) : (
            <>
              <Trash2 aria-hidden className="size-4" /> Lixeira
            </>
          )}
        </Button>
        {!trash && (
          <Button variant="principal" onClick={() => setCreating(true)}>
            <Plus aria-hidden className="size-4" /> Novo combate
          </Button>
        )}
      </PageHeader>
      {isPending && <Loading />}
      {error && <ErrorMessage error={error} onRetry={refetch} />}
      {data?.length === 0 && (
        <Panel>
          <p className="text-suave">
            {trash
              ? 'A lixeira está vazia.'
              : 'Nenhum combate ainda. Crie um, escolha os personagens e as criaturas, e jogue a Iniciativa.'}
          </p>
        </Panel>
      )}
      {trash ? <TrashList combates={data ?? []} /> : <CombatesLista combates={data ?? []} />}
      <Dialog title="Novo combate" open={creating} onClose={() => setCreating(false)}>
        <NovoCombate onClose={() => setCreating(false)} />
      </Dialog>
    </>
  );
}

export const CombatesLista = ({ combates }: { combates: CombateResumo[] }) => (
  <ul className="grid gap-4 sm:grid-cols-2">
    {combates.map((combate) => (
      <li key={combate.id} className="min-w-0">
        <Link
          to={`/combate/${combate.id}`}
          className="block h-full rounded-lg border border-borda bg-painel p-5 transition hover:border-destaque"
        >
          <h2 className="text-lg break-words">{combate.nome}</h2>
          <p className="text-sm text-destaque">{descreverSituacao(combate)}</p>
          <p className="mt-2 text-sm text-suave">
            {[combate.campanha, `Alterado em ${formatDate(combate.atualizado_em)}`].filter(Boolean).join(' · ')}
          </p>
        </Link>
      </li>
    ))}
  </ul>
);

function TrashList({ combates }: { combates: CombateResumo[] }) {
  const restaurar = useRestaurarCombate();
  return (
    <div className="space-y-3">
      {restaurar.error && <ErrorMessage error={restaurar.error} />}
      <ul className="space-y-2">
        {combates.map(({ id, nome }) => (
          <li
            key={id}
            className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-borda bg-painel p-4"
          >
            <p className="min-w-0 font-medium break-words">{nome}</p>
            <Button disabled={restaurar.isPending} onClick={() => restaurar.mutate(id)}>
              Restaurar
            </Button>
          </li>
        ))}
      </ul>
    </div>
  );
}

function NovoCombate({ onClose }: { onClose: () => void }) {
  const { data: campanhas } = useCampanhas();
  const [nome, setNome] = useState('');
  const [campanha, setCampanha] = useState('');
  const criar = useCriarCombate();
  const navigate = useNavigate();
  const submit = (event: FormEvent) => {
    event.preventDefault();
    criar.mutate(
      { nome, campanha_id: campanha || null },
      { onSuccess: ({ id }) => navigate(`/combate/${id}`) },
    );
  };
  return (
    <form onSubmit={submit} className="space-y-4">
      <Field
        label="Nome"
        autoFocus
        required
        maxLength={120}
        placeholder="Emboscada na ponte"
        value={nome}
        onChange={(event) => setNome(event.target.value)}
      />
      {campanhas && campanhas.length > 0 && (
        <Select label="Campanha" value={campanha} onChange={(event) => setCampanha(event.target.value)}>
          <option value="">Nenhuma</option>
          {campanhas.map((item) => (
            <option key={item.id} value={item.id}>
              {item.nome}
            </option>
          ))}
        </Select>
      )}
      {criar.error && <ErrorMessage error={criar.error} />}
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancelar</Button>
        <Button type="submit" variant="principal" disabled={criar.isPending || !nome.trim()}>
          Criar
        </Button>
      </div>
    </form>
  );
}
