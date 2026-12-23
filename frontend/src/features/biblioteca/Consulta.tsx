import { ArrowLeft, ExternalLink, Search, X } from 'lucide-react';
import { createContext, use, useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react';
import { Link } from 'react-router-dom';

import { Button, ErrorMessage, Loading } from '@/components/ui';
import type { ResultadoBusca } from '@/types';
import { Blocos } from './Blocos';
import { Citation, Pagination, SituationBadge } from './partes';
import { RegrasDaCasa } from './RegrasDaCasa';
import { useBusca, useRegistro, useSecao } from './queries';
import { categoryLabel } from './rotulos';

type Alvo = { tipo: 'registro' | 'secao'; id: string };
type Tela = Alvo | { tipo: 'busca' };

interface Consulta {
  /** Abre um registro do livro por cima da página atual. */
  abrir: (chave: string) => void;
  buscar: () => void;
}

const Contexto = createContext<Consulta>({ abrir: () => {}, buscar: () => {} });

export const useConsulta = () => use(Contexto);

/** Biblioteca em um painel lateral, para ler uma regra sem sair da ficha. */
export function ConsultaProvider({ children }: { children: ReactNode }) {
  const [telas, setTelas] = useState<Tela[]>([]);
  const [q, setQ] = useState('');
  const abrir = (chave: string) => setTelas((atual) => [...atual, { tipo: 'registro', id: chave }]);
  const buscar = () => setTelas((atual) => (atual.length ? atual : [{ tipo: 'busca' }]));

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        buscar();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  return (
    <Contexto value={{ abrir, buscar }}>
      {children}
      <Painel
        tela={telas.at(-1)}
        podeVoltar={telas.length > 1}
        q={q}
        onSearch={setQ}
        onOpen={(alvo) => setTelas([...telas, alvo])}
        onBack={() => setTelas(telas.slice(0, -1))}
        onClose={() => setTelas([])}
      />
    </Contexto>
  );
}

function Painel({
  tela,
  podeVoltar,
  q,
  onSearch,
  onOpen,
  onBack,
  onClose,
}: {
  tela: Tela | undefined;
  podeVoltar: boolean;
  q: string;
  onSearch: (q: string) => void;
  onOpen: (alvo: Alvo) => void;
  onBack: () => void;
  onClose: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const open = tela !== undefined;
  useEffect(() => {
    if (open) {
      ref.current?.showModal();
      // O navegador põe o foco no primeiro botão; na busca, o que interessa é o campo.
      ref.current?.querySelector<HTMLElement>('input[type=search]')?.focus();
    } else ref.current?.close();
  }, [open]);

  return (
    <dialog
      ref={ref}
      aria-label="Consultar regras"
      onClose={onClose}
      onClick={(event) => event.target === ref.current && onClose()}
      className="m-0 ml-auto h-dvh max-h-none w-[min(42rem,100vw)] max-w-none border-l border-borda bg-painel p-0 text-texto backdrop:bg-black/50"
    >
      {tela && (
        <div className="flex h-full flex-col">
          <div className="flex items-center gap-2 border-b border-borda p-3">
            {podeVoltar && (
              <Button aria-label="Voltar" onClick={onBack}>
                <ArrowLeft aria-hidden className="size-4" />
              </Button>
            )}
            <p className="flex-1 font-titulo text-lg">Consultar regras</p>
            <Button aria-label="Fechar consulta" onClick={onClose}>
              <X aria-hidden className="size-4" />
            </Button>
          </div>
          <div key={tela.tipo === 'busca' ? 'busca' : tela.id} className="flex-1 space-y-4 overflow-y-auto p-5">
            {tela.tipo === 'busca' && <Busca q={q} onSearch={onSearch} onOpen={onOpen} />}
            {tela.tipo === 'registro' && <RegistroView chave={tela.id} onOpen={onOpen} onClose={onClose} />}
            {tela.tipo === 'secao' && <SecaoView id={tela.id} onOpen={onOpen} onClose={onClose} />}
          </div>
        </div>
      )}
    </dialog>
  );
}

function Busca({ q, onSearch, onOpen }: { q: string; onSearch: (q: string) => void; onOpen: (alvo: Alvo) => void }) {
  const [text, setText] = useState(q);
  const [inicio, setInicio] = useState(0);
  const { data, error, isFetching, refetch } = useBusca({ q, inicio });
  const submit = (event: FormEvent) => {
    event.preventDefault();
    setInicio(0);
    onSearch(text.trim());
  };
  return (
    <>
      <form role="search" onSubmit={submit} className="flex gap-2">
        <input
          type="search"
          autoFocus
          aria-label="Buscar nos livros"
          placeholder="Exemplo: agarrar, concentração, bola de fogo"
          maxLength={200}
          value={text}
          onChange={(event) => setText(event.target.value)}
          className="min-h-10 min-w-0 flex-1 rounded-md border border-borda bg-painel px-3 py-2"
        />
        <Button type="submit" variant="principal">
          <Search aria-hidden className="size-4" /> Buscar
        </Button>
      </form>
      {error && <ErrorMessage error={error} onRetry={refetch} />}
      {q && !data && isFetching && <Loading />}
      {q && data && (
        <>
          <p role="status" className="text-sm text-suave">
            {data.total === 0 ? `Nada encontrado para “${q}”.` : `${data.total.toLocaleString('pt-BR')} resultados.`}
          </p>
          <ul className="space-y-2">
            {data.resultados.map((item) => (
              <li key={`${item.tipo}:${item.referencia_id}`}>
                <ResultButton item={item} onOpen={onOpen} />
              </li>
            ))}
          </ul>
          <Pagination total={data.total} start={inicio} size={20} onChange={setInicio} />
        </>
      )}
    </>
  );
}

function ResultButton({ item, onOpen }: { item: ResultadoBusca; onOpen: (alvo: Alvo) => void }) {
  return (
    <button
      type="button"
      onClick={() => onOpen({ tipo: item.tipo, id: item.referencia_id })}
      className="block w-full rounded-md border border-borda p-3 text-left hover:border-destaque"
    >
      <span className="flex flex-wrap items-baseline justify-between gap-x-3">
        <strong className="break-words">{item.titulo}</strong>
        <Citation referencia={item.referencia} />
      </span>
      <span className="block text-sm text-suave">{categoryLabel(item.categoria)}</span>
      <span className="mt-1 line-clamp-2 text-sm">{item.trecho.map((part) => part.texto).join('')}</span>
    </button>
  );
}

type LeituraProps = { onOpen: (alvo: Alvo) => void; onClose: () => void };

function RegistroView({ chave, onOpen, onClose }: { chave: string } & LeituraProps) {
  const { data, error, isPending, refetch } = useRegistro(chave);
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  return (
    <article className="space-y-4">
      <header>
        <h2 className="text-2xl break-words">{data.nome}</h2>
        <p className="mt-1 flex flex-wrap items-center gap-2 text-sm text-suave">
          {categoryLabel(data.categoria)} · <Citation referencia={data.referencia} />
          <SituationBadge situacao={data.situacao} />
        </p>
      </header>
      <RegrasDaCasa registro={data} onAbrir={onClose} />
      <Blocos blocos={data.blocos} />
      {data.grupo && (
        <p>
          <button
            type="button"
            onClick={() => onOpen({ tipo: 'secao', id: String(data.grupo?.id) })}
            className="text-left text-destaque underline"
          >
            Texto do livro sobre {data.grupo.titulo}
          </button>{' '}
          <span className="text-sm text-suave">p. {data.grupo.pagina}</span>
        </p>
      )}
      {data.secao_id && !data.grupo && <Subsecoes id={String(data.secao_id)} onOpen={onOpen} />}
      <OpenPage to={`/regras/registros/${encodeURIComponent(chave)}`} onClose={onClose} />
    </article>
  );
}

function SecaoView({ id, onOpen, onClose }: { id: string } & LeituraProps) {
  const { data, error, isPending, refetch } = useSecao(id);
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  return (
    <article className="space-y-4">
      <header>
        <h2 className="text-2xl break-words">{data.titulo}</h2>
        <Citation referencia={data.referencia} />
      </header>
      <Blocos blocos={data.blocos} />
      <Subsecoes id={id} onOpen={onOpen} />
      <OpenPage to={`/regras/secoes/${id}`} onClose={onClose} />
    </article>
  );
}

/** Classes, espécies e regras longas continuam em seções menores. */
function Subsecoes({ id, onOpen }: { id: string; onOpen: (alvo: Alvo) => void }) {
  const { data } = useSecao(id);
  if (!data?.filhas.length) return null;
  return (
    <nav aria-label="Nesta seção">
      <h3 className="mb-2 font-semibold">Nesta seção</h3>
      <ul className="space-y-1">
        {data.filhas.map((filha) => (
          <li key={filha.id}>
            <button
              type="button"
              onClick={() => onOpen({ tipo: 'secao', id: String(filha.id) })}
              className="text-left text-destaque underline"
            >
              {filha.titulo}
            </button>{' '}
            <span className="text-sm text-suave">p. {filha.pagina}</span>
          </li>
        ))}
      </ul>
    </nav>
  );
}

const OpenPage = ({ to, onClose }: { to: string; onClose: () => void }) => (
  <p>
    <Link to={to} onClick={onClose} className="inline-flex items-center gap-1 text-destaque underline">
      <ExternalLink aria-hidden className="size-4" /> Abrir na Biblioteca
    </Link>
  </p>
);
