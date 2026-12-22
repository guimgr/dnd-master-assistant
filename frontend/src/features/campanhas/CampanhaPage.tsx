import { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';

import { Button, ConfirmDialog, ErrorMessage, Field, Loading, PageHeader, Panel } from '@/components/ui';
import { useAutosave, type AutosaveStatus } from '@/hooks/useAutosave';
import type { CampanhaDetalhe, CampanhaEditar } from '@/types';
import { useCampanha, useEditarCampanha, useExcluirCampanha, useRestaurarCampanha } from './queries';

const STATUS: Record<AutosaveStatus, string> = {
  salvo: 'Tudo salvo',
  pendente: 'Alterações não salvas',
  salvando: 'Salvando…',
  erro: 'Não foi possível salvar',
};

export function CampanhaPage() {
  const { id = '' } = useParams();
  const { data, error, isPending, refetch } = useCampanha(id);
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  if (data.excluido_em) return <Deleted campanha={data} />;
  return <Editor key={id} campanha={data} />;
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

function Editor({ campanha }: { campanha: CampanhaDetalhe }) {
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
      <div className="mb-4 flex min-h-10 flex-wrap items-center gap-3 text-sm">
        <p role="status" className={status === 'erro' ? 'text-perigo' : 'text-suave'}>
          {STATUS[status]}
        </p>
        {status === 'erro' && <Button onClick={flush}>Tentar de novo</Button>}
      </div>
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
            hint="Ficam separadas do que os jogadores poderão ver nas próximas fases."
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
