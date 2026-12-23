import { Eye, Plus, Trash2 } from 'lucide-react';
import { useEffect, useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { Button, Dialog, ErrorMessage, Field, Loading, PageHeader, Panel, Select } from '@/components/ui';
import { useCampanhas } from '@/features/campanhas/queries';
import { normalize } from '@/services/formato';
import type { EntidadeResumo, TipoEntidade } from '@/types';
import { useCriarEntidade, useEntidades, useRestaurarEntidade } from './queries';
import { ORDEM, TIPOS } from './rotulos';

/** Todas as campanhas juntas, um tipo por página. */
export const EntidadesPage = ({ tipo }: { tipo: TipoEntidade }) => (
  <>
    <PageHeader title={TIPOS[tipo].varios} />
    <ListaEntidades tipo={tipo} />
  </>
);

export function ListaEntidades({ campanhaId, tipo: fixo }: { campanhaId?: string; tipo?: TipoEntidade }) {
  const [lixeira, setLixeira] = useState(false);
  const [filtro, setFiltro] = useState<TipoEntidade | ''>('');
  const [busca, setBusca] = useState('');
  const [criando, setCriando] = useState(false);
  const { data, error, isPending, refetch } = useEntidades({ campanha_id: campanhaId, tipo: fixo, excluidas: lixeira });
  const restaurar = useRestaurarEntidade();
  const termo = normalize(busca.trim());
  const visiveis = data?.filter(
    (item) => (!filtro || item.tipo === filtro) && normalize(`${item.nome} ${item.resumo}`).includes(termo),
  );
  const grupos = ORDEM.map((tipo) => ({ tipo, itens: visiveis?.filter((item) => item.tipo === tipo) ?? [] })).filter(
    ({ itens }) => itens.length,
  );
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end gap-3">
        <div className="min-w-40 flex-1">
          <Field label="Procurar" type="search" value={busca} onChange={(event) => setBusca(event.target.value)} />
        </div>
        {!fixo && (
          <Select label="Tipo" value={filtro} onChange={(event) => setFiltro(event.target.value as TipoEntidade | '')}>
            <option value="">Todos</option>
            {ORDEM.map((tipo) => (
              <option key={tipo} value={tipo}>
                {TIPOS[tipo].varios}
              </option>
            ))}
          </Select>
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
        {!lixeira && (
          <Button variant="principal" onClick={() => setCriando(true)}>
            <Plus aria-hidden className="size-4" /> {fixo ? TIPOS[fixo].novo : 'Adicionar'}
          </Button>
        )}
      </div>
      {isPending && <Loading />}
      {(error ?? restaurar.error) && <ErrorMessage error={(error ?? restaurar.error)!} onRetry={error ? refetch : undefined} />}
      {visiveis?.length === 0 && (
        <Panel>
          <p className="text-suave">
            {lixeira
              ? 'A lixeira está vazia.'
              : data?.length
                ? 'Nada encontrado com esse filtro.'
                : fixo
                  ? `Nada aqui ainda. Tudo fica dentro de uma campanha, escondido dos jogadores até você liberar.`
                  : 'Adicione PNJs, facções, lugares, missões, eventos e aventuras, e ligue uns aos outros.'}
          </p>
        </Panel>
      )}
      {grupos.map(({ tipo, itens }) => (
        <section key={tipo} className="space-y-3">
          {!fixo && <h2 className="text-lg">{TIPOS[tipo].varios}</h2>}
          <ul className="grid gap-3 sm:grid-cols-2">
            {itens.map((item) =>
              lixeira ? (
                <li key={item.id} className="flex items-center justify-between gap-3 rounded-lg border border-borda bg-painel p-4">
                  <span className="min-w-0 break-words">{item.nome}</span>
                  <Button disabled={restaurar.isPending} onClick={() => restaurar.mutate(item.id)}>
                    Restaurar
                  </Button>
                </li>
              ) : (
                <Cartao key={item.id} item={item} comCampanha={!campanhaId} titulo={fixo ? 'h2' : 'h3'} />
              ),
            )}
          </ul>
        </section>
      ))}
      <Dialog title={fixo ? TIPOS[fixo].novo : 'Adicionar à campanha'} open={criando} onClose={() => setCriando(false)}>
        <Nova campanhaId={campanhaId} tipo={fixo} inicial={filtro || 'pnj'} onClose={() => setCriando(false)} />
      </Dialog>
    </div>
  );
}

function Cartao({ item, comCampanha, titulo: Titulo }: { item: EntidadeResumo; comCampanha: boolean; titulo: 'h2' | 'h3' }) {
  const detalhe = item.dados.situacao || item.dados.ocupacao || item.dados.tipo_lugar || item.dados.data;
  return (
    <li className="min-w-0">
      <Link
        to={`/mundo/${item.id}`}
        className="block h-full rounded-lg border border-borda bg-painel p-4 transition hover:border-destaque"
      >
        <Titulo className="flex items-center gap-2 break-words">
          <span className="min-w-0">{item.nome}</span>
          {item.visibilidade === 'grupo' && (
            <Eye role="img" aria-label="Visível para os jogadores" className="size-4 shrink-0 text-suave" />
          )}
        </Titulo>
        {detalhe && <p className="text-sm text-destaque">{detalhe}</p>}
        {item.resumo && <p className="mt-1 line-clamp-2 text-sm break-words">{item.resumo}</p>}
        {comCampanha && <p className="mt-2 text-sm text-suave">{item.campanha}</p>}
      </Link>
    </li>
  );
}

function Nova({
  campanhaId,
  tipo: fixo,
  inicial,
  onClose,
}: {
  campanhaId?: string;
  tipo?: TipoEntidade;
  inicial: TipoEntidade;
  onClose: () => void;
}) {
  const [tipo, setTipo] = useState(fixo ?? inicial);
  const [nome, setNome] = useState('');
  const [campanha, setCampanha] = useState(campanhaId ?? '');
  const criar = useCriarEntidade();
  const navigate = useNavigate();
  const submit = (event: FormEvent) => {
    event.preventDefault();
    criar.mutate({ campanha_id: campanha, tipo, nome }, { onSuccess: ({ id }) => navigate(`/mundo/${id}`) });
  };
  return (
    <form onSubmit={submit} className="space-y-4">
      {!fixo && (
        <Select label="Tipo" value={tipo} onChange={(event) => setTipo(event.target.value as TipoEntidade)}>
          {ORDEM.map((item) => (
            <option key={item} value={item}>
              {TIPOS[item].um}
            </option>
          ))}
        </Select>
      )}
      <Field label="Nome" autoFocus required maxLength={120} value={nome} onChange={(event) => setNome(event.target.value)} />
      {!campanhaId && <EscolherCampanha value={campanha} onChange={setCampanha} />}
      {criar.error && <ErrorMessage error={criar.error} />}
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancelar</Button>
        <Button type="submit" variant="principal" disabled={criar.isPending || !nome.trim() || !campanha}>
          Criar
        </Button>
      </div>
    </form>
  );
}

/** Com uma campanha só, já vem escolhida. */
export function EscolherCampanha({ value, onChange }: { value: string; onChange: (id: string) => void }) {
  const { data } = useCampanhas();
  const unica = data?.length === 1 ? data[0]!.id : '';
  useEffect(() => {
    if (!value && unica) onChange(unica);
  }, [value, unica, onChange]);
  if (data?.length === 0) {
    return (
      <p className="text-sm">
        Crie antes uma{' '}
        <Link to="/campanhas" className="text-destaque underline">
          campanha
        </Link>
        .
      </p>
    );
  }
  return (
    <Select label="Campanha" required value={value} onChange={(event) => onChange(event.target.value)}>
      <option value="">Escolha…</option>
      {data?.map((item) => (
        <option key={item.id} value={item.id}>
          {item.nome}
        </option>
      ))}
    </Select>
  );
}
