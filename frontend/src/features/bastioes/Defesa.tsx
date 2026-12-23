import { Trash2 } from 'lucide-react';
import { useState, type FormEvent } from 'react';

import { Button, ErrorMessage, Field, NumberInput, Panel } from '@/components/ui';
import { NomeDoLivro } from '@/features/personagens/partes';
import { api } from '@/services/api';
import type { BastiaoDetalhe, BastiaoEditar } from '@/types';
import { Muralha } from './Instalacoes';
import { useMudarBastiao } from './queries';

type Defensor = NonNullable<BastiaoDetalhe['estado']['defensores']>[number];

export function Defesa({ bastiao }: { bastiao: BastiaoDetalhe }) {
  const { estado } = bastiao;
  const editar = useMudarBastiao((data: BastiaoEditar) => api.bastioes.editar(bastiao.id, data));
  const contagens = [
    ['tenentes', 'Tenentes', 10],
    ['exercito', 'Guardas no exército', 100_000],
    ['refugiados', 'Refugiados', 1000],
    ['conjurador_dias', 'Dias do conjurador convidado', 365],
    ['muralha_quadrados', 'Quadrados de muralha', 100_000],
  ] as const;
  const marcas = [
    ['muralha_completa', 'A muralha cerca o bastião todo: dois dados a menos no ataque'],
    ['tenentes_alojados', 'Os tenentes moram no bastião: um dado a menos por tenente'],
    ['monstro_amigo', 'Um hóspede monstruoso defende o próximo ataque'],
  ] as const;
  return (
    <div className="space-y-6">
      {editar.error && <ErrorMessage error={editar.error} />}
      <Panel title={`Defensores, ${bastiao.defensores}`}>
        <Defensores bastiao={bastiao} onChange={(defensores) => editar.mutate({ defensores })} />
      </Panel>
      <Panel title="Guardado no bastião">
        <Guardados bastiao={bastiao} />
      </Panel>
      <Panel title="Muralha e hóspedes">
        <div className="space-y-4">
          <Muralha bastiao={bastiao} />
          <div className="grid gap-3 text-sm sm:grid-cols-2">
            {contagens.map(([campo, label, max]) => (
              <label key={campo} className="flex items-center gap-3">
                <NumberInput className="w-24" max={max} value={estado[campo] ?? 0} onCommit={(valor) => editar.mutate({ [campo]: valor })} />
                {label}
              </label>
            ))}
          </div>
          {marcas.map(([campo, label]) => (
            <label key={campo} className="flex items-start gap-2 text-sm">
              <input type="checkbox" className="mt-0.5 size-4 accent-destaque" checked={estado[campo] ?? false} onChange={(event) => editar.mutate({ [campo]: event.target.checked })} />
              {label}
            </label>
          ))}
        </div>
      </Panel>
    </div>
  );
}

function Defensores({ bastiao, onChange }: { bastiao: BastiaoDetalhe; onChange: (defensores: Defensor[]) => void }) {
  const defensores = bastiao.estado.defensores ?? [];
  const [novo, setNovo] = useState('');
  const casa = (id: string | null | undefined) => bastiao.estado.instalacoes.find((item) => item.id === id)?.nome;
  const adicionar = (event: FormEvent) => {
    event.preventDefault();
    if (!novo.trim()) return;
    onChange([...defensores, { id: crypto.randomUUID().slice(0, 12), nome: novo.trim(), instalacao_id: null, defende: true, tamanho: '', notas: '' }]);
    setNovo('');
  };
  return (
    <>
      {defensores.length === 0 && (
        <p className="text-sm text-suave">Nenhum defensor. O quartel e o zoológico recrutam, e sem defensores um ataque danifica uma instalação.</p>
      )}
      <ul className="divide-y divide-borda">
        {defensores.map((item) => {
          const mudar = (campos: Partial<Defensor>) => onChange(defensores.map((outro) => (outro.id === item.id ? { ...outro, ...campos } : outro)));
          return (
            <li key={item.id} className="flex flex-wrap items-center gap-x-4 gap-y-1 py-2">
              <input
                aria-label={`Nome de ${item.nome}`}
                defaultValue={item.nome}
                maxLength={120}
                className="min-h-10 min-w-0 flex-1 rounded-md border border-transparent bg-transparent px-2 hover:border-borda focus:border-borda"
                onBlur={(event) => event.target.value.trim() && event.target.value !== item.nome && mudar({ nome: event.target.value.trim() })}
              />
              <span className="text-sm text-suave">{[item.tamanho, casa(item.instalacao_id)].filter(Boolean).join(' · ')}</span>
              {item.tamanho && (
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" className="size-4 accent-destaque" checked={item.defende} onChange={() => mudar({ defende: !item.defende })} />
                  Defende
                </label>
              )}
              <Button aria-label={`Retirar ${item.nome}`} className="px-3" onClick={() => onChange(defensores.filter((outro) => outro.id !== item.id))}>
                <Trash2 aria-hidden className="size-4" />
              </Button>
            </li>
          );
        })}
      </ul>
      <form onSubmit={adicionar} className="mt-3 flex flex-wrap items-end gap-2">
        <Field label="Outro defensor" value={novo} maxLength={120} onChange={(event) => setNovo(event.target.value)} />
        <Button type="submit">Adicionar</Button>
      </form>
    </>
  );
}

function Guardados({ bastiao }: { bastiao: BastiaoDetalhe }) {
  const levar = useMudarBastiao(({ id, quantidade }: { id: string; quantidade: number }) => api.bastioes.reivindicar(bastiao.id, id, quantidade));
  const guardados = bastiao.estado.guardados ?? [];
  if (!guardados.length) return <p className="text-sm text-suave">O que for criado, coletado ou comprado aparece aqui.</p>;
  return (
    <>
      <ul className="divide-y divide-borda">
        {guardados.map((item) => (
          <li key={item.id} className="flex flex-wrap items-center justify-between gap-3 py-2">
            <div className="min-w-0">
              {(item.quantidade ?? 1) > 1 && `${item.quantidade} × `}
              <NomeDoLivro nome={item.nome} chave={item.chave} />
              {item.notas && <p className="text-sm text-suave">{item.notas}</p>}
            </div>
            <Button
              aria-label={`Levar ${item.nome} para o inventário`}
              disabled={levar.isPending}
              onClick={() => levar.mutate({ id: item.id, quantidade: item.quantidade ?? 1 })}
            >
              Levar para o inventário
            </Button>
          </li>
        ))}
      </ul>
      {levar.error && <ErrorMessage error={levar.error} />}
    </>
  );
}
