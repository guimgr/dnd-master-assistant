import { useState, type ReactNode } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';

import { Abas } from '@/components/Abas';
import { Salvamento } from '@/components/Salvamento';
import { Button, ConfirmDialog, ErrorMessage, Field, Loading, PageHeader, Panel } from '@/components/ui';
import { useAutosave } from '@/hooks/useAutosave';
import { Calendario } from '@/features/calendario/Calendario';
import { ListaEntidades } from '@/features/mundo/ListaEntidades';
import { VisaoDosJogadores } from '@/features/mundo/VisaoDosJogadores';
import { ListaSessoes } from '@/features/sessoes/ListaSessoes';
import type { CampanhaDetalhe, CampanhaEditar } from '@/types';
import { Grupo } from './Grupo';
import { useCampanha, useEditarCampanha, useExcluirCampanha, useRestaurarCampanha } from './queries';

export function CampanhaPage() {
  const { id = '' } = useParams();
  const { data, error, isPending, refetch } = useCampanha(id);
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  if (data.excluido_em) return <Deleted campanha={data} />;
  return <Campanha key={id} campanha={data} />;
}

const ABAS = [
  { id: 'geral', label: 'Dados gerais' },
  { id: 'mundo', label: 'Mundo' },
  { id: 'sessoes', label: 'Sessões' },
  { id: 'calendario', label: 'Calendário' },
  { id: 'grupo', label: 'Grupo e combates' },
  { id: 'jogadores', label: 'Visão dos jogadores' },
];

function Campanha({ campanha }: { campanha: CampanhaDetalhe }) {
  const [params, setParams] = useSearchParams();
  const aba = params.get('aba') ?? 'geral';
  const abas = (
    <div className="mb-6">
      <Abas label="Partes da campanha" abas={ABAS} atual={aba} onChange={(id) => setParams({ aba: id }, { replace: true })} />
    </div>
  );
  const partes: Record<string, ReactNode> = {
    mundo: <ListaEntidades campanhaId={campanha.id} />,
    sessoes: <ListaSessoes campanhaId={campanha.id} />,
    calendario: <Calendario campanhaId={campanha.id} />,
    grupo: <Grupo campanhaId={campanha.id} />,
    jogadores: <VisaoDosJogadores campanhaId={campanha.id} />,
  };
  if (!partes[aba]) return <Editor campanha={campanha} abas={abas} />;
  return (
    <>
      <PageHeader title={campanha.nome} />
      {abas}
      {partes[aba]}
    </>
  );
}

function Deleted({ campanha }: { campanha: CampanhaDetalhe }) {
  const restaurar = useRestaurarCampanha();
  return (
    <>
      <PageHeader title={campanha.nome} />
      <Panel>
        <p className="mb-4">Esta campanha está na lixeira.</p>
        {restaurar.error && <ErrorMessage error={restaurar.error} />}
        <Button disabled={restaurar.isPending} onClick={() => restaurar.mutate(campanha.id)}>
          Restaurar
        </Button>
      </Panel>
    </>
  );
}

function Editor({ campanha, abas }: { campanha: CampanhaDetalhe; abas: ReactNode }) {
  const [form, setForm] = useState({
    nome: campanha.nome,
    cenario: campanha.cenario,
    descricao: campanha.descricao,
    notas_mestre: campanha.notas_mestre,
  });
  const [confirming, setConfirming] = useState(false);
  const { status, change, discard, flush } = useAutosave<CampanhaEditar>(useEditarCampanha(campanha.id));
  const excluir = useExcluirCampanha();
  const navigate = useNavigate();

  const bind = (field: keyof typeof form) => ({
    value: form[field],
    onChange: (event: { target: { value: string } }) => {
      const { value } = event.target;
      setForm((current) => ({ ...current, [field]: value }));
      if (field === 'nome' && !value.trim()) discard('nome');
      else change({ [field]: value });
    },
  });

  const remove = async () => {
    await flush();
    excluir.mutate(campanha.id, { onSuccess: () => navigate('/campanhas') });
  };

  return (
    <>
      <PageHeader title={form.nome.trim() || campanha.nome}>
        <Button variant="perigo" onClick={() => setConfirming(true)}>
          Excluir
        </Button>
      </PageHeader>
      {abas}
      <Salvamento status={status} onRetry={flush} />
      <div className="space-y-6">
        <Panel title="Dados gerais">
          <div className="space-y-4">
            <Field
              label="Nome"
              maxLength={120}
              error={form.nome.trim() ? undefined : 'A campanha precisa de um nome. O anterior foi mantido.'}
              {...bind('nome')}
            />
            <Field label="Cenário" maxLength={120} {...bind('cenario')} />
            <Field label="Descrição" multiline={5} maxLength={100_000} {...bind('descricao')} />
          </div>
        </Panel>
        <Panel title="Anotações do mestre">
          <Field
            label="Notas privadas"
            hint="Nunca aparecem na visão dos jogadores. A descrição, o nome e o cenário aparecem."
            multiline={10}
            maxLength={100_000}
            {...bind('notas_mestre')}
          />
        </Panel>
      </div>
      <ConfirmDialog
        title="Mover para a lixeira?"
        confirmLabel="Mover para a lixeira"
        open={confirming}
        pending={excluir.isPending}
        error={excluir.error}
        onConfirm={remove}
        onClose={() => setConfirming(false)}
      >
        <p>Você poderá restaurar “{campanha.nome}” depois, com todos os dados.</p>
      </ConfirmDialog>
    </>
  );
}
