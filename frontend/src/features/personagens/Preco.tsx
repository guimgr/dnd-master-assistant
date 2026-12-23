import { useState } from 'react';

import { NumberInput } from '@/components/ui';
import { VALOR_DA_MOEDA } from '@/services/dinheiro';

const MOEDAS = ['po', 'pp', 'pc'] as const;

/** Um valor em uma moeda só. Quem usa recebe em Peças de Cobre. */
export function Preco({ label, cobre, onChange }: { label: string; cobre: number; onChange: (cobre: number) => void }) {
  const [moeda, setMoeda] = useState(
    () => MOEDAS.find((item) => cobre >= VALOR_DA_MOEDA[item] && cobre % VALOR_DA_MOEDA[item] === 0) ?? 'po',
  );
  const valor = VALOR_DA_MOEDA[moeda];
  return (
    <span className="inline-flex items-center gap-2">
      <NumberInput
        aria-label={label}
        className="w-28"
        max={10_000_000}
        value={Math.floor(cobre / valor)}
        onCommit={(quantas) => onChange(quantas * valor)}
      />
      <select
        aria-label={`Moeda de ${label.toLowerCase()}`}
        value={moeda}
        onChange={(event) => {
          const nova = event.target.value as (typeof MOEDAS)[number];
          setMoeda(nova);
          onChange(Math.floor(cobre / valor) * VALOR_DA_MOEDA[nova]);
        }}
        className="min-h-10 rounded-md border border-borda bg-painel px-2"
      >
        {MOEDAS.map((item) => (
          <option key={item} value={item}>
            {item.toUpperCase()}
          </option>
        ))}
      </select>
    </span>
  );
}
