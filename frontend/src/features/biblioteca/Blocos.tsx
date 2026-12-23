import type { ReactNode } from 'react';

import type { Bloco } from '@/types';

const MARKS = /(?<!\\)(\*{1,3})(?=\S)((?:\\\*|[^*])+?)\1/g;

/** Negrito e itálico do texto extraído. Nada é interpretado como HTML. */
export function RichText({ text }: { text: string }) {
  const parts: ReactNode[] = [];
  let end = 0;
  for (const match of text.matchAll(MARKS)) {
    parts.push(clean(text.slice(end, match.index)));
    const [whole, marks = '', content = ''] = match;
    const inner = marks.length === 2 ? clean(content) : <em>{clean(content)}</em>;
    parts.push(<span key={match.index}>{marks.length >= 2 ? <strong>{inner}</strong> : inner}</span>);
    end = match.index + whole.length;
  }
  parts.push(clean(text.slice(end)));
  return <>{parts}</>;
}

export const clean = (text: string) => text.replaceAll('\\*', '*');

export function Blocos({ blocos }: { blocos: Bloco[] }) {
  return (
    <div className="space-y-3 leading-relaxed">
      {blocos.map((bloco, index) => (
        <BlocoView key={index} bloco={bloco} />
      ))}
    </div>
  );
}

function BlocoView({ bloco }: { bloco: Bloco }) {
  switch (bloco.tipo) {
    case 'titulo':
      return <h3 className="pt-2 text-lg font-semibold text-destaque">{bloco.texto}</h3>;
    case 'item':
      return (
        <p className="relative pl-5 before:absolute before:left-1 before:content-['•']">
          <RichText text={bloco.texto} />
        </p>
      );
    case 'paragrafo':
      return (
        <p className="max-w-prose">
          <RichText text={bloco.texto} />
        </p>
      );
    case 'tabela':
      return <TabelaView tabela={bloco} />;
    case 'quadro':
      return (
        <aside className="rounded-md border border-borda bg-fundo p-4">
          {bloco.titulo && <h3 className="mb-2 font-semibold">{bloco.titulo}</h3>}
          <Blocos blocos={bloco.blocos} />
        </aside>
      );
  }
}

function TabelaView({ tabela }: { tabela: Extract<Bloco, { tipo: 'tabela' }> }) {
  const hasHeader = tabela.colunas.some(Boolean);
  return (
    <div className="overflow-x-auto" tabIndex={0} role="group" aria-label={tabela.titulo || 'Tabela'}>
      <table className="w-full border-collapse text-sm">
        {tabela.titulo && <caption className="pb-2 text-left font-semibold">{tabela.titulo}</caption>}
        {hasHeader && (
          <thead>
            <tr>
              {tabela.colunas.map((coluna, index) => (
                <th key={index} scope="col" className="border-b border-borda px-2 py-1.5 text-left align-bottom">
                  {coluna}
                </th>
              ))}
            </tr>
          </thead>
        )}
        <tbody>
          {tabela.linhas.map((linha, row) => (
            <tr key={row} className="even:bg-fundo">
              {linha.map((celula, column) => (
                <td key={column} className="px-2 py-1.5 align-top">
                  <RichText text={celula} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
