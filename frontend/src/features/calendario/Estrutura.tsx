import { ArrowDown, ArrowUp, Plus, Trash2 } from 'lucide-react';
import { useState, type FormEvent, type ReactNode } from 'react';

import { Button, ErrorMessage, Field, Marca, Numero, Select } from '@/components/ui';
import { api } from '@/services/api';
import type { CalendarioDetalhe, EstruturaDoCalendario } from '@/types';
import { EscolherData } from './EscolherData';
import { useMudarCalendario } from './queries';

export function Estrutura({ campanhaId, detalhe, onClose }: { campanhaId: string; detalhe: CalendarioDetalhe; onClose: () => void }) {
  const { calendario } = detalhe;
  const [form, setForm] = useState<EstruturaDoCalendario>({
    nome: calendario.nome,
    periodos: calendario.periodos,
    semana: calendario.semana,
    estacoes: calendario.estacoes ?? [],
    luas: (calendario.luas ?? []).map(({ nome, ciclo }, index) => ({ nome, ciclo, cheia: detalhe.luas_cheias[index] ?? null })),
  });
  const salvar = useMudarCalendario(campanhaId, (data: EstruturaDoCalendario) => api.calendario.mudarEstrutura(campanhaId, data));
  const enviar = (event: FormEvent) => {
    event.preventDefault();
    salvar.mutate(form, { onSuccess: onClose });
  };

  const { periodos, estacoes, luas } = form;
  /** As estações e as luas apontam para a posição do mês: ela muda junto. */
  const reordenar = (novos: typeof periodos, posicao: (antiga: number) => number) => {
    const mover = (periodo: number) => Math.max(0, Math.min(novos.length - 1, posicao(periodo)));
    setForm({
      ...form,
      periodos: novos,
      estacoes: estacoes.map((item) => ({ ...item, periodo: mover(item.periodo) })),
      luas: luas.map((lua) => {
        if (!lua.cheia) return lua;
        const periodo = mover(lua.cheia.periodo);
        return { ...lua, cheia: { ...lua.cheia, periodo, numero: Math.min(lua.cheia.numero, novos[periodo]!.dias) } };
      }),
    });
  };
  const trocar = (a: number, b: number) => {
    const novos = [...periodos];
    [novos[a], novos[b]] = [novos[b]!, novos[a]!];
    reordenar(novos, (antiga) => (antiga === a ? b : antiga === b ? a : antiga));
  };
  const mudarPeriodo = (index: number, mudanca: Partial<(typeof periodos)[number]>) =>
    reordenar(
      periodos.map((item, i) => (i === index ? { ...item, ...mudanca } : item)),
      (antiga) => antiga,
    );
  const total = periodos.reduce((soma, { dias }) => soma + dias, 0);

  return (
    <form onSubmit={enviar} className="space-y-6">
      <p className="text-sm text-suave">
        As datas marcadas continuam no mesmo dia do mês. Se um mês ficar mais curto, o que passava do fim vai para o último dia.
        {calendario.origem === 'greyhawk' && ' Salvar aqui faz deste um calendário da mesa, não mais o do livro.'}
      </p>
      <Field label="Nome do calendário" required maxLength={120} value={form.nome} onChange={(event) => setForm({ ...form, nome: event.target.value })} />

      <Lista
        titulo={`Meses e festivais (${total} dias no ano)`}
        nota="Um festival fica fora dos meses e da semana."
        novo="Mês"
        onNovo={() => setForm({ ...form, periodos: [...periodos, { nome: `Mês ${periodos.length + 1}`, dias: 30, festival: false }] })}
      >
        {periodos.map((periodo, index) => (
          <li key={index} className="flex flex-wrap items-end gap-3">
            <div className="min-w-40 flex-1">
              <Field label={`Nome do ${index + 1}º`} required maxLength={120} value={periodo.nome} onChange={(event) => mudarPeriodo(index, { nome: event.target.value })} />
            </div>
            <Numero label="Dias" min={1} max={400} value={periodo.dias} onChange={(dias) => mudarPeriodo(index, { dias })} />
            <Marca checked={periodo.festival} onChange={(festival) => mudarPeriodo(index, { festival })}>
              Festival
            </Marca>
            <div className="flex gap-1">
              <Button className="px-2.5" aria-label={`Subir ${periodo.nome}`} disabled={index === 0} onClick={() => trocar(index, index - 1)}>
                <ArrowUp aria-hidden className="size-4" />
              </Button>
              <Button className="px-2.5" aria-label={`Descer ${periodo.nome}`} disabled={index === periodos.length - 1} onClick={() => trocar(index, index + 1)}>
                <ArrowDown aria-hidden className="size-4" />
              </Button>
              <Retirar
                nome={periodo.nome}
                disabled={periodos.length === 1}
                onClick={() =>
                  reordenar(
                    periodos.filter((_, i) => i !== index),
                    (antiga) => (antiga > index ? antiga - 1 : antiga),
                  )
                }
              />
            </div>
          </li>
        ))}
      </Lista>

      <Lista titulo="Dias da semana" novo="Dia" onNovo={() => setForm({ ...form, semana: [...form.semana, `Dia ${form.semana.length + 1}`] })}>
        {form.semana.map((nome, index) => (
          <li key={index} className="flex items-end gap-2">
            <div className="flex-1">
              <Field
                label={`${index + 1}º dia`}
                required
                maxLength={120}
                value={nome}
                onChange={(event) => setForm({ ...form, semana: form.semana.map((item, i) => (i === index ? event.target.value : item)) })}
              />
            </div>
            <Retirar nome={nome} onClick={() => setForm({ ...form, semana: form.semana.filter((_, i) => i !== index) })} />
          </li>
        ))}
      </Lista>

      <Lista titulo="Estações" novo="Estação" onNovo={() => setForm({ ...form, estacoes: [...estacoes, { nome: 'Estação', periodo: 0, dia: 1 }] })}>
        {estacoes.map((estacao, index) => {
          const mudar = (mudanca: Partial<typeof estacao>) =>
            setForm({ ...form, estacoes: estacoes.map((item, i) => (i === index ? { ...item, ...mudanca } : item)) });
          return (
            <li key={index} className="flex flex-wrap items-end gap-3">
              <div className="min-w-40 flex-1">
                <Field label="Estação" required maxLength={120} value={estacao.nome} onChange={(event) => mudar({ nome: event.target.value })} />
              </div>
              <Select label="Começa em" value={estacao.periodo} onChange={(event) => mudar({ periodo: Number(event.target.value) })}>
                {periodos.map(({ nome }, i) => (
                  <option key={i} value={i}>
                    {nome}
                  </option>
                ))}
              </Select>
              <Numero label="Dia" min={1} max={periodos[estacao.periodo]?.dias ?? 1} value={estacao.dia} onChange={(dia) => mudar({ dia })} />
              <Retirar nome={estacao.nome} onClick={() => setForm({ ...form, estacoes: estacoes.filter((_, i) => i !== index) })} />
            </li>
          );
        })}
      </Lista>

      <Lista titulo="Luas" novo="Lua" onNovo={() => setForm({ ...form, luas: [...luas, { nome: 'Lua', ciclo: 28, cheia: null }] })}>
        {luas.map((lua, index) => {
          const mudar = (mudanca: Partial<typeof lua>) => setForm({ ...form, luas: luas.map((item, i) => (i === index ? { ...item, ...mudanca } : item)) });
          return (
            <li key={index} className="space-y-2">
              <div className="flex flex-wrap items-end gap-3">
                <div className="min-w-40 flex-1">
                  <Field label="Lua" required maxLength={120} value={lua.nome} onChange={(event) => mudar({ nome: event.target.value })} />
                </div>
                <Numero label="Ciclo (dias)" min={2} max={10_000} value={lua.ciclo} onChange={(ciclo) => mudar({ ciclo })} />
                <Retirar nome={lua.nome} onClick={() => setForm({ ...form, luas: luas.filter((_, i) => i !== index) })} />
              </div>
              <Marca checked={Boolean(lua.cheia)} onChange={(sabe) => mudar({ cheia: sabe ? { ano: detalhe.hoje.data.ano, periodo: 0, numero: 1 } : null })}>
                Dizer um dia de lua cheia
              </Marca>
              {lua.cheia && <EscolherData periodos={periodos} data={lua.cheia} onChange={(cheia) => mudar({ cheia })} />}
            </li>
          );
        })}
      </Lista>

      {salvar.error && <ErrorMessage error={salvar.error} />}
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancelar</Button>
        <Button type="submit" variant="principal" disabled={salvar.isPending}>
          Salvar
        </Button>
      </div>
    </form>
  );
}

const Lista = ({ titulo, nota, novo, onNovo, children }: { titulo: string; nota?: string; novo: string; onNovo: () => void; children: ReactNode }) => (
  <section className="space-y-3">
    <h3 className="font-medium">{titulo}</h3>
    {nota && <p className="text-sm text-suave">{nota}</p>}
    <ul className="space-y-3">{children}</ul>
    <Button onClick={onNovo}>
      <Plus aria-hidden className="size-4" /> {novo}
    </Button>
  </section>
);

const Retirar = ({ nome, ...props }: { nome: string; disabled?: boolean; onClick: () => void }) => (
  <Button className="px-2.5" aria-label={`Retirar ${nome}`} {...props}>
    <Trash2 aria-hidden className="size-4" />
  </Button>
);
