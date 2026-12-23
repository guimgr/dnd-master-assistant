import { Plus, Trash2 } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';

import { Abas } from '@/components/Abas';
import { Button, Dialog, ErrorMessage, Field, Loading, PageHeader, Panel, Select } from '@/components/ui';
import { useCampanhas } from '@/features/campanhas/queries';
import { api } from '@/services/api';
import { formatDate } from '@/services/formato';
import type { CriarNaCampanha } from '@/types';
import { useLista, useMudar, type TipoDeEstrada } from './queries';

const TIPOS = {
  viagens: {
    nova: 'Nova viagem',
    exemplo: 'Até a torre do norte',
    vazio: 'Nenhuma viagem ainda. Divida o caminho em estágios e deixe o ritmo, o clima e a comida com o aplicativo.',
  },
  perseguicoes: {
    nova: 'Nova perseguição',
    exemplo: 'O ladrão no mercado',
    vazio: 'Nenhuma perseguição ainda. O aplicativo cuida da ordem, das distâncias, das complicações e da fuga.',
  },
};
const ABAS = [
  { id: 'viagens', label: 'Viagens' },
  { id: 'perseguicoes', label: 'Perseguições' },
];

export function EstradaPage() {
  const [params, setParams] = useSearchParams();
  const tipo: TipoDeEstrada = params.get('aba') === 'perseguicoes' ? 'perseguicoes' : 'viagens';
  return (
    <>
      <PageHeader title="Viagens e perseguições" />
      <div className="space-y-6">
        <Abas label="Tipo" abas={ABAS} atual={tipo} onChange={(aba) => setParams({ aba }, { replace: true })} />
        <Lista key={tipo} tipo={tipo} />
      </div>
    </>
  );
}

function Lista({ tipo }: { tipo: TipoDeEstrada }) {
  const [lixeira, setLixeira] = useState(false);
  const [criando, setCriando] = useState(false);
  const { data, error, isPending, refetch } = useLista(tipo, lixeira);
  const restaurar = useMudar(tipo, (id: string) => api[tipo].restaurar(id) as never);
  const { nova, vazio } = TIPOS[tipo];
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        {!lixeira && (
          <Button variant="principal" onClick={() => setCriando(true)}>
            <Plus aria-hidden className="size-4" /> {nova}
          </Button>
        )}
        <Button onClick={() => setLixeira(!lixeira)}>
          {lixeira ? (
            'Voltar à lista'
          ) : (
            <>
              <Trash2 aria-hidden className="size-4" /> Lixeira
            </>
          )}
        </Button>
      </div>
      {isPending && <Loading />}
      {error && <ErrorMessage error={error} onRetry={refetch} />}
      {restaurar.error && <ErrorMessage error={restaurar.error} />}
      {data?.length === 0 && (
        <Panel>
          <p className="text-suave">{lixeira ? 'A lixeira está vazia.' : vazio}</p>
        </Panel>
      )}
      <ul className="grid gap-4 sm:grid-cols-2">
        {data?.map((item) => (
          <li key={item.id} className="min-w-0">
            {lixeira ? (
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-borda bg-painel p-4">
                <p className="min-w-0 font-medium break-words">{item.nome}</p>
                <Button disabled={restaurar.isPending} onClick={() => restaurar.mutate(item.id)}>
                  Restaurar
                </Button>
              </div>
            ) : (
              <Link
                to={`/${tipo}/${item.id}`}
                className="block h-full rounded-lg border border-borda bg-painel p-5 transition hover:border-destaque"
              >
                <h2 className="text-lg break-words">{item.nome}</h2>
                <p className="text-sm text-destaque">{item.situacao}</p>
                <p className="mt-2 text-sm text-suave">
                  {[item.campanha, `Alterada em ${formatDate(item.atualizado_em)}`].filter(Boolean).join(' · ')}
                </p>
              </Link>
            )}
          </li>
        ))}
      </ul>
      <Dialog title={nova} open={criando} onClose={() => setCriando(false)}>
        <Nova tipo={tipo} onClose={() => setCriando(false)} />
      </Dialog>
    </div>
  );
}

function Nova({ tipo, onClose }: { tipo: TipoDeEstrada; onClose: () => void }) {
  const navigate = useNavigate();
  const { data: campanhas } = useCampanhas();
  const [nome, setNome] = useState('');
  const [campanha, setCampanha] = useState('');
  const criar = useMudar(tipo, (data: CriarNaCampanha) => api[tipo].criar(data) as never);
  const enviar = (event: FormEvent) => {
    event.preventDefault();
    criar.mutate(
      { nome, campanha_id: campanha || null },
      { onSuccess: (item: { id: string }) => navigate(`/${tipo}/${item.id}`) },
    );
  };
  return (
    <form onSubmit={enviar} className="space-y-4">
      <Field
        label="Nome"
        autoFocus
        required
        maxLength={120}
        placeholder={TIPOS[tipo].exemplo}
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
