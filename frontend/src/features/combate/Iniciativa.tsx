import { Dices } from 'lucide-react';
import { useState } from 'react';

import { Button, ErrorMessage } from '@/components/ui';
import { rolar } from '@/features/personagens/dados';
import { formatSigned } from '@/services/formato';
import type { Combatente } from '@/types';
import { useCombateAberto } from './contexto';

type Modo = 'normal' | 'desvantagem' | 'vantagem';
const INVISIVEL = 'phb:condicao:invisivel';
const INCAPACITANTES = ['atordoado', 'incapacitado', 'inconsciente', 'paralisado', 'petrificado'].map(
  (nome) => `phb:condicao:${nome}`,
);

/** Livro do Jogador, p. 23: criaturas idênticas jogam uma vez só. */
function agrupar(combatentes: Combatente[]) {
  const grupos = new Map<string, Combatente[]>();
  for (const item of combatentes) {
    const chave = item.especie || item.id;
    grupos.set(chave, [...(grupos.get(chave) ?? []), item]);
  }
  return [...grupos].map(([chave, membros]) => ({ chave, membros }));
}

/** p. 369 e 370: Incapacitado joga com Desvantagem; Invisível, com Vantagem. Os dois se anulam. */
function modoInicial(membros: Combatente[]): Modo {
  const tem = (chaves: string[]) =>
    membros.every((item) => item.efeitos?.some(({ chave }) => chave && chaves.includes(chave)));
  const invisivel = tem([INVISIVEL]);
  const incapacitado = tem(INCAPACITANTES) || membros.every(({ pv_atual }) => pv_atual === 0);
  if (invisivel === incapacitado) return 'normal';
  return invisivel ? 'vantagem' : 'desvantagem';
}

export function Iniciativa({ onClose }: { onClose: () => void }) {
  const { combate, agirEEsperar, gravando } = useCombateAberto();
  const grupos = agrupar(combate.batalha.combatentes?.filter(({ morto }) => !morto) ?? []);
  const [valores, setValores] = useState<Record<string, string>>(() =>
    Object.fromEntries(grupos.map(({ chave, membros }) => [chave, String(membros[0]!.iniciativa ?? '')])),
  );
  const [modos, setModos] = useState<Record<string, Modo>>(() =>
    Object.fromEntries(grupos.map(({ chave, membros }) => [chave, modoInicial(membros)])),
  );
  const [erro, setErro] = useState<Error | null>(null);

  const jogar = ({ chave, membros }: (typeof grupos)[number]) => {
    const dados = [rolar(20), rolar(20)];
    const modo = modos[chave];
    const dado = modo === 'vantagem' ? Math.max(...dados) : modo === 'desvantagem' ? Math.min(...dados) : dados[0]!;
    return String(dado + (membros[0]!.bonus_iniciativa ?? 0));
  };
  const validos = grupos.filter(({ chave }) => /^-?\d{1,2}$/.test(valores[chave]?.trim() ?? ''));
  const gravar = () =>
    agirEEsperar({
      tipo: 'iniciativa',
      valores: Object.fromEntries(
        validos.flatMap(({ chave, membros }) => membros.map(({ id }) => [id, Number(valores[chave])])),
      ),
    }).then(onClose, (error: Error) => setErro(error));

  return (
    <div className="space-y-4">
      <p className="text-sm text-suave">
        Quem jogou na mesa digita o total. Criaturas iguais usam a mesma Iniciativa. Quem foi pego de surpresa joga com
        Desvantagem (p. 23).
      </p>
      <ul className="max-h-[55dvh] divide-y divide-borda overflow-y-auto pr-2">
        {grupos.map((grupo) => {
          const { chave, membros } = grupo;
          const nome = membros.map((item) => item.nome).join(', ');
          return (
            <li key={chave} className="flex flex-wrap items-center gap-2 py-2">
              <p className="min-w-32 flex-1">
                {nome} <span className="text-sm text-suave">{formatSigned(membros[0]!.bonus_iniciativa ?? 0)}</span>
              </p>
              <select
                aria-label={`Como ${nome} joga`}
                value={modos[chave]}
                onChange={(event) => setModos({ ...modos, [chave]: event.target.value as Modo })}
                className="min-h-10 rounded-md border border-borda bg-painel px-2 text-sm"
              >
                <option value="normal">Normal</option>
                <option value="desvantagem">Surpresa ou Desvantagem</option>
                <option value="vantagem">Vantagem</option>
              </select>
              <input
                inputMode="numeric"
                aria-label={`Iniciativa de ${nome}`}
                value={valores[chave]}
                onChange={(event) => setValores({ ...valores, [chave]: event.target.value })}
                className="min-h-10 w-16 rounded-md border border-borda bg-fundo px-2 text-center"
              />
              <Button
                aria-label={`Jogar a Iniciativa de ${nome}`}
                className="px-3"
                onClick={() => setValores({ ...valores, [chave]: jogar(grupo) })}
              >
                <Dices aria-hidden className="size-4" />
              </Button>
            </li>
          );
        })}
      </ul>
      {erro && <ErrorMessage error={erro} />}
      <div className="flex flex-wrap justify-end gap-2">
        <Button
          className="mr-auto"
          onClick={() =>
            setValores(
              Object.fromEntries(grupos.map((grupo) => [grupo.chave, valores[grupo.chave]?.trim() || jogar(grupo)])),
            )
          }
        >
          <Dices aria-hidden className="size-4" /> Jogar os que faltam
        </Button>
        <Button onClick={onClose}>Cancelar</Button>
        <Button variant="principal" disabled={!validos.length || gravando} onClick={gravar}>
          Gravar
        </Button>
      </div>
    </div>
  );
}
