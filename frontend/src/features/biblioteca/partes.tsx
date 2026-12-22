import { ChevronLeft, ChevronRight } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';

import { Button, Panel } from '@/components/ui';
import type { Referencia, RegistroDetalhe } from '@/types';
import { SITUACOES } from './rotulos';

/** Livro e página impressa, sempre junto do conteúdo. */
export const Citation = ({ referencia }: { referencia: Referencia }) => (
  <span className="text-sm text-suave">
    {referencia.livro_titulo}, p. {referencia.pagina}
  </span>
);

const COLORS: Record<RegistroDetalhe['situacao'], string> = {
  extraido: 'border-borda text-suave',
  consistente: 'border-borda text-texto',
  validado: 'border-destaque text-destaque',
  rejeitado: 'border-perigo text-perigo',
};

export const SituationBadge = ({ situacao }: { situacao: RegistroDetalhe['situacao'] }) => (
  <span
    title={SITUACOES[situacao].help}
    className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-medium ${COLORS[situacao]}`}
  >
    {SITUACOES[situacao].label}
  </span>
);

export function Breadcrumb({ caminho }: { caminho: string[] }) {
  return (
    <p className="mb-2 text-sm text-suave">
      <Link to="/regras" className="underline">
        Biblioteca
      </Link>
      {caminho.map((titulo, index) => (
        <span key={index}> › {titulo}</span>
      ))}
    </p>
  );
}

export function Pagination({
  total,
  start,
  size,
  onChange,
}: {
  total: number;
  start: number;
  size: number;
  onChange: (start: number) => void;
}) {
  if (total <= size) return null;
  return (
    <nav aria-label="Páginas de resultados" className="mt-4 flex items-center justify-between gap-3">
      <Button disabled={start === 0} onClick={() => onChange(Math.max(0, start - size))}>
        <ChevronLeft aria-hidden className="size-4" /> Anterior
      </Button>
      <p className="text-sm text-suave">
        {start + 1} a {Math.min(start + size, total)} de {total.toLocaleString('pt-BR')}
      </p>
      <Button disabled={start + size >= total} onClick={() => onChange(start + size)}>
        Próxima <ChevronRight aria-hidden className="size-4" />
      </Button>
    </nav>
  );
}

/** Imagem da página do livro, para comparar com o texto extraído. */
export function BookPage({ referencia, open: initial = false }: { referencia: Referencia; open?: boolean }) {
  const [open, setOpen] = useState(initial);
  const [page, setPage] = useState(referencia.pagina);
  const [failed, setFailed] = useState(false);
  const go = (next: number) => {
    setFailed(false);
    setPage(next);
  };
  if (!open) return <Button onClick={() => setOpen(true)}>Ver a página {referencia.pagina} do livro</Button>;
  return (
    <Panel>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <Button aria-label="Página anterior" onClick={() => go(page - 1)}>
          <ChevronLeft aria-hidden className="size-4" />
        </Button>
        <p>
          {referencia.livro_titulo}, p. {page}
        </p>
        <Button aria-label="Próxima página" onClick={() => go(page + 1)}>
          <ChevronRight aria-hidden className="size-4" />
        </Button>
      </div>
      {failed ? (
        <p role="alert" className="py-8 text-center text-suave">
          Não há imagem para esta página.
        </p>
      ) : (
        <img
          src={`/api/biblioteca/livros/${referencia.livro}/paginas/${page}`}
          alt={`Página ${page} do ${referencia.livro_titulo}`}
          className="mx-auto w-full max-w-3xl rounded"
          onError={() => setFailed(true)}
        />
      )}
    </Panel>
  );
}
