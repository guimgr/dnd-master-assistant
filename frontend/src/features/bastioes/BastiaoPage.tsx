import { useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';

import { Abas } from '@/components/Abas';
import { Button, ConfirmDialog, ErrorMessage, Loading, PageHeader, Panel } from '@/components/ui';
import { api } from '@/services/api';
import { formatPreco } from '@/services/dinheiro';
import { plural } from '@/services/formato';
import type { BastiaoDetalhe } from '@/types';
import { Defesa } from './Defesa';
import { Historico } from './Historico';
import { Instalacoes } from './Instalacoes';
import { useBastiao, useMudarBastiao } from './queries';
import { Turno } from './Turno';

export function BastiaoPage() {
  const { id = '' } = useParams();
  const { data, error, isPending, refetch } = useBastiao(id);
  const [params, setParams] = useSearchParams();
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  if (data.excluido_em) return <NaLixeira bastiao={data} />;
  const abas = [
    { id: 'turno', label: 'Turno', conteudo: <Turno key={data.turnos} bastiao={data} /> },
    { id: 'instalacoes', label: 'Instalações', conteudo: <Instalacoes bastiao={data} /> },
    { id: 'defesa', label: 'Defesa e depósito', conteudo: <Defesa bastiao={data} /> },
    { id: 'historico', label: 'Histórico', conteudo: <Historico bastiao={data} /> },
  ];
  const atual = abas.find((aba) => aba.id === params.get('aba')) ?? abas[0]!;
  return (
    <>
      <Cabecalho bastiao={data} />
      {data.avisos.length > 0 && (
        <ul className="mb-4 space-y-1 rounded-lg border border-perigo bg-painel p-4 text-sm">
          {data.avisos.map((aviso) => (
            <li key={aviso}>{aviso}</li>
          ))}
        </ul>
      )}
      <div className="space-y-6">
        <Abas label="Partes do bastião" abas={abas} atual={atual.id} onChange={(aba) => setParams({ aba }, { replace: true })} />
        {atual.conteudo}
      </div>
    </>
  );
}

function Cabecalho({ bastiao }: { bastiao: BastiaoDetalhe }) {
  const navigate = useNavigate();
  const [excluindo, setExcluindo] = useState(false);
  const excluir = useMudarBastiao(api.bastioes.excluir);
  return (
    <>
      <PageHeader title={bastiao.nome}>
        <Button variant="perigo" onClick={() => setExcluindo(true)}>
          Excluir
        </Button>
      </PageHeader>
      <p className="-mt-3 mb-4 text-suave">
        De{' '}
        <Link to={`/personagens/${bastiao.personagem_id}`} className="text-destaque underline">
          {bastiao.personagem}
        </Link>
        , nível {bastiao.nivel}, com {formatPreco(bastiao.moedas_pc)} · {bastiao.especiais} de {bastiao.total_de_especiais}{' '}
        instalações especiais · {plural(bastiao.defensores, 'defensor', 'defensores')}
      </p>
      <ConfirmDialog
        title="Mover para a lixeira?"
        confirmLabel="Mover para a lixeira"
        open={excluindo}
        pending={excluir.isPending}
        error={excluir.error}
        onConfirm={() => excluir.mutate(bastiao.id, { onSuccess: () => navigate('/bastioes') })}
        onClose={() => setExcluindo(false)}
      >
        <p>Você poderá restaurar “{bastiao.nome}” depois, com o histórico.</p>
      </ConfirmDialog>
    </>
  );
}

function NaLixeira({ bastiao }: { bastiao: BastiaoDetalhe }) {
  const restaurar = useMudarBastiao(api.bastioes.restaurar);
  return (
    <>
      <PageHeader title={bastiao.nome} />
      <Panel>
        <p className="mb-4">Este bastião está na lixeira.</p>
        {restaurar.error && <ErrorMessage error={restaurar.error} />}
        <Button disabled={restaurar.isPending} onClick={() => restaurar.mutate(bastiao.id)}>
          Restaurar
        </Button>
      </Panel>
    </>
  );
}
