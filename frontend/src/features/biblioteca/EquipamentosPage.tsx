import { useDeferredValue } from 'react';

import { ErrorMessage, Field, Loading, PageHeader, Select } from '@/components/ui';
import { normalize, plural } from '@/services/formato';
import type { EquipamentoLista } from '@/types';
import { useConsulta } from './Consulta';
import { Opcoes, unicos, useFiltros } from './MagiasPage';
import { useEquipamentos } from './queries';

export const resumoEquipamento = (item: EquipamentoLista) =>
  [
    item.dano && `${item.dano} ${item.tipo_dano ?? ''}`.trim(),
    item.classe_armadura && `CA ${item.classe_armadura}`,
    item.forca_minima && `Força ${item.forca_minima}`,
    item.desvantagem_furtividade && 'Desvantagem em Furtividade',
    ...item.propriedades,
    item.maestria && `Maestria: ${item.maestria}`,
  ]
    .filter(Boolean)
    .join(' · ');

export function EquipamentosPage() {
  const { data, error, isPending, refetch } = useEquipamentos();
  const { abrir } = useConsulta();
  const { bind, valor } = useFiltros();
  const texto = useDeferredValue(normalize(valor('q')));
  const itens = data?.filter(
    (item) => normalize(item.nome).includes(texto) && (!valor('tipo') || item.tipo === valor('tipo')),
  );
  return (
    <>
      <PageHeader title="Equipamentos" />
      {isPending && <Loading />}
      {error && <ErrorMessage error={error} onRetry={refetch} />}
      {data && itens && (
        <>
          <div className="mb-4 grid gap-3 sm:grid-cols-2">
            <Field label="Nome" type="search" {...bind('q')} />
            <Select label="Tipo" {...bind('tipo')}>
              <Opcoes todas="Todos" valores={unicos(data.map((item) => item.tipo))} />
            </Select>
          </div>
          <p role="status" className="mb-3 text-sm text-suave">
            {plural(itens.length, 'item', 'itens')}
          </p>
          <ul className="divide-y divide-borda rounded-lg border border-borda bg-painel">
            {itens.map((item) => (
              <li key={item.chave}>
                <button
                  type="button"
                  onClick={() => abrir(item.chave)}
                  className="grid w-full gap-x-4 gap-y-1 px-4 py-3 text-left hover:bg-borda/30 sm:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)_9rem]"
                >
                  <span>
                    <span className="font-medium">{item.nome}</span>
                    <span className="block text-sm text-suave">{item.tipo}</span>
                  </span>
                  <span className="text-sm">{resumoEquipamento(item)}</span>
                  <span className="text-sm sm:text-right">
                    {item.custo}
                    <span className="block text-suave">{item.peso}</span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </>
  );
}
