import { Numero, Select } from '@/components/ui';
import type { CalendarioDetalhe, DataDoCalendario } from '@/types';

export function EscolherData({
  periodos,
  data,
  onChange,
}: {
  periodos: CalendarioDetalhe['calendario']['periodos'];
  data: DataDoCalendario;
  onChange: (data: DataDoCalendario) => void;
}) {
  return (
    <div className="flex flex-wrap items-end gap-3">
      <Numero label="Dia" min={1} max={periodos[data.periodo]?.dias ?? 1} value={data.numero} onChange={(numero) => onChange({ ...data, numero })} />
      <Select
        label="Mês"
        value={data.periodo}
        onChange={(event) => {
          const periodo = Number(event.target.value);
          onChange({ ...data, periodo, numero: Math.min(data.numero, periodos[periodo]!.dias) });
        }}
      >
        {periodos.map(({ nome }, index) => (
          <option key={index} value={index}>
            {nome}
          </option>
        ))}
      </Select>
      <Numero label="Ano" max={99_999} value={data.ano} onChange={(ano) => onChange({ ...data, ano })} />
    </div>
  );
}
