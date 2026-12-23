import { Coins, Pencil, Plus, Store, Trash2 } from 'lucide-react';
import { useId, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';

import { Button, Dialog, ErrorMessage, Loading, NumberInput, Panel } from '@/components/ui';
import { resumoEquipamento } from '@/features/biblioteca/EquipamentosPage';
import { useEquipamentos, useLoja } from '@/features/biblioteca/queries';
import { formatPreco, totalEmCobre } from '@/services/dinheiro';
import { formatNumber, normalize, plural } from '@/services/formato';
import type { EquipamentoLista, ItemInventario, Oferta } from '@/types';
import { useFicha } from './contexto';
import { emUso, valorDeVenda } from './ofertas';
import { NomeDoLivro } from './partes';
import { Preco } from './Preco';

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
  const { data: equipamentos } = useEquipamentos();
  const { data: loja, isPending } = useLoja();
  const [vendendo, setVendendo] = useState<ItemInventario | null>(null);
  const inventario = ficha.inventario ?? [];
  const doLivro = new Map(equipamentos?.map((item) => [item.chave, item]));
  const ofertas = new Map(loja?.ofertas.map((oferta) => [oferta.chave, oferta]));
  const secaoDe = (item: ItemInventario) => ofertas.get(item.chave ?? '')?.departamento ?? 'Outros';
  const secoes = [...(loja?.departamentos ?? []), 'Outros'].filter((nome) =>
    inventario.some((item) => secaoDe(item) === nome),
  );
  const sintonizados = inventario.filter(({ sintonizado }) => sintonizado).length;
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
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm text-suave">Total: {formatPreco(totalEmCobre(ficha.moedas))}</p>
          <Link
            to={`/personagens/${personagem.id}/loja`}
            className="inline-flex min-h-10 items-center gap-2 rounded-md bg-destaque px-4 text-sm font-medium text-sobre-destaque hover:opacity-90 print:hidden"
          >
            <Store aria-hidden className="size-4" /> Abrir a loja
          </Link>
        </div>
      </Panel>
      <Panel title="Itens">
        <p className={`mb-3 text-sm ${cheio ? 'text-perigo' : 'text-suave'}`}>
          Peso: {formatNumber(calculo.peso)} kg de {formatNumber(calculo.capacidade_carga)} kg
          {cheio && '. Acima da capacidade de carga.'}
          {sintonizados > 0 && ` · ${plural(sintonizados, 'item sintonizado', 'itens sintonizados')}`}
        </p>
        {inventario.length === 0 && <p className="text-suave">O inventário está vazio.</p>}
        {isPending && inventario.length > 0 && <Loading />}
        {!isPending && secoes.map((secao) => (
          <section key={secao} aria-label={secao} className="mb-4">
            <h3 className="border-b border-borda pb-1 text-sm font-semibold text-destaque">{secao}</h3>
            <ul className="divide-y divide-borda">
              {inventario
                .filter((item) => secaoDe(item) === secao)
                .map((item) => (
                  <Linha
                    key={item.id}
                    item={item}
                    oferta={ofertas.get(item.chave ?? '')}
                    dados={doLivro.get(item.chave ?? '') ?? doLivro.get(item.base ?? '')}
                    onSell={() => setVendendo(item)}
                  />
                ))}
            </ul>
          </section>
        ))}
        <AdicionarItem />
      </Panel>
      <Dialog title={`Vender ${vendendo?.nome ?? ''}`} open={vendendo !== null} onClose={() => setVendendo(null)}>
        {vendendo && (
          <Venda item={vendendo} oferta={ofertas.get(vendendo.chave ?? '')} onClose={() => setVendendo(null)} />
        )}
      </Dialog>
    </div>
  );
}

function Linha({
  item,
  oferta,
  dados,
  onSell,
}: {
  item: ItemInventario;
  oferta: Oferta | undefined;
  dados: EquipamentoLista | undefined;
  onSell: () => void;
}) {
  const { personagem, ficha: mudar } = useFicha();
  const [anotando, setAnotando] = useState(false);
  const inventario = personagem.ficha.inventario ?? [];
  const trocar = (mudancas: Partial<ItemInventario>) =>
    mudar({ inventario: inventario.map((outro) => (outro.id === item.id ? { ...outro, ...mudancas } : outro)) });
  const icone =
    'inline-flex size-9 items-center justify-center rounded-md text-suave hover:text-destaque print:hidden';
  return (
    <li className="py-2">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
        <NumberInput
          aria-label={`Quantidade de ${item.nome}`}
          className="w-16"
          max={100_000}
          value={item.quantidade ?? 1}
          onCommit={(quantidade) => trocar({ quantidade })}
        />
        <div className="min-w-40 flex-1">
          <NomeDoLivro nome={item.nome} chave={item.chave} />
          {dados && <p className="text-sm text-suave">{resumoEquipamento(dados)}</p>}
          {oferta?.sintonizacao && !item.sintonizado && <p className="text-sm text-suave">Precisa de sintonização</p>}
        </div>
        {emUso(oferta, dados) && (
          <Marca label="Equipado" nome={`${item.nome} equipado`} valor={item.equipado} onChange={(equipado) => trocar({ equipado })} />
        )}
        {oferta?.sintonizacao && (
          <Marca
            label="Sintonizado"
            nome={`${item.nome} sintonizado`}
            valor={item.sintonizado}
            onChange={(sintonizado) => trocar({ sintonizado })}
          />
        )}
        <span className="flex print:hidden">
          <button
            type="button"
            aria-label={`Anotar em ${item.nome}`}
            title="Anotar"
            aria-expanded={anotando}
            onClick={() => setAnotando(!anotando)}
            className={icone}
          >
            <Pencil aria-hidden className="size-4" />
          </button>
          <button type="button" aria-label={`Vender ${item.nome}`} title="Vender" onClick={onSell} className={icone}>
            <Coins aria-hidden className="size-4" />
          </button>
          <button
            type="button"
            aria-label={`Remover ${item.nome}`}
            title="Remover"
            onClick={() => mudar({ inventario: inventario.filter(({ id }) => id !== item.id) })}
            className={icone}
          >
            <Trash2 aria-hidden className="size-4" />
          </button>
        </span>
      </div>
      {anotando ? (
        <input
          autoFocus
          aria-label={`Anotação de ${item.nome}`}
          maxLength={200}
          defaultValue={item.notas ?? ''}
          onBlur={(event) => {
            setAnotando(false);
            if (event.target.value.trim() !== (item.notas ?? '')) trocar({ notas: event.target.value.trim() });
          }}
          onKeyDown={(event) => event.key === 'Enter' && event.currentTarget.blur()}
          className="mt-2 min-h-10 w-full rounded-md border border-borda bg-fundo px-3 text-sm"
        />
      ) : (
        item.notas && <p className="mt-1 text-sm italic">{item.notas}</p>
      )}
    </li>
  );
}

const Marca = ({
  label,
  nome,
  valor,
  onChange,
}: {
  label: string;
  nome: string;
  valor: boolean | undefined;
  onChange: (valor: boolean) => void;
}) => (
  <label className="flex items-center gap-2 text-sm">
    <input
      type="checkbox"
      aria-label={nome}
      checked={valor ?? false}
      onChange={(event) => onChange(event.target.checked)}
      className="size-4 accent-destaque"
    />
    {label}
  </label>
);

function Venda({ item, oferta, onClose }: { item: ItemInventario; oferta: Oferta | undefined; onClose: () => void }) {
  const { alterarEEsperar, gravando } = useFicha();
  const [quantidade, setQuantidade] = useState(1);
  const [combinado, setCombinado] = useState<number | null>(null);
  const [erro, setErro] = useState<Error | null>(null);
  const sugerido = valorDeVenda(oferta, item, quantidade);
  const valor = combinado ?? sugerido ?? 0;
  const vender = () =>
    alterarEEsperar({ acao: 'vender', item_id: item.id, quantidade, valor_pc: valor }).then(onClose, (error: Error) =>
      setErro(error),
    );
  return (
    <div className="space-y-4">
      <p className="text-sm text-suave">
        {sugerido === null
          ? 'O livro não dá preço para este item. Escreva quanto o personagem recebeu.'
          : 'Equipamento é vendido por metade do preço (p. 213). Troque o valor se o mestre combinou outro.'}
      </p>
      <label className="flex items-center gap-2 text-sm">
        Quantidade
        <NumberInput className="w-20" min={1} max={item.quantidade ?? 1} value={quantidade} onCommit={setQuantidade} />
        <span className="text-suave">de {item.quantidade}</span>
      </label>
      <div className="flex items-center gap-2 text-sm">
        Valor recebido
        <Preco key={combinado === null ? quantidade : 'combinado'} label="Valor recebido" cobre={valor} onChange={setCombinado} />
      </div>
      {erro && <ErrorMessage error={erro} />}
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancelar</Button>
        <Button variant="principal" disabled={gravando || !item.quantidade} onClick={vender}>
          Vender por {formatPreco(valor)}
        </Button>
      </div>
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
      base: null,
      variante: '',
      sintonizado: false,
    };
    ficha({ inventario: [...(personagem.ficha.inventario ?? []), item] });
    setNome('');
  };
  return (
    <form onSubmit={submit} className="mt-4 flex gap-2 border-t border-borda pt-4 print:hidden">
      <input
        aria-label="Novo item"
        placeholder="Outro item, escrito à mão"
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
