import { FileUp, Plus, Trash2 } from 'lucide-react';
import { useRef, useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { Button, Dialog, ErrorMessage, Field, Loading, PageHeader, Panel } from '@/components/ui';
import { formatDate, plural } from '@/services/formato';
import type { PersonagemResumo } from '@/types';
import { descreverClasses } from './niveis';
import { useCriarPersonagem, useImportarPersonagem, usePersonagens, useRestaurarPersonagem } from './queries';

export function PersonagensPage() {
  const [trash, setTrash] = useState(false);
  const [creating, setCreating] = useState(false);
  const { data, error, isPending, refetch } = usePersonagens(trash);

  return (
    <>
      <PageHeader title={trash ? 'Lixeira de personagens' : 'Personagens'}>
        <Button onClick={() => setTrash(!trash)}>
          {trash ? (
            'Voltar aos personagens'
          ) : (
            <>
              <Trash2 aria-hidden className="size-4" /> Lixeira
            </>
          )}
        </Button>
        {!trash && (
          <>
            <Importar />
            <Button variant="principal" onClick={() => setCreating(true)}>
              <Plus aria-hidden className="size-4" /> Novo personagem
            </Button>
          </>
        )}
      </PageHeader>
      {isPending && <Loading />}
      {error && <ErrorMessage error={error} onRetry={refetch} />}
      {data?.length === 0 && (
        <Panel>
          <p className="text-suave">
            {trash ? 'A lixeira está vazia.' : 'Nenhum personagem ainda. Crie o primeiro para começar.'}
          </p>
        </Panel>
      )}
      {trash ? <TrashList personagens={data ?? []} /> : <PersonagemGrid personagens={data ?? []} />}
      <Dialog title="Novo personagem" open={creating} onClose={() => setCreating(false)}>
        <NovoPersonagem onClose={() => setCreating(false)} />
      </Dialog>
    </>
  );
}

export const descreverPersonagem = ({ classes, nivel, especie }: PersonagemResumo) =>
  [descreverClasses(classes, nivel), especie].filter(Boolean).join(' · ');

export function PersonagemGrid({ personagens }: { personagens: PersonagemResumo[] }) {
  return (
    <ul className="grid gap-4 sm:grid-cols-2">
      {personagens.map((personagem) => (
        <li key={personagem.id} className="min-w-0">
          <Link
            to={`/personagens/${personagem.id}`}
            className="block h-full rounded-lg border border-borda bg-painel p-5 transition hover:border-destaque"
          >
            <h2 className="text-lg break-words">{personagem.nome}</h2>
            <p className="text-sm break-words text-destaque">{descreverPersonagem(personagem)}</p>
            <p className="mt-2">
              PV {personagem.pv_atual}/{personagem.pv_maximo} · CA {personagem.classe_armadura}
            </p>
            {personagem.pendencias > 0 && (
              <p className="mt-1 text-sm text-perigo">
                {personagem.pendencias === 1 ? 'Falta' : 'Faltam'} {plural(personagem.pendencias, 'escolha', 'escolhas')}
              </p>
            )}
            <p className="mt-2 text-sm text-suave">
              {[personagem.jogador && `Jogador: ${personagem.jogador}`, personagem.campanha].filter(Boolean).join(' · ')}
            </p>
          </Link>
        </li>
      ))}
    </ul>
  );
}

function NovoPersonagem({ onClose }: { onClose: () => void }) {
  const [nome, setNome] = useState('');
  const [jogador, setJogador] = useState('');
  const criar = useCriarPersonagem();
  const navigate = useNavigate();
  const submit = (event: FormEvent) => {
    event.preventDefault();
    criar.mutate({ nome, jogador }, { onSuccess: ({ id }) => navigate(`/personagens/${id}/criar`) });
  };
  return (
    <form onSubmit={submit} className="space-y-4">
      <Field label="Nome" autoFocus required maxLength={120} value={nome} onChange={(e) => setNome(e.target.value)} />
      <Field
        label="Jogador"
        hint="Opcional. Quem vai jogar com este personagem."
        maxLength={120}
        value={jogador}
        onChange={(e) => setJogador(e.target.value)}
      />
      {criar.error && <ErrorMessage error={criar.error} />}
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancelar</Button>
        <Button type="submit" variant="principal" disabled={criar.isPending || !nome.trim()}>
          Começar a criação
        </Button>
      </div>
    </form>
  );
}

function Importar() {
  const input = useRef<HTMLInputElement>(null);
  const importar = useImportarPersonagem();
  const [invalido, setInvalido] = useState(false);
  const navigate = useNavigate();
  const read = async (file: File | undefined) => {
    if (!file) return;
    try {
      const data: unknown = JSON.parse(await file.text());
      setInvalido(false);
      importar.mutate(data, { onSuccess: ({ id }) => navigate(`/personagens/${id}`) });
    } catch {
      setInvalido(true);
    }
  };
  const message = invalido || importar.error;
  return (
    <>
      <Button disabled={importar.isPending} onClick={() => input.current?.click()}>
        <FileUp aria-hidden className="size-4" /> Importar
      </Button>
      <input
        ref={input}
        type="file"
        accept=".json,application/json"
        aria-label="Arquivo de personagem"
        className="hidden"
        onChange={(event) => {
          void read(event.target.files?.[0]);
          event.target.value = '';
        }}
      />
      {message && (
        <p role="alert" className="w-full text-sm text-perigo">
          Este arquivo não é uma ficha exportada por este aplicativo.
        </p>
      )}
    </>
  );
}

function TrashList({ personagens }: { personagens: PersonagemResumo[] }) {
  const restaurar = useRestaurarPersonagem();
  return (
    <div className="space-y-3">
      {restaurar.error && <ErrorMessage error={restaurar.error} />}
      <ul className="space-y-2">
        {personagens.map((personagem) => (
          <li
            key={personagem.id}
            className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-borda bg-painel p-4"
          >
            <div className="min-w-0">
              <p className="font-medium break-words">{personagem.nome}</p>
              <p className="text-sm text-suave">
                {descreverPersonagem(personagem)}
                {personagem.excluido_em && ` · excluído em ${formatDate(personagem.excluido_em)}`}
              </p>
            </div>
            <Button disabled={restaurar.isPending} onClick={() => restaurar.mutate(personagem.id)}>
              Restaurar
            </Button>
          </li>
        ))}
      </ul>
    </div>
  );
}
