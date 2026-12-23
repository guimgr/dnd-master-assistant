import { X } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';

import { Salvamento } from '@/components/Salvamento';
import { Button, ConfirmDialog, ErrorMessage, Field, Loading, PageHeader, Panel, Select } from '@/components/ui';
import { useAutosave } from '@/hooks/useAutosave';
import { formatDate } from '@/services/formato';
import type { SessaoDetalhe, SessaoEditar } from '@/types';
import { AMao } from './AMao';
import { Cenas, ItensMarcaveis } from './Listas';
import { tituloDaSessao } from './ListaSessoes';
import { ResumoIA } from './ResumoIA';
import { useEditarSessao, useExcluirSessao, useProximaSessao, useRestaurarSessao, useSessao } from './queries';

export function SessaoPage() {
  const { id = '' } = useParams();
  const { data, error, isPending, refetch } = useSessao(id);
  const restaurar = useRestaurarSessao();
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  if (!data.excluido_em) return <Editor key={id} sessao={data} />;
  return (
    <>
      <PageHeader title={tituloDaSessao(data)} />
      <Panel>
        <p className="mb-4">Esta sessão está na lixeira.</p>
        {restaurar.error && <ErrorMessage error={restaurar.error} />}
        <Button disabled={restaurar.isPending} onClick={() => restaurar.mutate(id)}>
          Restaurar
        </Button>
      </Panel>
    </>
  );
}

/** Junta o que foi anotado. O texto entra no fim, para a pessoa editar. */
export function rascunhoDoResumo({ cenas, pistas, recompensas, registro }: SessaoDetalhe['dados']) {
  const lista = (titulo: string, itens: string[]) => {
    const textos = itens.map((texto) => texto.trim().replace(/\.$/, '')).filter(Boolean);
    return textos.length ? `${titulo}: ${textos.join('; ')}.` : '';
  };
  return [
    ...registro.map(({ texto }) => texto.trim()),
    lista('Cenas', cenas.filter(({ feita }) => feita).map(({ titulo }) => titulo)),
    lista('Descobertas', pistas.filter(({ feito }) => feito).map(({ texto }) => texto)),
    lista('Recompensas', recompensas.filter(({ feito }) => feito).map(({ texto }) => texto)),
  ]
    .filter(Boolean)
    .join('\n');
}

function Editor({ sessao }: { sessao: SessaoDetalhe }) {
  const [form, setForm] = useState(() => ({
    titulo: sessao.titulo,
    data: sessao.data,
    situacao: sessao.situacao,
    resumo: sessao.resumo,
    notas_mestre: sessao.notas_mestre,
    visibilidade: sessao.visibilidade,
    ...sessao.dados,
  }));
  const [excluindo, setExcluindo] = useState(false);
  const { status, change, flush } = useAutosave<SessaoEditar>(useEditarSessao(sessao.id));
  const excluir = useExcluirSessao();
  const proxima = useProximaSessao();
  const navigate = useNavigate();

  const mudar = (campos: Partial<typeof form>) => {
    setForm((current) => ({ ...current, ...campos }));
    change(campos);
  };
  const bind = (field: 'titulo' | 'data' | 'resumo' | 'notas_mestre' | 'objetivos') => ({
    value: form[field],
    onChange: (event: { target: { value: string } }) => mudar({ [field]: event.target.value }),
  });
  const rascunho = rascunhoDoResumo(form);
  const juntar = (texto: string) => mudar({ resumo: [form.resumo.trim(), texto].filter(Boolean).join('\n\n') });

  const remover = async () => {
    await flush();
    excluir.mutate(sessao.id, { onSuccess: () => navigate(`/campanhas/${sessao.campanha_id}?aba=sessoes`) });
  };
  const seguir = async () => {
    await flush();
    proxima.mutate(sessao.id, { onSuccess: ({ id }) => navigate(`/sessoes/${id}`) });
  };

  return (
    <>
      <p className="mb-2 text-sm text-suave">
        <Link to={`/campanhas/${sessao.campanha_id}?aba=sessoes`} className="underline">
          {sessao.campanha}
        </Link>
      </p>
      <PageHeader title={tituloDaSessao({ numero: sessao.numero, titulo: form.titulo })}>
        <Button title="Leva cenas, pistas e recompensas que ficaram pendentes" disabled={proxima.isPending} onClick={seguir}>
          Preparar a próxima
        </Button>
        <Button variant="perigo" onClick={() => setExcluindo(true)}>
          Excluir
        </Button>
      </PageHeader>
      <Salvamento status={status} onRetry={flush} />
      {proxima.error && <ErrorMessage error={proxima.error} />}
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_17rem]">
        <div className="min-w-0 space-y-6">
          {sessao.anterior && (
            <Panel title="Na sessão anterior">
              <p className="break-words whitespace-pre-line">{sessao.anterior}</p>
            </Panel>
          )}
          <Panel title="Preparação">
            <div className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-3">
                <Field label="Título" maxLength={120} {...bind('titulo')} />
                <Field label="Data do jogo" type="date" {...bind('data')} />
                <Select
                  label="Situação"
                  value={form.situacao}
                  onChange={(event) => mudar({ situacao: event.target.value as typeof form.situacao })}
                >
                  <option value="planejada">Planejada</option>
                  <option value="realizada">Realizada</option>
                </Select>
              </div>
              <Field label="Objetivos da sessão" multiline={2} maxLength={100_000} {...bind('objetivos')} />
            </div>
          </Panel>
          <Panel title="Cenas">
            <Cenas cenas={form.cenas} campanhaId={sessao.campanha_id} onChange={(cenas) => mudar({ cenas })} />
          </Panel>
          <Panel title="Pistas">
            <ItensMarcaveis nome="Pista" marca="Revelada" placeholder="O que há para descobrir" itens={form.pistas} onChange={(pistas) => mudar({ pistas })} />
          </Panel>
          <Panel title="Recompensas">
            <ItensMarcaveis nome="Recompensa" marca="Entregue" placeholder="120 PO, um favor, um item" itens={form.recompensas} onChange={(recompensas) => mudar({ recompensas })} />
          </Panel>
          <Panel title="O que aconteceu">
            <Registro registro={form.registro} onChange={(registro) => mudar({ registro })} />
          </Panel>
          <Panel title="Resumo da sessão">
            <div className="space-y-4">
              <Field
                label="Resumo"
                hint="Abre a sessão seguinte como recapitulação."
                multiline={5}
                maxLength={100_000}
                {...bind('resumo')}
              />
              <div className="flex flex-wrap items-center gap-4">
                <Button disabled={!rascunho} onClick={() => juntar(rascunho)}>
                  Juntar o que foi anotado
                </Button>
                <label className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    className="size-4 accent-destaque"
                    checked={form.visibilidade === 'grupo'}
                    onChange={(event) => mudar({ visibilidade: event.target.checked ? 'grupo' : 'mestre' })}
                  />
                  Mostrar o resumo aos jogadores
                </label>
              </div>
              <ResumoIA anotacoes={rascunho} onUsar={juntar} />
            </div>
          </Panel>
          <Panel title="Notas do mestre">
            <Field label="Notas privadas" multiline={4} maxLength={100_000} {...bind('notas_mestre')} />
          </Panel>
        </div>
        <AMao campanhaId={sessao.campanha_id} />
      </div>
      <ConfirmDialog
        title="Mover para a lixeira?"
        confirmLabel="Mover para a lixeira"
        open={excluindo}
        pending={excluir.isPending}
        error={excluir.error}
        onConfirm={remover}
        onClose={() => setExcluindo(false)}
      >
        <p>Você poderá restaurar a sessão {sessao.numero} depois.</p>
      </ConfirmDialog>
    </>
  );
}

type Anotacoes = SessaoDetalhe['dados']['registro'];

function Registro({ registro, onChange }: { registro: Anotacoes; onChange: (registro: Anotacoes) => void }) {
  const [texto, setTexto] = useState('');
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (!texto.trim()) return;
    onChange([...registro, { id: crypto.randomUUID(), texto: texto.trim(), em: new Date().toISOString() }]);
    setTexto('');
  };
  return (
    <div className="space-y-3">
      <ul className="space-y-2">
        {registro.map((item) => (
          <li key={item.id} className="flex items-start justify-between gap-2">
            <p className="min-w-0 pt-2 break-words">
              <span className="text-sm text-suave">{formatDate(item.em)}</span> {item.texto}
            </p>
            <button
              type="button"
              aria-label={`Tirar anotação: ${item.texto}`}
              onClick={() => onChange(registro.filter(({ id }) => id !== item.id))}
              className="grid size-10 shrink-0 place-items-center rounded-md hover:bg-borda/40"
            >
              <X className="size-4" />
            </button>
          </li>
        ))}
      </ul>
      <form onSubmit={submit} className="flex items-end gap-2">
        <div className="min-w-0 flex-1">
          <Field label="Anotar" placeholder="Enter para gravar" maxLength={10_000} value={texto} onChange={(event) => setTexto(event.target.value)} />
        </div>
        <Button type="submit" disabled={!texto.trim()}>
          Anotar
        </Button>
      </form>
    </div>
  );
}
