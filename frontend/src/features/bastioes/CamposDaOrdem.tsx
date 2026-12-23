import { useState } from 'react';

import { Field, Select } from '@/components/ui';
import { useEquipamentos } from '@/features/biblioteca/queries';
import { normalize } from '@/services/formato';
import type { BastiaoDetalhe, CampoDaOrdem } from '@/types';

type Valores = Record<string, string>;

export const CamposDaOrdem = ({
  campos,
  valores,
  guardados,
  onChange,
}: {
  campos: CampoDaOrdem[];
  valores: Valores;
  guardados: NonNullable<BastiaoDetalhe['estado']['guardados']>;
  onChange: (valores: Valores) => void;
}) =>
  campos.length > 0 && (
    <div className="grid gap-3 sm:grid-cols-2">
      {campos.map((campo) => {
        const shared = {
          label: campo.opcional ? `${campo.rotulo} (opcional)` : campo.rotulo,
          value: valores[campo.nome] ?? '',
          onChange: (event: { target: { value: string } }) => onChange({ ...valores, [campo.nome]: event.target.value }),
        };
        if (campo.tipo === 'escolha' || campo.tipo === 'guardado') {
          const opcoes =
            campo.tipo === 'escolha' ? (campo.opcoes ?? []).map((nome) => ({ id: nome, nome })) : guardados;
          return (
            <Select key={campo.nome} {...shared}>
              <option value="">{campo.opcional ? 'Nenhum' : 'Escolha…'}</option>
              {opcoes.map(({ id, nome }) => (
                <option key={id} value={id}>
                  {nome}
                </option>
              ))}
            </Select>
          );
        }
        if (campo.tipo === 'equipamento') {
          return <EscolherEquipamento key={campo.nome} label={campo.rotulo} value={shared.value} onChange={(chave) => onChange({ ...valores, [campo.nome]: chave })} />;
        }
        return (
          <Field
            key={campo.nome}
            {...shared}
            {...(campo.tipo === 'numero' && { type: 'number', min: campo.minimo, max: campo.maximo })}
            hint={campo.tipo === 'numero' && (campo.maximo ?? 0) < 1_000_000 ? `Até ${campo.maximo?.toLocaleString('pt-BR')}` : undefined}
          />
        );
      })}
    </div>
  );

function EscolherEquipamento({ label, value, onChange }: { label: string; value: string; onChange: (chave: string) => void }) {
  const { data } = useEquipamentos();
  const [busca, setBusca] = useState('');
  const itens = data?.filter((item) => item.custo_pc && (item.chave === value || normalize(item.nome).includes(normalize(busca))));
  return (
    <div className="space-y-2">
      <Field label="Filtrar equipamentos" type="search" value={busca} onChange={(event) => setBusca(event.target.value)} />
      <Select label={label} value={value} onChange={(event) => onChange(event.target.value)}>
        <option value="">Escolha…</option>
        {itens?.map(({ chave, nome, custo }) => (
          <option key={chave} value={chave}>
            {nome}, {custo}
          </option>
        ))}
      </Select>
    </div>
  );
}
