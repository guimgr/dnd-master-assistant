import { Plus, Trash2 } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { Button, Dialog, ErrorMessage, Field, Loading, PageHeader, Panel, Select } from '@/components/ui';
import { LerNoLivro } from '@/features/personagens/partes';
import { usePersonagens } from '@/features/personagens/queries';
import { api } from '@/services/api';
import { plural } from '@/services/formato';
import type { BastiaoResumo, InstalacaoDisponivel } from '@/types';
import { useBastioes, useDisponiveis, useMudarBastiao } from './queries';

export const BASICAS = ['Cozinha', 'Depósito', 'Jardim', 'Quarto', 'Sala de jantar', 'Salão'];
const ESPECIAIS_POR_NIVEL = [[17, 6], [13, 5], [9, 4], [5, 2]] as const;
const NIVEL_MINIMO = 5;

export function BastioesPage() {
  const [trash, setTrash] = useState(false);
  const [creating, setCreating] = useState(false);
  const { data, error, isPending, refetch } = useBastioes(trash);
  return (
    <>
      <PageHeader title={trash ? 'Lixeira de bastiões' : 'Bastiões'}>
        <Button onClick={() => setTrash(!trash)}>
          {trash ? (
            'Voltar aos bastiões'
          ) : (
            <>
              <Trash2 aria-hidden className="size-4" /> Lixeira
            </>
          )}
        </Button>
        {!trash && (
          <Button variant="principal" onClick={() => setCreating(true)}>
            <Plus aria-hidden className="size-4" /> Fundar bastião
          </Button>
        )}
      </PageHeader>
      {isPending && <Loading />}
      {error && <ErrorMessage error={error} onRetry={refetch} />}
      {data?.length === 0 && (
        <Panel>
          <p className="text-suave">
            {trash
              ? 'A lixeira está vazia.'
              : 'Nenhum bastião ainda. Os personagens ganham o seu no nível 5, se o Mestre usar bastiões na campanha.'}
          </p>
        </Panel>
      )}
      <ul className="grid gap-4 sm:grid-cols-2">
        {data?.map((bastiao) => (
          <li key={bastiao.id} className="min-w-0">
            {trash ? <NaLixeira bastiao={bastiao} /> : <Cartao bastiao={bastiao} />}
          </li>
        ))}
      </ul>
      <Dialog wide title="Fundar bastião" open={creating} onClose={() => setCreating(false)}>
        <Fundar onClose={() => setCreating(false)} />
      </Dialog>
    </>
  );
}

const Cartao = ({ bastiao }: { bastiao: BastiaoResumo }) => (
  <Link
    to={`/bastioes/${bastiao.id}`}
    className="block h-full rounded-lg border border-borda bg-painel p-5 transition hover:border-destaque"
  >
    <h2 className="text-lg break-words">{bastiao.nome}</h2>
    <p className="text-sm text-destaque">
      De {bastiao.personagem}, nível {bastiao.nivel}
    </p>
    <p className="mt-2 text-sm text-suave">
      {plural(bastiao.especiais, 'instalação especial', 'instalações especiais')} ·{' '}
      {plural(bastiao.defensores, 'defensor', 'defensores')} · {plural(bastiao.turnos, 'turno', 'turnos')}
    </p>
    {bastiao.evento_pendente && <p className="mt-1 text-sm font-medium text-perigo">Há um evento para resolver</p>}
  </Link>
);

function NaLixeira({ bastiao }: { bastiao: BastiaoResumo }) {
  const restaurar = useMudarBastiao(api.bastioes.restaurar);
  return (
    <div className="space-y-3 rounded-lg border border-borda bg-painel p-4">
      <p className="font-medium break-words">
        {bastiao.nome}, de {bastiao.personagem}
      </p>
      {restaurar.error && <ErrorMessage error={restaurar.error} />}
      <Button disabled={restaurar.isPending} onClick={() => restaurar.mutate(bastiao.id)}>
        Restaurar
      </Button>
    </div>
  );
}

function Fundar({ onClose }: { onClose: () => void }) {
  const navigate = useNavigate();
  const { data: personagens } = usePersonagens();
  const { data: bastioes } = useBastioes();
  const [dono, setDono] = useState('');
  const [nome, setNome] = useState('');
  const [basicas, setBasicas] = useState(['Quarto', 'Salão']);
  const [especiais, setEspeciais] = useState<string[]>([]);
  const criar = useMudarBastiao(api.bastioes.criar);
  const disponiveis = useDisponiveis(dono);
  const personagem = personagens?.find(({ id }) => id === dono);
  const total = ESPECIAIS_POR_NIVEL.find(([nivel]) => (personagem?.nivel ?? 0) >= nivel)?.[1] ?? 0;
  const comBastiao = new Set(bastioes?.map(({ personagem_id }) => personagem_id));

  const enviar = (event: FormEvent) => {
    event.preventDefault();
    criar.mutate(
      {
        personagem_id: dono,
        nome,
        basicas: [
          { nome: basicas[0]!, espaco: 'Apertado' },
          { nome: basicas[1]!, espaco: 'Espaçoso' },
        ],
        especiais,
      },
      { onSuccess: ({ id }) => navigate(`/bastioes/${id}`) },
    );
  };

  return (
    <form onSubmit={enviar} className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <Select
          label="Dono"
          required
          value={dono}
          onChange={(event) => {
            setDono(event.target.value);
            setEspeciais([]);
          }}
        >
          <option value="">Escolha o personagem…</option>
          {personagens
            ?.filter(({ id }) => !comBastiao.has(id))
            .map(({ id, nome, nivel }) => (
              <option key={id} value={id}>
                {nome}, nível {nivel}
              </option>
            ))}
        </Select>
        <Field label="Nome do bastião" required maxLength={120} value={nome} onChange={(event) => setNome(event.target.value)} />
        {['Instalação básica apertada', 'Instalação básica espaçosa'].map((label, index) => (
          <Select
            key={label}
            label={label}
            value={basicas[index]}
            onChange={(event) => setBasicas(basicas.map((atual, i) => (i === index ? event.target.value : atual)))}
          >
            {BASICAS.map((item) => (
              <option key={item}>{item}</option>
            ))}
          </Select>
        ))}
      </div>
      {personagem && personagem.nivel < NIVEL_MINIMO && (
        <p className="text-sm text-perigo">
          Pelo livro, bastiões são obtidos no nível {NIVEL_MINIMO} (Mestre, p. 333). Você pode fundar mesmo assim.
        </p>
      )}
      {disponiveis.error && <ErrorMessage error={disponiveis.error} />}
      {disponiveis.data && (
        <fieldset>
          <legend className="mb-2 text-sm font-medium">
            Instalações especiais, {especiais.length} de {total}
          </legend>
          {disponiveis.data.length === 0 && (
            <p className="text-sm text-suave">Importe o Livro do Mestre para escolher as instalações especiais.</p>
          )}
          <ListaDeEspeciais
            itens={disponiveis.data
              .filter(({ nivel }) => nivel <= (personagem?.nivel ?? 0))
              .sort((a, b) => Number(a.atende === false) - Number(b.atende === false))}
            escolhidas={especiais}
            cheio={especiais.length >= total}
            onChange={setEspeciais}
          />
        </fieldset>
      )}
      {criar.error && <ErrorMessage error={criar.error} />}
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancelar</Button>
        <Button type="submit" variant="principal" disabled={!dono || !nome.trim() || criar.isPending}>
          Fundar
        </Button>
      </div>
    </form>
  );
}

const ListaDeEspeciais = ({
  itens,
  escolhidas,
  cheio,
  onChange,
}: {
  itens: InstalacaoDisponivel[];
  escolhidas: string[];
  cheio: boolean;
  onChange: (chaves: string[]) => void;
}) => (
  <ul className="max-h-72 divide-y divide-borda overflow-y-auto rounded-md border border-borda">
    {itens.map((item) => {
      const marcada = escolhidas.includes(item.chave);
      return (
        <li key={item.chave} className="flex items-center gap-2 px-3 py-1.5">
          <label className="flex min-w-0 flex-1 items-start gap-3 py-1">
            <input
              type="checkbox"
              className="mt-1 size-4 accent-destaque"
              checked={marcada}
              disabled={!marcada && cheio}
              onChange={() => onChange(marcada ? escolhidas.filter((chave) => chave !== item.chave) : [...escolhidas, item.chave])}
            />
            <span>
              {item.nome}
              <span className="block text-sm text-suave">{descreverEspecial(item)}</span>
              <Requisito item={item} />
            </span>
          </label>
          <LerNoLivro nome={item.nome} chave={item.chave} />
        </li>
      );
    })}
  </ul>
);

export const descreverEspecial = (item: InstalacaoDisponivel) =>
  `Nível ${item.nivel} · ${item.ordem} · ${item.espaco} · ${plural(item.contratados, 'contratado', 'contratados')}`;

export const Requisito = ({ item }: { item: InstalacaoDisponivel }) =>
  item.pre_requisito && (
    <span className={`block text-sm ${item.atende ? 'text-suave' : 'text-perigo'}`}>
      {item.atende === false ? 'Não atende: ' : item.atende === null ? 'Confira: ' : 'Atende: '}
      {item.pre_requisito}
    </span>
  );
