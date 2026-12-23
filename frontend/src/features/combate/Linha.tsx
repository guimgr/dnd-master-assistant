import { ArrowDown, ArrowUp, Skull } from 'lucide-react';

import type { Combatente } from '@/types';
import { morrendo, useCombateAberto } from './contexto';

const GASTOS = [
  ['acao', 'acao_usada', 'Ação'],
  ['acao_bonus', 'acao_bonus_usada', 'Bônus'],
  ['reacao', 'reacao_usada', 'Reação'],
] as const;

export function Linha({
  item,
  aberto,
  marcado,
  onOpen,
  onMark,
}: {
  item: Combatente;
  aberto: boolean;
  marcado: boolean;
  onOpen: () => void;
  onMark: (marcado: boolean) => void;
}) {
  const { combate, agir } = useCombateAberto();
  const { batalha } = combate;
  const vez = batalha.vez === item.id;
  const proporcao = Math.min(100, (item.pv_atual / item.pv_maximo) * 100);
  return (
    <li
      aria-current={vez ? 'step' : undefined}
      className={`rounded-lg border p-3 ${item.morto ? 'border-dashed bg-fundo' : 'bg-painel'} ${vez ? 'border-destaque ring-2 ring-destaque' : aberto ? 'border-destaque' : 'border-borda'}`}
    >
      <div className="flex items-center gap-3">
        <input
          type="checkbox"
          aria-label={`Marcar ${item.nome}`}
          checked={marcado}
          onChange={(event) => onMark(event.target.checked)}
          className="size-5 shrink-0 accent-destaque"
        />
        <span className="w-8 shrink-0 text-center text-lg font-semibold" title="Iniciativa">
          {item.iniciativa ?? '–'}
        </span>
        <button type="button" onClick={onOpen} aria-pressed={aberto} className="min-w-0 flex-1 text-left">
          <span className="flex flex-wrap items-baseline gap-x-2">
            <span className={`font-medium break-words ${item.morto ? 'line-through' : ''}`}>{item.nome}</span>
            <span className={`text-sm ${item.lado === 'inimigos' ? 'text-perigo' : 'text-suave'}`}>
              {item.lado === 'inimigos' ? 'Inimigo' : item.personagem_id || item.nivel ? 'Personagem' : 'Aliado'}
            </span>
          </span>
          <span className="mt-1 block h-1.5 overflow-hidden rounded-full bg-borda">
            <span
              className={`block h-full ${proporcao > 50 ? 'bg-destaque' : 'bg-perigo'}`}
              style={{ width: `${proporcao}%` }}
            />
          </span>
        </button>
        <span className="shrink-0 text-right text-sm">
          <span className="block font-semibold">
            {item.morto ? (
              <span className="inline-flex items-center gap-1 text-perigo">
                <Skull aria-hidden className="size-4" /> Morto
              </span>
            ) : (
              <>
                PV {item.pv_atual}/{item.pv_maximo}
                {item.pv_temporarios ? ` +${item.pv_temporarios}` : ''}
              </>
            )}
          </span>
          <span className="text-suave">CA {item.classe_armadura}</span>
        </span>
        {batalha.situacao !== 'encerrado' && <Desempate item={item} />}
      </div>
      <Marcas item={item} />
      {batalha.situacao === 'andamento' && !item.morto && (
        <div className="mt-2 flex flex-wrap gap-2 pl-8">
          {GASTOS.map(([o_que, campo, nome]) => (
            <button
              key={o_que}
              type="button"
              aria-pressed={item[campo]}
              aria-label={`${nome} de ${item.nome}`}
              onClick={() => agir({ tipo: 'gastar', id: item.id, o_que, usada: !item[campo] })}
              className={`min-h-8 rounded-full border px-3 text-xs ${item[campo] ? 'border-borda text-suave line-through' : 'border-destaque text-destaque'}`}
            >
              {nome}
            </button>
          ))}
        </div>
      )}
    </li>
  );
}

function Marcas({ item }: { item: Combatente }) {
  const marcas = [
    ...(morrendo(item) ? [(item.sucessos_morte ?? 0) >= 3 ? 'Inconsciente e estável' : 'Inconsciente'] : []),
    ...(item.efeitos?.map(({ nome, rodadas }) => (rodadas ? `${nome} (${rodadas})` : nome)) ?? []),
    ...(item.exaustao ? [`Exaustão ${item.exaustao}`] : []),
    ...(item.concentracao ? [`Concentração: ${item.concentracao}`] : []),
  ];
  if (!marcas.length) return null;
  return (
    <ul className="mt-2 flex flex-wrap gap-1.5 pl-8" aria-label={`Condições de ${item.nome}`}>
      {marcas.map((texto) => (
        <li key={texto} className="rounded-full border border-perigo bg-perigo/10 px-2 py-0.5 text-xs">
          {texto}
        </li>
      ))}
    </ul>
  );
}

/** p. 23: o mestre decide a ordem de quem empatou. */
function Desempate({ item }: { item: Combatente }) {
  const { combate, agir } = useCombateAberto();
  const { ordem = [], combatentes = [] } = combate.batalha;
  const indice = ordem.indexOf(item.id);
  const empatou = (outro: number) =>
    indice >= 0 &&
    combatentes.some(({ id, iniciativa }) => id === ordem[outro] && iniciativa === item.iniciativa);
  const setas = [
    ['antes', empatou(indice - 1), ArrowUp],
    ['depois', empatou(indice + 1), ArrowDown],
  ] as const;
  if (!setas.some(([, vale]) => vale)) return null;
  return (
    <span className="flex shrink-0 flex-col">
      {setas.map(([para, vale, Icone]) => (
        <button
          key={para}
          type="button"
          disabled={!vale}
          title={`Empate: agir ${para}`}
          aria-label={`${item.nome} age ${para}`}
          onClick={() => agir({ tipo: 'desempatar', id: item.id, para })}
          className="rounded p-1 text-suave hover:text-destaque disabled:invisible"
        >
          <Icone aria-hidden className="size-4" />
        </button>
      ))}
    </span>
  );
}
