import { Info } from 'lucide-react';
import { useId, type ReactNode } from 'react';

import { RichText } from '@/features/biblioteca/Blocos';
import { useConsulta } from '@/features/biblioteca/Consulta';
import { formatNumber, formatSigned } from '@/services/formato';
import type { Ref, Resultado } from '@/types';

const LIVROS: Record<string, string> = { phb: 'Livro do Jogador', dmg: 'Livro do Mestre', mm: 'Livro dos Monstros' };

export const Pagina = ({ referencia }: { referencia: Ref }) => (
  <span className="text-sm whitespace-nowrap text-suave" title={LIVROS[referencia.livro]}>
    p. {referencia.pagina}
  </span>
);

/** Número da ficha. Ao abrir, mostra de onde vem cada parte. */
export function Numero({
  label,
  resultado,
  sinal = false,
  sufixo = '',
  className = '',
  children,
}: {
  label: string;
  resultado: Resultado;
  sinal?: boolean;
  sufixo?: string;
  className?: string;
  children?: ReactNode;
}) {
  const id = useId();
  const show = (value: number) => (sinal ? formatSigned(value) : formatNumber(value));
  const text = `${show(resultado.valor)}${sufixo}`;
  return (
    <>
      <button
        type="button"
        popoverTarget={id}
        aria-label={`${label}: ${text}. Ver a conta`}
        className={`rounded px-1 underline decoration-borda decoration-dotted underline-offset-4 hover:decoration-destaque ${className}`}
      >
        {children ?? text}
      </button>
      <div
        id={id}
        popover="auto"
        className="m-auto w-[min(22rem,calc(100vw-2rem))] rounded-lg border border-borda bg-painel p-4 text-left text-base text-texto shadow-lg"
      >
        <p className="mb-2 font-semibold">
          {label}: {text}
        </p>
        <table className="w-full text-sm">
          <tbody>
            {resultado.parcelas.map((parcela, index) => (
              <tr key={index} className="border-t border-borda">
                <td className="py-1.5 pr-2">{parcela.nome}</td>
                <td className="py-1.5 pr-2 text-right font-medium">
                  {index === 0 && !sinal ? formatNumber(parcela.valor) : formatSigned(parcela.valor)}
                </td>
                <td className="w-14 py-1.5 text-right">{parcela.ref && <Pagina referencia={parcela.ref} />}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

/** Nome que abre o registro do livro. Sem chave, é só texto. */
export function NomeDoLivro({ nome, chave }: { nome: string; chave: string | null | undefined }) {
  const { abrir } = useConsulta();
  if (!chave) return <span>{nome}</span>;
  return (
    <button type="button" onClick={() => abrir(chave)} className="text-left underline decoration-borda underline-offset-4 hover:decoration-destaque">
      {nome}
    </button>
  );
}

export function LerNoLivro({ nome, chave }: { nome: string; chave: string }) {
  const { abrir } = useConsulta();
  return (
    <button
      type="button"
      aria-label={`Ler ${nome} no livro`}
      title="Ler no livro"
      onClick={() => abrir(chave)}
      className="inline-flex size-9 shrink-0 items-center justify-center rounded-md text-suave hover:bg-borda/40 hover:text-destaque"
    >
      <Info aria-hidden className="size-4" />
    </button>
  );
}

/** Texto corrido do livro, em que as tabelas vêm como "a | b". */
export function TextoLivro({ texto }: { texto: string }) {
  return (
    <div className="space-y-2 text-sm leading-relaxed">
      {texto.split(/\n{2,}/).map((trecho, index) => {
        const linhas = trecho.split('\n');
        const tabela = linhas.filter((linha) => linha.includes(' | '));
        const titulo = linhas.filter((linha) => !linha.includes(' | ')).join(' ');
        return (
          <div key={index}>
            {titulo && (
              <p className="max-w-prose">
                <RichText text={titulo} />
              </p>
            )}
            {tabela.length > 0 && (
              <div className="mt-1 overflow-x-auto">
                <table>
                  <tbody>
                    {tabela.map((linha, row) => (
                      <tr key={row} className="even:bg-fundo">
                        {linha.split(' | ').map((celula, column) => (
                          <td key={column} className="px-2 py-1 align-top">
                            <RichText text={celula} />
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

/** Quadradinhos de uso. O preenchido está gasto. */
export function Usos({
  nome,
  total,
  gastos,
  onChange,
}: {
  nome: string;
  total: number;
  gastos: number;
  onChange: (gastos: number) => void;
}) {
  const restantes = total - gastos;
  if (total > 10) {
    return (
      <span className="inline-flex items-center gap-2">
        <Passo label={`Gastar 1 de ${nome}`} disabled={restantes <= 0} onClick={() => onChange(gastos + 1)}>
          −
        </Passo>
        <span className="min-w-16 text-center" aria-label={`${nome}: restam ${restantes} de ${total}`}>
          {restantes} / {total}
        </span>
        <Passo label={`Recuperar 1 de ${nome}`} disabled={gastos <= 0} onClick={() => onChange(gastos - 1)}>
          +
        </Passo>
      </span>
    );
  }
  return (
    <span role="group" aria-label={`${nome}: restam ${restantes} de ${total}`} className="inline-flex flex-wrap gap-1">
      {Array.from({ length: total }, (_, index) => {
        const gasto = index < gastos;
        return (
          <button
            key={index}
            type="button"
            aria-pressed={gasto}
            aria-label={`${nome}, uso ${index + 1}: ${gasto ? 'gasto' : 'disponível'}`}
            onClick={() => onChange(gasto ? index : index + 1)}
            className={`size-6 rounded border-2 border-destaque ${gasto ? 'bg-destaque' : 'hover:bg-destaque/20'}`}
          />
        );
      })}
    </span>
  );
}

export function Passo({ label, children, ...props }: { label: string; children: ReactNode; disabled?: boolean; onClick: () => void }) {
  return (
    <button
      type="button"
      aria-label={label}
      className="inline-flex size-9 items-center justify-center rounded-md border border-borda bg-painel text-lg hover:border-destaque disabled:opacity-40"
      {...props}
    >
      {children}
    </button>
  );
}
