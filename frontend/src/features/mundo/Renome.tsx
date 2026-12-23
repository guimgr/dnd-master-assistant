import { useMutation, useQueryClient } from '@tanstack/react-query';

import { ErrorMessage, NumberInput, Panel } from '@/components/ui';
import { Pagina } from '@/features/personagens/partes';
import { usePersonagens } from '@/features/personagens/queries';
import { api } from '@/services/api';
import type { EntidadeDetalhe } from '@/types';

const LIVRO = { livro: 'dmg', pagina: 101 } as const;

export function Renome({ entidade }: { entidade: EntidadeDetalhe }) {
  const client = useQueryClient();
  const { data: personagens } = usePersonagens();
  const gravar = useMutation({
    mutationFn: ([chave, valor]: [string, number]) =>
      // Zero tira da lista: é o valor de quem ainda não tem relação com o grupo.
      api.entidades.editar(entidade.id, { renome: { [chave]: valor || null } }),
    onSuccess: ({ renome }) =>
      client.setQueryData<EntidadeDetalhe>(['entidades', 'detalhe', entidade.id], (old) => old && { ...old, renome }),
  });
  const quem = [
    { id: 'grupo', nome: 'Grupo' },
    ...(personagens?.filter((item) => item.campanha_id === entidade.campanha_id) ?? []),
  ];
  return (
    <Panel title="Renome">
      <p className="mb-3 text-sm text-suave">
        Regra opcional do Livro do Mestre, <Pagina referencia={LIVRO} />. Ajudar os interesses da facção soma 1, uma missão
        dela soma 2 e uma missão muito importante, 3 ou 4. Os jogadores veem o valor quando a facção está visível.
      </p>
      <ul className="divide-y divide-borda">
        {quem.map(({ id, nome }) => {
          const atual = entidade.renome.find(({ chave }) => chave === id)?.renome;
          return (
            <li key={id} className="py-2">
              <label className="flex items-center justify-between gap-3">
                {nome}
                <NumberInput
                  className="w-20"
                  max={999}
                  value={atual?.valor ?? 0}
                  onCommit={(valor) => gravar.mutate([id, valor])}
                />
              </label>
              {atual && atual.beneficios.length > 0 && (
                <ul className="mt-1 list-disc pl-5 text-sm text-suave">
                  {atual.beneficios.map((texto) => (
                    <li key={texto}>{texto}</li>
                  ))}
                </ul>
              )}
            </li>
          );
        })}
      </ul>
      {gravar.error && <ErrorMessage error={gravar.error} />}
    </Panel>
  );
}
