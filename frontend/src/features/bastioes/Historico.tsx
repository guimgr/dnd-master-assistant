import { useState } from 'react';

import { Button, ErrorMessage, Field, Panel } from '@/components/ui';
import { api } from '@/services/api';
import { formatPreco } from '@/services/dinheiro';
import { formatDate, plural } from '@/services/formato';
import type { BastiaoDetalhe, EventoDeBastiao, TurnoDetalhe } from '@/types';
import { useMudarBastiao } from './queries';

export function Historico({ bastiao }: { bastiao: BastiaoDetalhe }) {
  if (!bastiao.historico.length) return <p className="text-suave">Nenhum turno jogado ainda.</p>;
  return (
    <ol className="space-y-4">
      {bastiao.historico.map((turno) => (
        <li key={turno.id}>
          <Panel title={`Turno ${turno.numero}`}>
            <p className="mb-2 text-sm text-suave">
              {[
                plural(turno.dias, 'dia', 'dias'),
                turno.custo_pc > 0 && `gastou ${formatPreco(turno.custo_pc)}`,
                turno.renda_pc > 0 && `recebeu ${formatPreco(turno.renda_pc)}`,
                formatDate(turno.criado_em),
              ]
                .filter(Boolean)
                .join(' · ')}
            </p>
            <Resultados turno={turno} />
            {turno.eventos.map((evento, index) => (
              <Evento key={index} evento={evento} bastiao={bastiao} turnoId={turno.id} />
            ))}
            <Notas bastiaoId={bastiao.id} turno={turno} />
          </Panel>
        </li>
      ))}
    </ol>
  );
}

export const Resultados = ({ turno }: { turno: TurnoDetalhe }) => (
  <div className="space-y-2 text-sm">
    {turno.zelar && <p>{turno.ausente ? 'O dono não mandou ordens: o bastião zelou.' : 'Ordem zelar.'}</p>}
    {turno.ordens.length > 0 && (
      <ul className="list-disc pl-5">
        {turno.ordens.map((ordem, index) => (
          <li key={index}>
            {ordem.instalacao}: {ordem.nome.toLowerCase()}
            {ordem.detalhe && ` (${ordem.detalhe})`}, {plural(ordem.dias, 'dia', 'dias')}
            {ordem.custo_pc > 0 && `, ${formatPreco(ordem.custo_pc)}`}
          </li>
        ))}
      </ul>
    )}
    {turno.resultados.map(({ instalacao, textos }, index) => (
      <div key={index} className="border-l-2 border-destaque pl-3">
        {instalacao && <p className="font-medium">{instalacao}</p>}
        {textos.map((texto, i) => (
          <p key={i}>{texto}</p>
        ))}
      </div>
    ))}
    {!turno.zelar && !turno.ordens.length && !turno.resultados.length && <p className="text-suave">Nada aconteceu.</p>}
  </div>
);

export function Evento({ evento, bastiao, turnoId }: { evento: EventoDeBastiao; bastiao: BastiaoDetalhe; turnoId: string }) {
  return (
    <div aria-live="polite" className="mt-3 space-y-2 rounded-md border border-borda p-3 text-sm">
      <p className="font-medium">
        {evento.nome}
        {evento.valor > 0 && <span className="font-normal text-suave"> · d100: {evento.valor}, Mestre, p. 350</span>}
      </p>
      {evento.textos?.map((texto, index) => <p key={index}>{texto}</p>)}
      {evento.decisao && <Decisao evento={evento} bastiao={bastiao} turnoId={turnoId} />}
    </div>
  );
}

function Decisao({ evento, bastiao, turnoId }: { evento: EventoDeBastiao; bastiao: BastiaoDetalhe; turnoId: string }) {
  const [resposta, setResposta] = useState('');
  const responder = useMudarBastiao((valor: string) => api.bastioes.evento(bastiao.id, turnoId, valor, true));
  const rotulo = (opcao: string) =>
    opcao === 'sim'
      ? `Pagar ${formatPreco(evento.custo_pc ?? 0)}`
      : opcao === 'nao'
        ? 'Recusar'
        : evento.decisao === 'jogada'
          ? `Ficar com ${opcao}`
          : opcao;
  return (
    <div className="space-y-2">
      {evento.opcoes?.length ? (
        <div className="flex flex-wrap gap-2">
          {evento.opcoes.map((opcao) => (
            <Button key={opcao} disabled={responder.isPending} onClick={() => responder.mutate(opcao)}>
              {rotulo(opcao)}
            </Button>
          ))}
        </div>
      ) : (
        <form
          className="flex flex-wrap items-end gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            responder.mutate(resposta);
          }}
        >
          {evento.decisao === 'ajuda' ? (
            <Field label="Quantos defensores vão" type="number" min={0} max={bastiao.defensores} required value={resposta} onChange={(event) => setResposta(event.target.value)} />
          ) : (
            <Field label="Poção ou pergaminho incomum" required maxLength={120} value={resposta} onChange={(event) => setResposta(event.target.value)} />
          )}
          <Button type="submit" variant="principal" disabled={!resposta.trim() || responder.isPending}>
            Resolver
          </Button>
        </form>
      )}
      {responder.error && <ErrorMessage error={responder.error} />}
    </div>
  );
}

function Notas({ bastiaoId, turno }: { bastiaoId: string; turno: TurnoDetalhe }) {
  const [texto, setTexto] = useState(turno.notas);
  const gravar = useMudarBastiao((notas: string) => api.bastioes.anotar(bastiaoId, turno.id, notas));
  return (
    <div className="mt-3">
      <Field
        label={`Anotações do turno ${turno.numero}`}
        multiline={2}
        value={texto}
        onChange={(event) => setTexto(event.target.value)}
        onBlur={() => texto !== turno.notas && gravar.mutate(texto)}
      />
      {gravar.error && <ErrorMessage error={gravar.error} />}
    </div>
  );
}
