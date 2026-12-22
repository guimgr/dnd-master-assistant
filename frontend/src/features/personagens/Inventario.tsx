import { Plus, Trash2 } from 'lucide-react';
import { useId, useState, type FormEvent } from 'react';

import { Button, NumberInput, Panel } from '@/components/ui';
import { resumoEquipamento } from '@/features/biblioteca/EquipamentosPage';
import { useEquipamentos } from '@/features/biblioteca/queries';
import { formatNumber, normalize } from '@/services/formato';
import type { ItemInventario } from '@/types';
import { useFicha } from './contexto';
import { NomeDoLivro } from './partes';

const MOEDAS = [
  ['pc', 'PC', 'Peças de Cobre'],
  ['pp', 'PP', 'Peças de Prata'],
  ['pe', 'PE', 'Peças de Electro'],
  ['po', 'PO', 'Peças de Ouro'],
  ['pl', 'PL', 'Peças de Platina'],
] as const;

export function Inventario() {
  const { personagem, ficha: mudar } = useFicha();
  const { ficha, calculo } = personagem;
  const { data } = useEquipamentos();
  const inventario = ficha.inventario ?? [];
  const doLivro = new Map(data?.map((item) => [item.chave, item]));
  const trocar = (id: string, mudancas: Partial<ItemInventario>) =>
    mudar({ inventario: inventario.map((item) => (item.id === id ? { ...item, ...mudancas } : item)) });
  const cheio = calculo.peso > calculo.capacidade_carga;

  return (
    <div className="space-y-6">
      <Panel title="Dinheiro">
        <div className="flex flex-wrap gap-4">
          {MOEDAS.map(([id, sigla, nome]) => (
            <label key={id} className="flex items-center gap-2 text-sm" title={nome}>
              {sigla}
              <NumberInput
                aria-label={nome}
                className="w-20"
                max={10_000_000}
                value={ficha.moedas?.[id] ?? 0}
                onCommit={(valor) => mudar({ moedas: { [id]: valor } as typeof ficha.moedas })}
              />
            </label>
          ))}
        </div>
      </Panel>
      <Panel title="Itens">
        <p className={`mb-3 text-sm ${cheio ? 'text-perigo' : 'text-suave'}`}>
          Peso: {formatNumber(calculo.peso)} kg de {formatNumber(calculo.capacidade_carga)} kg
          {cheio && '. Acima da capacidade de carga.'}
        </p>
        {inventario.length === 0 && <p className="text-suave">O inventário está vazio.</p>}
        <ul className="divide-y divide-borda">
          {inventario.map((item) => {
            const dados = doLivro.get(item.chave ?? '');
            const equipavel = dados?.dano || dados?.classe_armadura;
            return (
              <li key={item.id} className="flex flex-wrap items-center gap-x-3 gap-y-2 py-2">
                <NumberInput
                  aria-label={`Quantidade de ${item.nome}`}
                  className="w-16"
                  max={100_000}
                  value={item.quantidade ?? 1}
                  onCommit={(quantidade) => trocar(item.id, { quantidade })}
                />
                <div className="min-w-40 flex-1">
                  <NomeDoLivro nome={item.nome} chave={item.chave} />
                  {dados && <p className="text-sm text-suave">{resumoEquipamento(dados)}</p>}
                </div>
                {equipavel && (
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      aria-label={`${item.nome} equipado`}
                      checked={item.equipado ?? false}
                      onChange={(event) => trocar(item.id, { equipado: event.target.checked })}
                      className="size-4 accent-destaque"
                    />
                    Equipado
                  </label>
                )}
                <button
                  type="button"
                  aria-label={`Remover ${item.nome}`}
                  title="Remover"
                  onClick={() => mudar({ inventario: inventario.filter(({ id }) => id !== item.id) })}
                  className="inline-flex size-9 items-center justify-center rounded-md text-suave hover:text-perigo print:hidden"
                >
                  <Trash2 aria-hidden className="size-4" />
                </button>
              </li>
            );
          })}
        </ul>
        <AdicionarItem />
      </Panel>
    </div>
  );
}

/** Um nome da lista traz peso, dano e CA do livro. Qualquer outro entra como item livre. */
function AdicionarItem() {
  const { personagem, ficha } = useFicha();
  const { data } = useEquipamentos();
  const [nome, setNome] = useState('');
  const lista = useId();
  const submit = (event: FormEvent) => {
    event.preventDefault();
    const limpo = nome.trim();
    if (!limpo) return;
    const dados = data?.find((item) => normalize(item.nome) === normalize(limpo));
    const item: ItemInventario = {
      id: Array.from(crypto.getRandomValues(new Uint8Array(8)), (byte) => byte.toString(16).padStart(2, '0')).join(''),
      nome: dados?.nome ?? limpo,
      chave: dados?.chave ?? null,
      quantidade: 1,
      equipado: false,
      origem: 'manual',
      notas: '',
    };
    ficha({ inventario: [...(personagem.ficha.inventario ?? []), item] });
    setNome('');
  };
  return (
    <form onSubmit={submit} className="mt-4 flex gap-2 border-t border-borda pt-4 print:hidden">
      <input
        aria-label="Novo item"
        placeholder="Nome do item"
        list={lista}
        maxLength={120}
        value={nome}
        onChange={(event) => setNome(event.target.value)}
        className="min-h-10 min-w-0 flex-1 rounded-md border border-borda bg-fundo px-3"
      />
      <datalist id={lista}>
        {data?.map((item) => (
          <option key={item.chave} value={item.nome} />
        ))}
      </datalist>
      <Button type="submit" disabled={!nome.trim()}>
        <Plus aria-hidden className="size-4" /> Adicionar
      </Button>
    </form>
  );
}
