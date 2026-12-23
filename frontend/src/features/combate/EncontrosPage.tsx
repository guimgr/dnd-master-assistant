import { Plus, Trash2 } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';

import { Button, Dialog, ErrorMessage, Loading, NumberInput, PageHeader, Panel, Select } from '@/components/ui';
import { NomeDoLivro, Pagina } from '@/features/personagens/partes';
import { usePersonagens } from '@/features/personagens/queries';
import type { CriaturaDetalhe } from '@/types';
import { descreverCriatura } from './Adicionar';
import { CriaturaForm } from './CriaturaForm';
import { useFiltroDeCriaturas } from './FiltroDeCriaturas';
import { Provisao } from './Provisao';
import { useCriaturas, useExcluirCriatura, useGravarCriatura, useProvisao, useRestaurarCriatura } from './queries';

export function EncontrosPage() {
  return (
    <>
      <PageHeader title="Encontros">
        <Link
          to="/combate"
          className="inline-flex min-h-10 items-center rounded-md bg-destaque px-4 text-sm font-medium text-sobre-destaque hover:opacity-90"
        >
          Montar em Combate
        </Link>
      </PageHeader>
      <div className="space-y-6">
        <Calculadora />
        <Criaturas />
      </div>
    </>
  );
}

function Calculadora() {
  const { data: personagens } = usePersonagens();
  const [quantos, setQuantos] = useState(4);
  const [nivel, setNivel] = useState(1);
  const [marcados, setMarcados] = useState<string[]>([]);
  const niveis = marcados.length
    ? (personagens?.filter(({ id }) => marcados.includes(id)).map((item) => item.nivel) ?? [])
    : Array.from({ length: quantos }, () => nivel);
  const { data, error } = useProvisao(niveis);
  return (
    <Panel title="Provisão de XP">
      <p className="mb-3 text-sm text-suave">
        Quanto XP de criaturas cabe em cada dificuldade. Ao montar um combate, a conta com as criaturas aparece sozinha.
      </p>
      <div className="mb-4 flex flex-wrap items-end gap-4">
        <label className="flex items-center gap-2 text-sm">
          Personagens
          <NumberInput className="w-16" min={1} max={30} value={quantos} disabled={marcados.length > 0} onCommit={setQuantos} />
        </label>
        <label className="flex items-center gap-2 text-sm">
          Nível
          <NumberInput className="w-16" min={1} max={20} value={nivel} disabled={marcados.length > 0} onCommit={setNivel} />
        </label>
      </div>
      {personagens && personagens.length > 0 && (
        <fieldset className="mb-4 flex flex-wrap gap-x-4 gap-y-2 text-sm">
          <legend className="mb-1 text-suave">Ou use as fichas</legend>
          {personagens.map((item) => (
            <label key={item.id} className="flex items-center gap-2">
              <input
                type="checkbox"
                className="size-4 accent-destaque"
                checked={marcados.includes(item.id)}
                onChange={(event) =>
                  setMarcados(event.target.checked ? [...marcados, item.id] : marcados.filter((id) => id !== item.id))
                }
              />
              {item.nome} (nível {item.nivel})
            </label>
          ))}
        </fieldset>
      )}
      {error && <ErrorMessage error={error} />}
      {data && (
        <>
          <Provisao dificuldade={data} />
          <p className="mt-3 text-sm">
            <Pagina referencia={data.ref} /> <span className="text-suave">do Livro do Mestre</span>
          </p>
        </>
      )}
    </Panel>
  );
}

function Criaturas() {
  const [lixeira, setLixeira] = useState(false);
  const { data, error, isPending, refetch } = useCriaturas(lixeira);
  const [editando, setEditando] = useState<CriaturaDetalhe | 'nova' | null>(null);
  const [origem, setOrigem] = useState('');
  const gravar = useGravarCriatura();
  const excluir = useExcluirCriatura();
  const restaurar = useRestaurarCriatura();
  const { campos, visiveis, sobra } = useFiltroDeCriaturas(
    data?.filter(({ ref }) => (origem === 'minhas' ? !ref : origem === 'livros' ? ref : true)) ?? [],
  );
  const fechar = () => {
    gravar.reset();
    setEditando(null);
  };
  return (
    <Panel title={lixeira ? 'Lixeira de criaturas' : 'Criaturas'}>
      <div className="mb-3 flex flex-wrap items-end justify-between gap-3">
        <div className="grid gap-3 sm:grid-cols-3">
          {campos}
          {!lixeira && (
            <Select label="Mostrar" value={origem} onChange={(event) => setOrigem(event.target.value)}>
              <option value="">Todas</option>
              <option value="minhas">As minhas</option>
              <option value="livros">Dos livros</option>
            </Select>
          )}
        </div>
        <div className="flex gap-2">
          <Button onClick={() => setLixeira(!lixeira)}>
            {lixeira ? (
              'Voltar às criaturas'
            ) : (
              <>
                <Trash2 aria-hidden className="size-4" /> Lixeira
              </>
            )}
          </Button>
          {!lixeira && (
            <Button variant="principal" onClick={() => setEditando('nova')}>
              <Plus aria-hidden className="size-4" /> Nova criatura
            </Button>
          )}
        </div>
      </div>
      {isPending && <Loading />}
      {error && <ErrorMessage error={error} onRetry={refetch} />}
      {(excluir.error ?? restaurar.error) && <ErrorMessage error={(excluir.error ?? restaurar.error)!} />}
      {data && visiveis.length === 0 && (
        <p className="text-suave">
          {data.length > 0 ? 'Nenhuma criatura encontrada.' : lixeira ? 'A lixeira está vazia.' : 'Nenhuma ainda. Digite os números de uma criatura para usar nos combates.'}
        </p>
      )}
      <ul className="divide-y divide-borda">
        {visiveis.map((criatura) => (
          <li key={criatura.chave} className="flex flex-wrap items-center gap-3 py-2">
            <div className="min-w-40 flex-1">
              <NomeDoLivro nome={criatura.dados.nome} chave={criatura.ref && criatura.chave} />{' '}
              {criatura.ref && <Pagina referencia={criatura.ref} />}
              <p className="text-sm text-suave">{descreverCriatura(criatura)}</p>
            </div>
            {!criatura.ref &&
              (lixeira ? (
                <Button disabled={restaurar.isPending} onClick={() => restaurar.mutate(criatura.chave)}>
                  Restaurar
                </Button>
              ) : (
                <>
                  <Button aria-label={`Editar ${criatura.dados.nome}`} onClick={() => setEditando(criatura)}>
                    Editar
                  </Button>
                  <Button
                    aria-label={`Mover ${criatura.dados.nome} para a lixeira`}
                    className="px-3"
                    disabled={excluir.isPending}
                    onClick={() => excluir.mutate(criatura.chave)}
                  >
                    <Trash2 aria-hidden className="size-4" />
                  </Button>
                </>
              ))}
          </li>
        ))}
      </ul>
      {sobra}
      <Dialog
        wide
        title={editando === 'nova' ? 'Nova criatura' : `Editar ${editando?.dados.nome ?? ''}`}
        open={editando !== null}
        onClose={fechar}
      >
        <CriaturaForm
          inicial={editando === 'nova' ? undefined : (editando?.dados ?? undefined)}
          submitLabel="Gravar"
          pending={gravar.isPending}
          error={gravar.error}
          onCancel={fechar}
          onSubmit={(dados) =>
            gravar.mutate({ id: editando === 'nova' ? undefined : editando?.chave, dados }, { onSuccess: fechar })
          }
        />
      </Dialog>
    </Panel>
  );
}
