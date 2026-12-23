import { useState } from 'react';

import { Button, ErrorMessage, Numero } from '@/components/ui';
import { api } from '@/services/api';
import { plural } from '@/services/formato';
import type { AvancarCalendario, CalendarioDetalhe } from '@/types';
import { useCalendario, useMudarCalendario } from './queries';

export function Aconteceu({ detalhe }: { detalhe: CalendarioDetalhe }) {
  return (
    <div role="status" className="rounded-md border border-destaque p-3 text-sm">
      <p>Hoje é {detalhe.hoje.texto}.</p>
      {detalhe.aconteceu.length > 0 && (
        <>
          <p className="mt-1 font-medium">Nesse tempo:</p>
          <ul className="list-disc pl-5">
            {detalhe.aconteceu.map(({ marco_id, dia, titulo, texto }) => (
              <li key={`${marco_id}-${dia}`}>
                {titulo}, em {texto}
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

/** Para telas que gastam tempo no mundo, como viagens. Não aparece se a campanha não tem calendário. */
export function PassarNoCalendario({ campanhaId, dias, motivo }: { campanhaId: string; dias: number; motivo: string }) {
  const { data } = useCalendario(campanhaId);
  const [quantos, setQuantos] = useState<number | null>(null);
  const passar = useMudarCalendario(campanhaId, (pedido: AvancarCalendario) => api.calendario.avancar(campanhaId, pedido));
  if (!data) return null;
  const valor = quantos ?? Math.max(1, Math.round(dias));
  return (
    <div className="space-y-3">
      <p className="text-sm text-suave">No calendário, hoje é {data.hoje.texto}.</p>
      <div className="flex flex-wrap items-end gap-3">
        <Numero label="Dias" min={1} max={36_500} value={valor} onChange={setQuantos} />
        <Button disabled={passar.isPending} onClick={() => passar.mutate({ dias: valor, motivo })}>
          Passar {plural(valor, 'dia', 'dias')} no calendário
        </Button>
      </div>
      {passar.error && <ErrorMessage error={passar.error} />}
      {passar.data && <Aconteceu detalhe={passar.data} />}
    </div>
  );
}
