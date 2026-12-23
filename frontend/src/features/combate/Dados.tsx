import { Dices } from 'lucide-react';
import { useState, type FormEvent } from 'react';

import { Button, Panel } from '@/components/ui';
import { clean } from '@/features/biblioteca/Blocos';
import { jogar, TRECHO_COM_DADOS, type Jogada } from './dados-jogadas';

export type AoJogar = (jogada: Jogada, tipo: 'acerto' | 'dano') => void;

/** Texto de uma ação em que os dados viram botões. */
export function TextoComDados({ texto, onRoll }: { texto: string; onRoll: AoJogar }) {
  const limpo = clean(texto.replace(/\*{1,3}/g, '').replace(/\n+/g, '\n'));
  const partes = [];
  let fim = 0;
  for (const achado of limpo.matchAll(TRECHO_COM_DADOS)) {
    const [trecho, bonus] = achado;
    partes.push(limpo.slice(fim, achado.index));
    partes.push(
      <button
        key={achado.index}
        type="button"
        title={bonus ? 'Jogar o ataque' : 'Jogar o dano'}
        onClick={() => {
          const jogada = jogar(bonus ? `d20 ${bonus}` : trecho);
          if (jogada) onRoll(jogada, bonus ? 'acerto' : 'dano');
        }}
        className="rounded border border-borda px-1 font-medium whitespace-nowrap text-destaque hover:border-destaque"
      >
        {trecho}
      </button>,
    );
    fim = achado.index + trecho.length;
  }
  return (
    <>
      {partes}
      {limpo.slice(fim)}
    </>
  );
}

export function MesaDeDados({ jogadas, onRoll }: { jogadas: Jogada[]; onRoll: (jogada: Jogada) => void }) {
  const [texto, setTexto] = useState('');
  const [erro, setErro] = useState(false);
  const lancar = (expressao: string) => {
    const jogada = jogar(expressao);
    setErro(!jogada);
    if (jogada) onRoll(jogada);
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    lancar(texto);
  };
  const [ultima, ...anteriores] = jogadas;
  return (
    <Panel title="Dados">
      <div className="flex flex-wrap gap-2">
        {[4, 6, 8, 10, 12, 20, 100].map((lados) => (
          <Button key={lados} className="px-3" onClick={() => lancar(`1d${lados}`)}>
            d{lados}
          </Button>
        ))}
      </div>
      <form onSubmit={submit} className="mt-3 flex gap-2">
        <input
          aria-label="Jogar outros dados"
          placeholder="2d6 + 3"
          value={texto}
          onChange={(event) => setTexto(event.target.value)}
          className="min-h-10 w-full min-w-0 rounded-md border border-borda bg-fundo px-3"
        />
        <Button type="submit" aria-label="Jogar" disabled={!texto.trim()}>
          <Dices aria-hidden className="size-4" />
        </Button>
      </form>
      {erro && (
        <p role="alert" className="mt-2 text-sm text-perigo">
          Escreva como 2d6 + 3.
        </p>
      )}
      <p role="status" className="mt-3">
        {ultima && (
          <>
            <strong className="text-2xl">{ultima.total}</strong>{' '}
            <span className="text-sm text-suave">
              {ultima.expressao} ({ultima.dados.join(', ')})
            </span>
          </>
        )}
      </p>
      {anteriores.length > 0 && (
        <p className="text-sm text-suave">
          Antes: {anteriores.map(({ total, expressao }) => `${total} (${expressao})`).join(', ')}
        </p>
      )}
    </Panel>
  );
}
