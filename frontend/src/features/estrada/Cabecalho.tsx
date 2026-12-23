import { useState, type ReactNode } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { Button, ConfirmDialog, ErrorMessage, PageHeader, Panel } from '@/components/ui';
import { api } from '@/services/api';
import type { ResumoDeEstrada } from '@/types';
import { useMudar, type TipoDeEstrada } from './queries';

export function Cabecalho({ tipo, item, children }: { tipo: TipoDeEstrada; item: ResumoDeEstrada; children?: ReactNode }) {
  const navigate = useNavigate();
  const [excluindo, setExcluindo] = useState(false);
  const excluir = useMudar(tipo, (id: string) => api[tipo].excluir(id) as never);
  return (
    <>
      <PageHeader title={item.nome}>
        {children}
        <Button variant="perigo" onClick={() => setExcluindo(true)}>
          Excluir
        </Button>
      </PageHeader>
      <p className="-mt-3 mb-4 text-suave">
        <Link to={`/viagens?aba=${tipo}`} className="text-destaque underline">
          {tipo === 'viagens' ? 'Viagens' : 'Perseguições'}
        </Link>
        {' · '}
        {[item.situacao, item.campanha].filter(Boolean).join(' · ')}
      </p>
      <ConfirmDialog
        title="Mover para a lixeira?"
        confirmLabel="Mover para a lixeira"
        open={excluindo}
        pending={excluir.isPending}
        error={excluir.error}
        onConfirm={() => excluir.mutate(item.id, { onSuccess: () => navigate(`/viagens?aba=${tipo}`) })}
        onClose={() => setExcluindo(false)}
      >
        <p>Você poderá restaurar “{item.nome}” depois.</p>
      </ConfirmDialog>
    </>
  );
}

export function NaLixeira({ tipo, item }: { tipo: TipoDeEstrada; item: ResumoDeEstrada }) {
  const restaurar = useMudar(tipo, (id: string) => api[tipo].restaurar(id) as never);
  return (
    <>
      <PageHeader title={item.nome} />
      <Panel>
        <p className="mb-4">Está na lixeira.</p>
        {restaurar.error && <ErrorMessage error={restaurar.error} />}
        <Button disabled={restaurar.isPending} onClick={() => restaurar.mutate(item.id)}>
          Restaurar
        </Button>
      </Panel>
    </>
  );
}
