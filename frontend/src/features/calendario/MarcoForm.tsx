import { useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';

import { Button, ErrorMessage, Field, Marca, Numero, Select } from '@/components/ui';
import { useEntidades } from '@/features/mundo/queries';
import { TIPOS } from '@/features/mundo/rotulos';
import { api } from '@/services/api';
import type { CalendarioDetalhe, DataDoCalendario, MarcoPedido } from '@/types';
import { EscolherData } from './EscolherData';
import { useMudarCalendario } from './queries';

type Repete = NonNullable<MarcoPedido['repete']>;

export function MarcoForm({
  campanhaId,
  detalhe,
  visto,
  data,
  onClose,
}: {
  campanhaId: string;
  detalhe: CalendarioDetalhe;
  visto?: CalendarioDetalhe['marcos'][number];
  data: DataDoCalendario;
  onClose: () => void;
}) {
  const marco = visto?.marco;
  const [form, setForm] = useState<Required<MarcoPedido>>({
    titulo: marco?.titulo ?? '',
    data,
    duracao: marco?.duracao ?? 1,
    repete: (marco?.repete as Repete | undefined) ?? 'nunca',
    a_cada: marco?.a_cada || 30,
    notas: marco?.notas ?? '',
    visivel: marco?.visivel ?? false,
    // Sem nome, o que estava ligado foi para a lixeira.
    entidade_id: visto?.entidade ? (marco?.entidade_id ?? null) : null,
  });
  const { data: entidades } = useEntidades({ campanha_id: campanhaId, excluidas: false });
  const salvar = useMudarCalendario(campanhaId, (pedido: MarcoPedido) =>
    marco ? api.calendario.editarMarco(campanhaId, marco.id, pedido) : api.calendario.marcar(campanhaId, pedido),
  );
  const apagar = useMudarCalendario(campanhaId, (id: string) => api.calendario.apagarMarco(campanhaId, id));
  const [confirmando, setConfirmando] = useState(false);
  const enviar = (event: FormEvent) => {
    event.preventDefault();
    salvar.mutate(form, { onSuccess: onClose });
  };
  const erro = salvar.error ?? apagar.error;
  return (
    <form onSubmit={enviar} className="space-y-4">
      <Field label="O que acontece" required autoFocus maxLength={120} value={form.titulo} onChange={(event) => setForm({ ...form, titulo: event.target.value })} />
      <EscolherData periodos={detalhe.calendario.periodos} data={form.data} onChange={(nova) => setForm({ ...form, data: nova })} />
      <div className="flex flex-wrap items-end gap-3">
        <Numero label="Dura (dias)" min={1} max={400} value={form.duracao} onChange={(duracao) => setForm({ ...form, duracao })} />
        <Select label="Repete" value={form.repete} onChange={(event) => setForm({ ...form, repete: event.target.value as Repete })}>
          <option value="nunca">Não repete</option>
          <option value="ano">Todo ano</option>
          <option value="dias">A cada tantos dias</option>
        </Select>
        {form.repete === 'dias' && (
          <Numero label="A cada (dias)" min={1} max={36_500} value={form.a_cada} onChange={(a_cada) => setForm({ ...form, a_cada })} />
        )}
      </div>
      <Select label="Ligar a" value={form.entidade_id ?? ''} onChange={(event) => setForm({ ...form, entidade_id: event.target.value || null })}>
        <option value="">Nada</option>
        {entidades?.map(({ id, nome, tipo }) => (
          <option key={id} value={id}>
            {TIPOS[tipo].um}: {nome}
          </option>
        ))}
      </Select>
      {form.entidade_id && (
        <p className="text-sm">
          <Link to={`/mundo/${form.entidade_id}`} className="text-destaque underline">
            Abrir a página ligada
          </Link>
        </p>
      )}
      <Field
        label="Anotações do mestre"
        multiline={3}
        maxLength={100_000}
        value={form.notas}
        onChange={(event) => setForm({ ...form, notas: event.target.value })}
      />
      <Marca checked={form.visivel} onChange={(visivel) => setForm({ ...form, visivel })}>
        Mostrar o nome e a data aos jogadores
      </Marca>
      {erro && <ErrorMessage error={erro} />}
      <div className="flex flex-wrap justify-end gap-2">
        {marco && (
          <Button
            variant="perigo"
            disabled={apagar.isPending}
            onClick={() => (confirmando ? apagar.mutate(marco.id, { onSuccess: onClose }) : setConfirmando(true))}
          >
            {confirmando ? 'Apagar mesmo' : 'Apagar'}
          </Button>
        )}
        <Button onClick={onClose}>Cancelar</Button>
        <Button type="submit" variant="principal" disabled={!form.titulo.trim() || salvar.isPending}>
          Salvar
        </Button>
      </div>
    </form>
  );
}
