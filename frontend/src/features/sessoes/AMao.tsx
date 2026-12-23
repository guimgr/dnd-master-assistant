import { useState } from 'react';
import { Link } from 'react-router-dom';

import { Field, Panel } from '@/components/ui';
import { useCampos, useEntidades } from '@/features/mundo/queries';
import { TIPOS } from '@/features/mundo/rotulos';
import { usePersonagens } from '@/features/personagens/queries';
import { normalize } from '@/services/formato';
import type { EntidadeResumo } from '@/types';

const ENCERRADAS = ['Concluída', 'Fracassada'];

/** O que o mestre consulta no meio do jogo, sem sair da sessão. */
export function AMao({ campanhaId }: { campanhaId: string }) {
  const { data } = useEntidades({ campanha_id: campanhaId });
  const { data: personagens } = usePersonagens();
  const [busca, setBusca] = useState('');
  const termo = normalize(busca.trim());
  const missoes = data?.filter(({ tipo, dados }) => tipo === 'missao' && !ENCERRADAS.includes(dados.situacao ?? '')) ?? [];
  const achados = termo ? (data?.filter(({ nome }) => normalize(nome).includes(termo)) ?? []) : [];
  const grupo = personagens?.filter((item) => item.campanha_id === campanhaId) ?? [];
  return (
    <div className="space-y-6 lg:sticky lg:top-4">
      <Panel title="À mão">
        <Field label="PNJ, lugar, facção…" type="search" value={busca} onChange={(event) => setBusca(event.target.value)} />
        {termo && !achados.length && <p className="mt-2 text-sm text-suave">Nada com esse nome na campanha.</p>}
        <ul className="mt-2 divide-y divide-borda">
          {achados.map((item) => (
            <Rapida key={item.id} item={item} />
          ))}
        </ul>
      </Panel>
      {grupo.length > 0 && (
        <Panel title="Grupo">
          <ul className="space-y-1 text-sm">
            {grupo.map((item) => (
              <li key={item.id} className="flex justify-between gap-2">
                <Link to={`/personagens/${item.id}`} className="min-w-0 break-words text-destaque underline">
                  {item.nome}
                </Link>
                <span className="shrink-0">
                  PV {item.pv_atual}/{item.pv_maximo} · CA {item.classe_armadura}
                </span>
              </li>
            ))}
          </ul>
        </Panel>
      )}
      <Panel title="Missões em aberto">
        {missoes.length ? (
          <ul className="divide-y divide-borda">
            {missoes.map((item) => (
              <Rapida key={item.id} item={item} />
            ))}
          </ul>
        ) : (
          <p className="text-sm text-suave">Nenhuma.</p>
        )}
      </Panel>
    </div>
  );
}

function Rapida({ item }: { item: EntidadeResumo }) {
  const { data: campos } = useCampos();
  return (
    <li>
      <details className="py-2 text-sm">
        <summary className="cursor-pointer break-words">
          <span className="font-medium">{item.nome}</span>{' '}
          <span className="text-suave">{item.dados.situacao || TIPOS[item.tipo].um}</span>
        </summary>
        <div className="mt-2 space-y-1 break-words whitespace-pre-line">
          {item.resumo && <p>{item.resumo}</p>}
          {campos?.[item.tipo].map(({ chave, rotulo }) =>
            item.dados[chave] ? (
              <p key={chave}>
                <span className="font-medium">{rotulo}:</span> {item.dados[chave]}
              </p>
            ) : null,
          )}
          {item.notas_mestre && <p className="text-suave">{item.notas_mestre}</p>}
          <Link to={`/mundo/${item.id}`} className="text-destaque underline">
            Abrir
          </Link>
        </div>
      </details>
    </li>
  );
}
