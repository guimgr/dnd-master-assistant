import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { Button, ConfirmDialog, ErrorMessage, Loading, PageHeader, Panel } from '@/components/ui';
import { ConfiguracaoIA } from '@/features/assistente/ConfiguracaoIA';
import { useTema, type Tema } from '@/hooks/useTema';
import { api } from '@/services/api';
import { formatDate, formatSize } from '@/services/formato';
import type { Backup } from '@/types';

const TEMAS: { value: Tema; label: string }[] = [
  { value: 'claro', label: 'Claro' },
  { value: 'escuro', label: 'Escuro' },
  { value: 'sistema', label: 'Igual ao do Windows' },
];

const MOTIVOS: Record<Backup['motivo'], string> = {
  manual: 'Criado por você',
  automatico: 'Automático, do dia',
  migracao: 'Automático, antes de atualizar o banco',
  restauracao: 'Automático, antes de uma restauração',
};

const NA_LISTA = 6;

export function ConfiguracoesPage() {
  return (
    <>
      <PageHeader title="Configurações" />
      <div className="space-y-6">
        <Aparencia />
        <Panel title="Assistente de IA">
          <ConfiguracaoIA />
        </Panel>
        <Backups />
        <Sistema />
      </div>
    </>
  );
}

function Aparencia() {
  const [tema, setTema] = useTema();
  return (
    <Panel title="Aparência">
      <fieldset>
        <legend className="mb-2 text-sm font-medium">Tema</legend>
        <div className="flex flex-wrap gap-x-6 gap-y-2">
          {TEMAS.map(({ value, label }) => (
            <label key={value} className="flex items-center gap-2 py-1">
              <input
                type="radio"
                name="tema"
                className="size-4 accent-destaque"
                checked={tema === value}
                onChange={() => setTema(value)}
              />
              {label}
            </label>
          ))}
        </div>
      </fieldset>
    </Panel>
  );
}

function Backups() {
  const client = useQueryClient();
  const [todos, setTodos] = useState(false);
  const [selected, setSelected] = useState<Backup | null>(null);
  const { data, error, isPending, refetch } = useQuery({ queryKey: ['backups'], queryFn: api.backups.listar });
  const criar = useMutation({
    mutationFn: api.backups.criar,
    onSuccess: () => client.invalidateQueries({ queryKey: ['backups'] }),
  });
  const restaurar = useMutation({
    mutationFn: api.backups.restaurar,
    onSuccess: () => {
      setSelected(null);
      // Tudo o que estava em memória veio do banco anterior.
      client.removeQueries({ queryKey: ['campanhas'] });
      return client.invalidateQueries();
    },
  });

  return (
    <Panel title="Backups">
      <p className="mb-4 text-suave">Cada backup guarda todas as campanhas, fichas e o histórico em um arquivo neste computador. O aplicativo faz um por
        dia sozinho, quando algo mudou, e não apaga os antigos.</p>
      <Button variant="principal" disabled={criar.isPending} onClick={() => criar.mutate()}>
        Criar backup agora
      </Button>
      <div className="mt-4 space-y-3">
        {criar.error && <ErrorMessage error={criar.error} />}
        {restaurar.isSuccess && <p role="status">Backup restaurado. O estado anterior também foi guardado na lista.</p>}
        {isPending && <Loading />}
        {error && <ErrorMessage error={error} onRetry={refetch} />}
        {data?.length === 0 && <p>Nenhum backup ainda.</p>}
        <ul className="divide-y divide-borda">
          {(todos ? data : data?.slice(0, NA_LISTA))?.map((backup) => (
            <li key={backup.nome} className="flex flex-wrap items-center justify-between gap-3 py-3">
              <div>
                <p className="font-medium">{formatDate(backup.criado_em)}</p>
                <p className="text-sm text-suave">
                  {MOTIVOS[backup.motivo]} · {formatSize(backup.tamanho_bytes)}
                </p>
              </div>
              <Button
                aria-label={`Restaurar backup de ${formatDate(backup.criado_em)}`}
                onClick={() => {
                  restaurar.reset();
                  setSelected(backup);
                }}
              >
                Restaurar
              </Button>
            </li>
          ))}
        </ul>
        {data && data.length > NA_LISTA && (
          <Button onClick={() => setTodos(!todos)}>{todos ? 'Mostrar menos' : `Mostrar todos (${data.length})`}</Button>
        )}
      </div>
      <ConfirmDialog
        title="Restaurar este backup?"
        confirmLabel="Restaurar"
        open={selected !== null}
        pending={restaurar.isPending}
        error={restaurar.error}
        onConfirm={() => selected && restaurar.mutate(selected.nome)}
        onClose={() => setSelected(null)}
      >
        <p>
          Os dados atuais serão trocados pelos de {selected && formatDate(selected.criado_em)}. Antes disso, o aplicativo
          guarda um backup do estado atual.
        </p>
      </ConfirmDialog>
    </Panel>
  );
}

function Sistema() {
  const { data, error } = useQuery({ queryKey: ['situacao'], queryFn: api.situacao });
  return (
    <Panel title="Sistema">
      {error && <ErrorMessage error={error} />}
      {data && (
        <dl className="grid gap-x-6 gap-y-2 sm:grid-cols-[auto_1fr]">
          <dt className="text-suave">Versão</dt>
          <dd>{data.versao}</dd>
          <dt className="text-suave">Pasta dos dados</dt>
          <dd className="break-all">{data.pasta_dados}</dd>
        </dl>
      )}
    </Panel>
  );
}
