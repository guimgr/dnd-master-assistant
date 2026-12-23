import { Search } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router-dom';

import { Button, ErrorMessage, Loading, PageHeader, Panel } from '@/components/ui';
import type { Biblioteca, ResultadoBusca } from '@/types';
import { Citation, Pagination, SituationBadge } from './partes';
import { useBiblioteca, useBusca } from './queries';
import { CATEGORIAS, categoryLabel } from './rotulos';

const PAGE_SIZE = 20;

export function BibliotecaPage() {
  const { data, error, isPending, refetch } = useBiblioteca();
  const [params, setParams] = useSearchParams();
  const q = params.get('q') ?? '';
  const categoria = params.get('categoria') ?? '';

  return (
    <>
      <PageHeader title="Biblioteca de regras" />
      {isPending && <Loading />}
      {error && <ErrorMessage error={error} onRetry={refetch} />}
      {data?.livros.length === 0 && <HowToImport pasta={data.pasta_livros} />}
      {data && data.livros.length > 0 && (
        <div className="space-y-6">
          <SearchForm
            key={q}
            q={q}
            categoria={categoria}
            onSearch={(next) => setParams(next.categoria ? next : { q: next.q })}
          />
          {q ? (
            <Results
              q={q}
              categoria={categoria}
              start={Number(params.get('inicio')) || 0}
              onPage={(inicio) => {
                setParams({ q, ...(categoria && { categoria }), ...(inicio && { inicio: String(inicio) }) });
                window.scrollTo(0, 0);
              }}
            />
          ) : (
            <Browse biblioteca={data} />
          )}
        </div>
      )}
    </>
  );
}

function HowToImport({ pasta }: { pasta: string }) {
  return (
    <Panel title="Importe seus livros">
      <p className="mb-3">A busca usa os seus próprios PDFs. Nada sai deste computador.</p>
      <ol className="list-decimal space-y-2 pl-5">
        <li>
          Copie os PDFs do Livro do Jogador, do Livro do Mestre e do Livro dos Monstros para a pasta{' '}
          <code className="break-all">{pasta}</code>, com os arquivos <strong>dmg.json.gz</strong> e{' '}
          <strong>mm.json.gz</strong>
        </li>
        <li>
          No menu Iniciar, abra <strong>Importar livros</strong>. Sem o instalador, dê dois cliques em{' '}
          <strong>importar_livros.bat</strong>, na pasta do aplicativo.
        </li>
        <li>Quando terminar, recarregue esta página.</li>
      </ol>
    </Panel>
  );
}

function SearchForm({
  q,
  categoria,
  onSearch,
}: {
  q: string;
  categoria: string;
  onSearch: (search: { q: string; categoria: string }) => void;
}) {
  const [text, setText] = useState(q);
  const submit = (event: FormEvent) => {
    event.preventDefault();
    onSearch({ q: text.trim(), categoria });
  };
  return (
    <form role="search" onSubmit={submit} className="flex flex-wrap gap-2">
      <input
        type="search"
        aria-label="Buscar nas regras"
        placeholder="Exemplo: ataque de oportunidade"
        maxLength={200}
        value={text}
        onChange={(event) => setText(event.target.value)}
        className="min-h-10 min-w-0 flex-1 basis-64 rounded-md border border-borda bg-painel px-3 py-2"
      />
      <select
        aria-label="Categoria"
        value={categoria}
        onChange={(event) => onSearch({ q: text.trim(), categoria: event.target.value })}
        className="min-h-10 rounded-md border border-borda bg-painel px-3 py-2"
      >
        <option value="">Tudo</option>
        {Object.entries(CATEGORIAS).map(([value, [, plural]]) => (
          <option key={value} value={value}>
            {plural}
          </option>
        ))}
      </select>
      <Button type="submit" variant="principal">
        <Search aria-hidden className="size-4" /> Buscar
      </Button>
    </form>
  );
}

function Results({
  q,
  categoria,
  start,
  onPage,
}: {
  q: string;
  categoria: string;
  start: number;
  onPage: (start: number) => void;
}) {
  const { data, error, isPending, refetch } = useBusca({ q, categoria, inicio: start });
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  return (
    <section aria-label="Resultados">
      <p role="status" className="mb-3 text-sm text-suave">
        {data.total === 0 && `Nada encontrado para “${q}” nos livros importados.`}
        {data.total === 1 && '1 resultado.'}
        {data.total > 1 && `${data.total.toLocaleString('pt-BR')} resultados.`}
        {data.aproximada && ' Nenhum texto tem todas as palavras; estes têm parte delas.'}
      </p>
      <ul className="space-y-3">
        {data.resultados.map((result) => (
          <Result key={`${result.tipo}:${result.referencia_id}`} result={result} />
        ))}
      </ul>
      <Pagination total={data.total} start={start} size={PAGE_SIZE} onChange={onPage} />
    </section>
  );
}

function Result({ result }: { result: ResultadoBusca }) {
  const path = result.tipo === 'registro' ? 'registros' : 'secoes';
  return (
    <li>
      <Link
        to={`/regras/${path}/${encodeURIComponent(result.referencia_id)}`}
        className="block rounded-lg border border-borda bg-painel p-4 transition hover:border-destaque"
      >
        <div className="flex flex-wrap items-baseline justify-between gap-x-4">
          <h2 className="text-lg break-words">{result.titulo}</h2>
          <Citation referencia={result.referencia} />
        </div>
        <p className="text-sm text-suave">
          {categoryLabel(result.categoria)}
          {result.caminho.length > 0 && ` · ${result.caminho.join(' › ')}`}
        </p>
        <p className="mt-2 line-clamp-3 break-words">
          {result.trecho.map((part, index) =>
            part.destaque ? (
              <mark key={index} className="rounded-sm bg-destaque/20 text-inherit">
                {part.texto}
              </mark>
            ) : (
              part.texto
            ),
          )}
        </p>
        {result.situacao && (
          <p className="mt-2">
            <SituationBadge situacao={result.situacao} />
          </p>
        )}
      </Link>
    </li>
  );
}

function Browse({ biblioteca }: { biblioteca: Biblioteca }) {
  return (
    <>
      {biblioteca.divergencias > 0 && (
        <Panel title="Divergências para revisar">
          <p className="mb-3">
            {biblioteca.divergencias} registros têm valores que não batem com outra parte do próprio livro. Compare com a
            página e decida qual vale.
          </p>
          <Link to="/regras/registros?divergentes=1" className="text-destaque underline">
            Revisar divergências
          </Link>
        </Panel>
      )}
      {biblioteca.livros.map((livro) => (
        <Panel key={livro.codigo} title={livro.titulo}>
          {livro.acao && <p className="mb-3 rounded-md border border-perigo p-3 text-sm">Atenção: {livro.acao}</p>}
          <p className="mb-3 text-sm text-suave">
            Edição de {livro.edicao}, tradução {livro.origem_traducao}.{' '}
            <Link to={`/regras/livros/${livro.codigo}`} className="text-destaque underline">
              Abrir o sumário
            </Link>
          </p>
          <ul className="grid gap-2 sm:grid-cols-3">
            {Object.entries(CATEGORIAS).map(([categoria, [, plural]]) => {
              const count = livro.registros[categoria];
              return (
                count && (
                  <li key={categoria}>
                    <Link
                      to={`/regras/registros?livro=${livro.codigo}&categoria=${categoria}`}
                      className="flex min-h-10 items-center justify-between rounded-md border border-borda px-3 py-2 hover:border-destaque"
                    >
                      {plural} <span className="text-sm text-suave">{count}</span>
                    </Link>
                  </li>
                )
              );
            })}
          </ul>
        </Panel>
      ))}
    </>
  );
}
