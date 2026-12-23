import { Plus, Trash2 } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { Button, Dialog, ErrorMessage, Field, Loading, PageHeader, Panel } from '@/components/ui';
import { EscolherCampanha } from '@/features/mundo/ListaEntidades';
import { formatDay } from '@/services/formato';
import type { SessaoResumo } from '@/types';
import { useCriarSessao, useRestaurarSessao, useSessoes } from './queries';

export const SessoesPage = () => (
  <>
    <PageHeader title="Sessões" />
    <ListaSessoes />
  </>
);

export const tituloDaSessao = ({ numero, titulo }: Pick<SessaoResumo, 'numero' | 'titulo'>) =>
  titulo ? `Sessão ${numero}: ${titulo}` : `Sessão ${numero}`;

export function ListaSessoes({ campanhaId }: { campanhaId?: string }) {
  const [lixeira, setLixeira] = useState(false);
  const [criando, setCriando] = useState(false);
  const { data, error, isPending, refetch } = useSessoes({ campanha_id: campanhaId, excluidas: lixeira });
  const restaurar = useRestaurarSessao();
  const problema = error ?? restaurar.error;
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap justify-end gap-2">
        <Button onClick={() => setLixeira(!lixeira)}>
          {lixeira ? (
            'Voltar às sessões'
          ) : (
            <>
              <Trash2 aria-hidden className="size-4" /> Lixeira
            </>
          )}
        </Button>
        {!lixeira && (
          <Button variant="principal" onClick={() => setCriando(true)}>
            <Plus aria-hidden className="size-4" /> Nova sessão
          </Button>
        )}
      </div>
      {isPending && <Loading />}
      {problema && <ErrorMessage error={problema} onRetry={error ? refetch : undefined} />}
      {data?.length === 0 && (
        <Panel>
          <p className="text-suave">
            {lixeira ? 'A lixeira está vazia.' : 'Nenhuma sessão ainda. Crie uma para preparar cenas, pistas e recompensas.'}
          </p>
        </Panel>
      )}
      <ul className="space-y-2">
        {data?.map((sessao) => {
          const linha = [
            !campanhaId && sessao.campanha,
            sessao.data && formatDay(sessao.data),
            sessao.situacao === 'realizada' ? 'Realizada' : 'Planejada',
          ];
          return lixeira ? (
            <li key={sessao.id} className="flex items-center justify-between gap-3 rounded-lg border border-borda bg-painel p-4">
              <span className="min-w-0 break-words">{tituloDaSessao(sessao)}</span>
              <Button disabled={restaurar.isPending} onClick={() => restaurar.mutate(sessao.id)}>
                Restaurar
              </Button>
            </li>
          ) : (
            <li key={sessao.id}>
              <Link
                to={`/sessoes/${sessao.id}`}
                className="block rounded-lg border border-borda bg-painel p-4 break-words transition hover:border-destaque"
              >
                <span className="font-medium">{tituloDaSessao(sessao)}</span>
                <span className="block text-sm text-suave">{linha.filter(Boolean).join(' · ')}</span>
              </Link>
            </li>
          );
        })}
      </ul>
      <Dialog title="Nova sessão" open={criando} onClose={() => setCriando(false)}>
        <Nova campanhaId={campanhaId} onClose={() => setCriando(false)} />
      </Dialog>
    </div>
  );
}

function Nova({ campanhaId, onClose }: { campanhaId?: string; onClose: () => void }) {
  const [titulo, setTitulo] = useState('');
  const [data, setData] = useState('');
  const [campanha, setCampanha] = useState(campanhaId ?? '');
  const criar = useCriarSessao();
  const navigate = useNavigate();
  const submit = (event: FormEvent) => {
    event.preventDefault();
    criar.mutate({ campanha_id: campanha, titulo, data }, { onSuccess: ({ id }) => navigate(`/sessoes/${id}`) });
  };
  return (
    <form onSubmit={submit} className="space-y-4">
      {!campanhaId && <EscolherCampanha value={campanha} onChange={setCampanha} />}
      <Field label="Título" hint="Opcional. O número é dado sozinho." autoFocus maxLength={120} value={titulo} onChange={(event) => setTitulo(event.target.value)} />
      <Field label="Data do jogo" type="date" value={data} onChange={(event) => setData(event.target.value)} />
      {criar.error && <ErrorMessage error={criar.error} />}
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancelar</Button>
        <Button type="submit" variant="principal" disabled={criar.isPending || !campanha}>
          Criar
        </Button>
      </div>
    </form>
  );
}
