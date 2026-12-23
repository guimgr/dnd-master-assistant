import { Heart, Shield, Swords, Wand2 } from 'lucide-react';
import { useState, type FormEvent } from 'react';

import { Button, Panel } from '@/components/ui';
import type { Combatente, TipoDano } from '@/types';
import { useCombateAberto } from './contexto';

export const TIPOS_DE_DANO: TipoDano[] = [
  'Ácido', 'Contundente', 'Cortante', 'Elétrico', 'Energético', 'Gélido', 'Ígneo', 'Necrótico',
  'Perfurante', 'Psíquico', 'Radiante', 'Trovejante', 'Venenoso',
];

/** Dano, cura e efeitos para um ou vários alvos de uma vez. */
export function Golpe({
  alvos,
  valor,
  onValor,
  onEfeito,
  onDone,
}: {
  alvos: Combatente[];
  valor: string;
  onValor: (valor: string) => void;
  onEfeito: () => void;
  onDone: () => void;
}) {
  const { agirEEsperar, gravando } = useCombateAberto();
  const [tipo, setTipo] = useState<TipoDano | ''>('');
  const [critico, setCritico] = useState(false);
  const [metade, setMetade] = useState<string[]>([]);
  const quantia = /^\d{1,4}$/.test(valor.trim()) ? Number(valor) : 0;
  const ids = alvos.map(({ id }) => id);
  const pronto = quantia > 0 && alvos.length > 0 && !gravando;

  const terminar = () => {
    onValor('');
    setCritico(false);
    setMetade([]);
    onDone();
  };
  // O erro aparece no alto da página, e o que foi digitado fica.
  const ferir = () =>
    agirEEsperar({
      tipo: 'dano',
      alvos: ids.map((id) => ({ id, metade: metade.includes(id) })),
      valor: quantia,
      tipo_dano: tipo || null,
      critico,
    }).then(terminar, () => undefined);
  const recuperar = (acao: 'cura' | 'temporarios') =>
    agirEEsperar({ tipo: acao, ids, valor: quantia }).then(terminar, () => undefined);
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (pronto) void ferir();
  };

  return (
    <Panel title="Dano, cura e efeitos">
      <p className="mb-3 text-sm" role="status">
        {alvos.length ? (
          <>
            Em <strong>{alvos.map(({ nome }) => nome).join(', ')}</strong>
          </>
        ) : (
          'Marque na lista quem é o alvo. Pode ser mais de um.'
        )}
      </p>
      <form onSubmit={submit} className="space-y-3">
        <div className="flex gap-2">
          <input
            inputMode="numeric"
            aria-label="Quantidade de pontos"
            placeholder="0"
            value={valor}
            onChange={(event) => onValor(event.target.value)}
            className="min-h-11 w-20 rounded-md border border-borda bg-fundo px-2 text-center text-xl"
          />
          <select
            aria-label="Tipo de dano"
            value={tipo}
            onChange={(event) => setTipo(event.target.value as TipoDano | '')}
            className="min-h-11 min-w-0 flex-1 rounded-md border border-borda bg-painel px-2"
          >
            <option value="">Tipo de dano</option>
            {TIPOS_DE_DANO.map((nome) => (
              <option key={nome}>{nome}</option>
            ))}
          </select>
        </div>
        {alvos.length > 0 && (
          <fieldset className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
            <legend className="mb-1 text-suave">Passou na salvaguarda e sofre metade</legend>
            {alvos.map(({ id, nome }) => (
              <label key={id} className="flex items-center gap-1.5">
                <input
                  type="checkbox"
                  className="size-4 accent-destaque"
                  checked={metade.includes(id)}
                  onChange={(event) =>
                    setMetade(event.target.checked ? [...metade, id] : metade.filter((outro) => outro !== id))
                  }
                />
                {nome}
              </label>
            ))}
          </fieldset>
        )}
        {alvos.some(({ pv_atual, morto }) => pv_atual === 0 && !morto) && (
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              className="size-4 accent-destaque"
              checked={critico}
              onChange={(event) => setCritico(event.target.checked)}
            />
            Acerto Crítico em quem está com 0 PV
          </label>
        )}
        <div className="grid grid-cols-2 gap-2">
          <Button type="submit" variant="perigo" disabled={!pronto}>
            <Swords aria-hidden className="size-4" /> Dano
          </Button>
          <Button disabled={!pronto} onClick={() => recuperar('cura')}>
            <Heart aria-hidden className="size-4" /> Cura
          </Button>
          <Button disabled={!pronto} onClick={() => recuperar('temporarios')}>
            <Shield aria-hidden className="size-4" /> Temporários
          </Button>
          <Button disabled={!alvos.length} onClick={onEfeito}>
            <Wand2 aria-hidden className="size-4" /> Condição
          </Button>
        </div>
      </form>
      <p className="mt-3 text-sm text-suave">
        Com o tipo escolhido, Resistência, Vulnerabilidade e Imunidade entram na conta.
      </p>
    </Panel>
  );
}
