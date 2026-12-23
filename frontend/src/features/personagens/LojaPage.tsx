import { ShoppingBag } from 'lucide-react';
import { useDeferredValue, useState } from 'react';
import { Link, useParams } from 'react-router-dom';

import { Button, Dialog, ErrorMessage, Field, Loading, NumberInput, PageHeader, Select } from '@/components/ui';
import { resumoEquipamento } from '@/features/biblioteca/EquipamentosPage';
import { Opcoes, unicos, useFiltros } from '@/features/biblioteca/MagiasPage';
import { useEquipamentos, useLoja, useMagias } from '@/features/biblioteca/queries';
import { formatPreco, totalEmCobre } from '@/services/dinheiro';
import { normalize, plural } from '@/services/formato';
import type { Oferta } from '@/types';
import { FichaProvider, useFicha } from './contexto';
import { descreverOferta, menorPreco, PERGAMINHO_DE_MAGIA, precoDoLote, temEscolha } from './ofertas';
import { NomeDoLivro, Pagina } from './partes';
import { Preco } from './Preco';
import { usePersonagem } from './queries';

type Modo = 'livro' | 'outro' | 'gratis';

export function LojaPage() {
  const { id = '' } = useParams();
  const { data, error, isPending, refetch } = usePersonagem(id);
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  return (
    <FichaProvider key={id} personagem={data}>
      <Loja />
    </FichaProvider>
  );
}

function Loja() {
  const { personagem } = useFicha();
  const { data, error, isPending, refetch } = useLoja();
  const [aberta, setAberta] = useState<{ oferta: Oferta; modo: Modo } | null>(null);
  const [aviso, setAviso] = useState('');
  const dinheiro = totalEmCobre(personagem.ficha.moedas);
  return (
    <>
      <PageHeader title="Loja">
        <Link
          to={`/personagens/${personagem.id}?aba=inventario`}
          className="inline-flex min-h-10 items-center rounded-md border border-borda bg-painel px-4 text-sm font-medium hover:border-destaque"
        >
          Voltar ao inventário
        </Link>
      </PageHeader>
      <div className="sticky top-0 z-10 -mx-1 mb-4 flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 rounded-lg border border-borda bg-painel px-4 py-3 shadow-sm">
        <p>
          {personagem.nome} tem <strong>{formatPreco(dinheiro)}</strong>
        </p>
        <p role="status" className="text-sm text-suave">
          {aviso || 'O mestre decide o que a loja tem à venda.'}
        </p>
      </div>
      {isPending && <Loading />}
      {error && <ErrorMessage error={error} onRetry={refetch} />}
      {data && (
        <Prateleiras
          {...data}
          dinheiro={dinheiro}
          onOpen={(oferta, modo) => setAberta({ oferta, modo })}
        />
      )}
      <Dialog title={aberta?.oferta.nome ?? ''} open={aberta !== null} onClose={() => setAberta(null)}>
        {aberta && (
          <Compra
            oferta={aberta.oferta}
            modoInicial={aberta.modo}
            onDone={(texto) => {
              setAviso(texto);
              setAberta(null);
            }}
            onClose={() => setAberta(null)}
          />
        )}
      </Dialog>
    </>
  );
}

function Prateleiras({
  departamentos,
  ofertas,
  dinheiro,
  onOpen,
}: {
  departamentos: string[];
  ofertas: Oferta[];
  dinheiro: number;
  onOpen: (oferta: Oferta, modo: Modo) => void;
}) {
  const { data: equipamentos } = useEquipamentos();
  const { bind, mudar, valor } = useFiltros();
  const texto = useDeferredValue(normalize(valor('q')));
  const doLivro = new Map(equipamentos?.map((item) => [item.chave, item]));
  const secao = valor('secao') || 'Armas';

  const achadas = ofertas.filter(
    (oferta) =>
      !oferta.rejeitado &&
      normalize(oferta.nome).includes(texto) &&
      (!valor('raridade') || oferta.variantes.some(({ raridade }) => raridade === valor('raridade'))) &&
      (!valor('cabe') || (menorPreco(oferta) ?? Infinity) <= dinheiro),
  );
  const daSecao = achadas.filter((oferta) => secao === 'Tudo' || oferta.departamento === secao);
  const visiveis = daSecao.filter((oferta) => !valor('tipo') || oferta.tipo === valor('tipo'));
  const secoes = departamentos.filter((nome) => ofertas.some(({ departamento }) => departamento === nome));
  const raridades = ['Comum', 'Incomum', 'Raro', 'Muito raro', 'Lendário', 'Artefato'].filter((nome) =>
    ofertas.some(({ variantes }) => variantes.some(({ raridade }) => raridade === nome)),
  );
  return (
    <>
      <nav aria-label="Seções da loja" className="mb-4 flex flex-wrap gap-2">
        {[...secoes, 'Tudo'].map((nome) => {
          const quantas = nome === 'Tudo' ? achadas.length : achadas.filter((oferta) => oferta.departamento === nome).length;
          return (
            <button
              key={nome}
              type="button"
              aria-current={secao === nome ? 'true' : undefined}
              onClick={() => mudar({ secao: nome, tipo: '' })}
              className={`min-h-10 rounded-full border px-4 text-sm ${
                secao === nome ? 'border-destaque bg-destaque text-sobre-destaque' : 'border-borda bg-painel hover:border-destaque'
              } ${quantas ? '' : 'border-dashed'}`}
            >
              {nome} <span className="text-xs">{quantas}</span>
            </button>
          );
        })}
      </nav>
      <div className="mb-3 grid gap-3 sm:grid-cols-3">
        <Field label="Nome" type="search" {...bind('q')} />
        <Select label="Tipo" {...bind('tipo')}>
          <Opcoes todas="Todos" valores={unicos(daSecao.map(({ tipo }) => tipo))} />
        </Select>
        {raridades.length > 0 && (
          <Select label="Raridade" {...bind('raridade')}>
            <option value="">Todas</option>
            {raridades.map((nome) => (
              <option key={nome}>{nome}</option>
            ))}
          </Select>
        )}
      </div>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3 text-sm">
        <p role="status" className="text-suave">
          {plural(visiveis.length, 'item', 'itens')}
        </p>
        <label className="flex items-center gap-2">
          <input
            type="checkbox"
            checked={Boolean(valor('cabe'))}
            onChange={(event) => mudar({ cabe: event.target.checked ? '1' : '' })}
            className="size-4 accent-destaque"
          />
          Só o que o dinheiro paga
        </label>
      </div>
      {!secoes.includes('Itens maravilhosos') && (
        <p className="mb-3 text-sm text-suave">Importe o Livro do Mestre para ver itens mágicos e venenos.</p>
      )}
      <ul className="divide-y divide-borda rounded-lg border border-borda bg-painel">
        {visiveis.map((oferta) => {
          const dados = doLivro.get(oferta.chave) ?? (oferta.bases?.length === 1 ? doLivro.get(oferta.bases[0]!.chave) : undefined);
          const preco = menorPreco(oferta);
          return (
            <li key={oferta.chave} className="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3">
              <div className="min-w-48 flex-1">
                <p className="font-medium">
                  <NomeDoLivro nome={oferta.nome} chave={oferta.chave} /> <Pagina referencia={oferta.ref} />
                </p>
                <p className="text-sm text-suave">{descreverOferta(oferta)}</p>
                {dados && <p className="text-sm">{resumoEquipamento(dados)}</p>}
              </div>
              <p className="text-right text-sm">
                {preco === null ? (
                  <span className="text-suave">Sem preço no livro</span>
                ) : (
                  <>
                    {temEscolha(oferta) && 'a partir de '}
                    <strong className={preco > dinheiro ? 'font-medium text-suave' : ''}>{formatPreco(preco)}</strong>
                  </>
                )}
                {oferta.variantes.length === 1 && oferta.variantes[0]!.peso && (
                  <span className="block text-suave">{oferta.variantes[0]!.peso}</span>
                )}
              </p>
              <div className="flex gap-2">
                <Button aria-label={`Comprar ${oferta.nome}`} onClick={() => onOpen(oferta, preco === null ? 'outro' : 'livro')}>
                  <ShoppingBag aria-hidden className="size-4" /> Comprar
                </Button>
                <Button aria-label={`Pegar ${oferta.nome} de graça`} onClick={() => onOpen(oferta, 'gratis')}>
                  De graça
                </Button>
              </div>
            </li>
          );
        })}
      </ul>
    </>
  );
}

function Compra({
  oferta,
  modoInicial,
  onDone,
  onClose,
}: {
  oferta: Oferta;
  modoInicial: Modo;
  onDone: (aviso: string) => void;
  onClose: () => void;
}) {
  const { personagem, alterarEEsperar, gravando } = useFicha();
  const [variante, setVariante] = useState(oferta.variantes[0]!.nome);
  const [base, setBase] = useState('');
  const [lotes, setLotes] = useState(1);
  const [modo, setModo] = useState(modoInicial);
  const [outro, setOutro] = useState(0);
  const [erro, setErro] = useState<Error | null>(null);
  const pergaminho = oferta.chave === PERGAMINHO_DE_MAGIA;
  const bases = oferta.bases ?? [];
  const faltaBase = bases.length > 1 && !base;

  const unidade = faltaBase ? null : precoDoLote(oferta, variante, base);
  const semPreco = oferta.variantes.every(({ preco_pc }) => preco_pc === null);
  const doLivro = unidade === null ? null : unidade * lotes;
  const custo = modo === 'gratis' ? 0 : modo === 'outro' ? outro : doLivro;
  const dinheiro = totalEmCobre(personagem.ficha.moedas);
  const falta = custo !== null && custo > dinheiro;

  const confirmar = async () => {
    const antes = new Map(personagem.ficha.inventario?.map(({ id, quantidade }) => [id, quantidade]));
    try {
      const { ficha } = await alterarEEsperar({
        acao: 'comprar',
        chave: oferta.chave,
        variante,
        base: base || null,
        lotes,
        preco_pc: modo === 'livro' ? null : custo,
      });
      const novo = ficha.inventario?.find(({ id, quantidade }) => antes.get(id) !== quantidade);
      const nome = novo?.nome ?? oferta.nome;
      onDone(custo ? `${nome}: comprado por ${formatPreco(custo)}.` : `${nome}: adicionado de graça.`);
    } catch (error) {
      setErro(error as Error);
    }
  };

  return (
    <form
      className="space-y-4"
      onSubmit={(event) => {
        event.preventDefault();
        void confirmar();
      }}
    >
      <p className="text-sm text-suave">
        {descreverOferta(oferta)} <Pagina referencia={oferta.ref} />
      </p>
      {oferta.variantes.length > 1 && (
        <Select
          label={pergaminho ? 'Círculo da magia' : 'Versão'}
          value={variante}
          onChange={(event) => {
            setVariante(event.target.value);
            if (pergaminho) setBase('');
          }}
        >
          {oferta.variantes.map((item) => (
            <option key={item.nome} value={item.nome}>
              {item.nome}
              {item.raridade && ` (${item.raridade.toLowerCase()})`}
              {item.preco_pc !== null && `, ${formatPreco(item.preco_pc!)}`}
            </option>
          ))}
        </Select>
      )}
      {bases.length > 1 && (
        <Select label="Feito em" required value={base} onChange={(event) => setBase(event.target.value)}>
          <option value="">Escolha o tipo</option>
          {bases.map((item) => (
            <option key={item.chave} value={item.chave}>
              {item.nome}
              {item.preco_pc > 0 && `, mais ${formatPreco(item.preco_pc)}`}
            </option>
          ))}
        </Select>
      )}
      {pergaminho && <MagiaDoPergaminho circulo={variante} valor={base} onChange={setBase} />}
      <label className="flex items-center gap-2 text-sm">
        Quantidade
        <NumberInput className="w-20" min={1} max={1000} value={lotes} onCommit={setLotes} />
        {oferta.lote > 1 && <span className="text-suave">vem com {oferta.lote * lotes} unidades</span>}
      </label>
      <fieldset className="space-y-2">
        <legend className="mb-1 text-sm font-medium">Quanto pagar</legend>
        {(
          [
            ['livro', doLivro === null ? 'Preço do livro' : `Preço do livro: ${formatPreco(doLivro)}`],
            ['outro', 'Outro preço'],
            ['gratis', 'De graça'],
          ] as const
        ).map(([id, rotulo]) =>
          id === 'livro' && semPreco ? null : (
            <div key={id} className="flex min-h-10 flex-wrap items-center gap-3">
              <label className="flex items-center gap-2">
                <input
                  type="radio"
                  name="modo"
                  checked={modo === id}
                  onChange={() => setModo(id)}
                  className="size-4 accent-destaque"
                />
                {rotulo}
              </label>
              {id === 'outro' && modo === 'outro' && <Preco label="Preço total" cobre={outro} onChange={setOutro} />}
            </div>
          ),
        )}
      </fieldset>
      {falta && (
        <p role="alert" className="text-sm text-perigo">
          Faltam {formatPreco(custo - dinheiro)}. O personagem tem {formatPreco(dinheiro)}.
        </p>
      )}
      {erro && <ErrorMessage error={erro} />}
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancelar</Button>
        <Button type="submit" variant="principal" disabled={gravando || falta || faltaBase || custo === null}>
          {custo ? `Comprar por ${formatPreco(custo)}` : modo === 'gratis' ? 'Adicionar de graça' : 'Comprar'}
        </Button>
      </div>
    </form>
  );
}

function MagiaDoPergaminho({
  circulo,
  valor,
  onChange,
}: {
  circulo: string;
  valor: string;
  onChange: (chave: string) => void;
}) {
  const { data } = useMagias();
  const numero = Number.parseInt(circulo) || 0;
  return (
    <Select label="Magia escrita" value={valor} onChange={(event) => onChange(event.target.value)}>
      <option value="">Decidir depois</option>
      {data
        ?.filter((magia) => magia.circulo === numero)
        .map((magia) => (
          <option key={magia.chave} value={magia.chave}>
            {magia.nome}
          </option>
        ))}
    </Select>
  );
}
