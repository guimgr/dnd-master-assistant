import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';

import { Button, Dialog, ErrorMessage, NumberInput, Panel, Select } from '@/components/ui';
import { LerNoLivro } from '@/features/personagens/partes';
import { api } from '@/services/api';
import { formatPreco } from '@/services/dinheiro';
import { plural } from '@/services/formato';
import type { BastiaoDetalhe, FuncaoDaInstalacao, Instalacao, OrdemNova, TurnoNovo } from '@/types';
import { CamposDaOrdem } from './CamposDaOrdem';
import { Evento, Resultados } from './Historico';
import { useMudarBastiao } from './queries';

const MODOS = {
  ordens: 'Dar ordens às instalações',
  zelar: 'Ordem zelar, para o bastião todo',
  ausente: 'O dono está longe e não mandou ordens',
};
type Rascunho = Omit<OrdemNova, 'instalacao_id'>;

export function Turno({ bastiao }: { bastiao: BastiaoDetalhe }) {
  const ultimo = bastiao.historico[0];
  return (
    <div className="space-y-6">
      {ultimo && (
        <Panel title={`Último turno: ${ultimo.numero}`}>
          <Resultados turno={ultimo} />
          {ultimo.eventos.map((evento, index) => (
            <Evento key={index} evento={evento} bastiao={bastiao} turnoId={ultimo.id} />
          ))}
        </Panel>
      )}
      {!bastiao.evento_pendente && <NovoTurno bastiao={bastiao} />}
    </div>
  );
}

function NovoTurno({ bastiao }: { bastiao: BastiaoDetalhe }) {
  const [modo, setModo] = useState<keyof typeof MODOS>('ordens');
  const [dias, setDias] = useState(7);
  const [ordens, setOrdens] = useState<Record<string, Rascunho>>({});
  const [continuam, setContinuam] = useState(false);
  const [d100, setD100] = useState(0);
  const [descontar, setDescontar] = useState(true);
  const [revisando, setRevisando] = useState(false);
  const orcar = useMutation({ mutationFn: (pedido: TurnoNovo) => api.bastioes.orcar(bastiao.id, pedido) });
  const passar = useMudarBastiao((pedido: TurnoNovo) => api.bastioes.turno(bastiao.id, pedido));
  const especiais = bastiao.estado.instalacoes.filter(({ chave }) => chave);
  const ocupadas = especiais.some(({ trabalho }) => trabalho);
  const pedido: TurnoNovo = {
    modo,
    dias,
    descontar,
    trabalhos_continuam: continuam,
    evento_d100: modo !== 'ordens' && d100 ? d100 : null,
    ordens: modo === 'ordens' ? Object.entries(ordens).map(([id, ordem]) => ({ instalacao_id: id, ...ordem })) : [],
  };
  const custo = orcar.data?.reduce((soma, ordem) => soma + ordem.custo_pc, 0) ?? 0;

  return (
    <Panel title={`Turno ${bastiao.turnos + 1}`}>
      <div className="space-y-4">
        <fieldset className="space-y-1">
          <legend className="sr-only">O que o dono faz</legend>
          {Object.entries(MODOS).map(([id, label]) => (
            <label key={id} className="flex min-h-9 items-center gap-2">
              <input
                type="radio"
                name="modo"
                className="size-4 accent-destaque"
                checked={modo === id}
                onChange={() => setModo(id as keyof typeof MODOS)}
              />
              {label}
            </label>
          ))}
        </fieldset>
        {modo === 'ordens' ? (
          <ul className="space-y-3">
            {especiais.map((item) => (
              <OrdemDaInstalacao
                key={item.id}
                item={item}
                bastiao={bastiao}
                funcao={bastiao.funcoes.find(({ instalacao_id }) => instalacao_id === item.id)!}
                ordem={ordens[item.id]}
                onChange={(ordem) => {
                  const { [item.id]: _, ...outras } = ordens;
                  setOrdens(ordem ? { ...outras, [item.id]: ordem } : outras);
                }}
              />
            ))}
            {especiais.length === 0 && <li className="text-suave">Este bastião ainda não tem instalações especiais.</li>}
          </ul>
        ) : (
          <>
            <p className="text-sm text-suave">
              Todos cuidam da manutenção, nenhuma outra ordem é dada, e há uma jogada na tabela de eventos (Mestre, p. 336 e
              350).
            </p>
            <label className="flex items-center gap-3 text-sm">
              <NumberInput className="w-20" max={100} value={d100} onCommit={setD100} />
              Resultado do d100, se a mesa quiser jogar. Com 0, o aplicativo joga.
            </label>
            {ocupadas && (
              <label className="flex items-start gap-2 text-sm">
                <input type="checkbox" className="mt-0.5 size-4 accent-destaque" checked={continuam} onChange={(event) => setContinuam(event.target.checked)} />
                Os trabalhos em andamento continuam. O livro diz que os contratados param as ordens para zelar; marque se a
                mesa decidir de outro jeito.
              </label>
            )}
          </>
        )}
        <div className="flex flex-wrap items-center gap-x-6 gap-y-3 text-sm">
          <label className="flex items-center gap-3">
            Dias do turno
            <NumberInput className="w-20" min={1} max={365} value={dias} onCommit={setDias} />
          </label>
          <label className="flex min-h-9 items-center gap-2">
            <input type="checkbox" className="size-4 accent-destaque" checked={descontar} onChange={(event) => setDescontar(event.target.checked)} />
            Pagar e receber na ficha do dono
          </label>
        </div>
        {passar.error && !revisando && <ErrorMessage error={passar.error} />}
        {orcar.error && <ErrorMessage error={orcar.error} />}
        <Button
          variant="principal"
          disabled={passar.isPending || orcar.isPending}
          onClick={() =>
            pedido.ordens!.length ? orcar.mutate(pedido, { onSuccess: () => setRevisando(true) }) : passar.mutate(pedido)
          }
        >
          {pedido.ordens!.length ? 'Conferir as ordens' : 'Passar o turno'}
        </Button>
        <Dialog title="Dar estas ordens?" open={revisando} onClose={() => setRevisando(false)}>
          <div className="space-y-4">
            <ul className="divide-y divide-borda">
              {orcar.data?.map((ordem, index) => (
                <li key={index} className="py-2">
                  <p className="font-medium">
                    {ordem.instalacao}: {ordem.nome.toLowerCase()}
                  </p>
                  {ordem.detalhe && <p className="text-sm">{ordem.detalhe}</p>}
                  <p className="text-sm text-suave">
                    {plural(ordem.dias, 'dia', 'dias')} · {ordem.custo_pc ? formatPreco(ordem.custo_pc) : 'Sem custo'}
                  </p>
                </li>
              ))}
            </ul>
            <p>
              Total: {formatPreco(custo)}. {bastiao.personagem} tem {formatPreco(bastiao.moedas_pc)}.
            </p>
            {passar.error && <ErrorMessage error={passar.error} />}
            <div className="flex justify-end gap-2">
              <Button onClick={() => setRevisando(false)}>Voltar</Button>
              <Button variant="principal" disabled={passar.isPending} onClick={() => passar.mutate(pedido)}>
                Passar o turno
              </Button>
            </div>
          </div>
        </Dialog>
      </div>
    </Panel>
  );
}

function OrdemDaInstalacao({
  item,
  funcao,
  bastiao,
  ordem,
  onChange,
}: {
  item: Instalacao;
  funcao: FuncaoDaInstalacao;
  bastiao: BastiaoDetalhe;
  ordem: Rascunho | undefined;
  onChange: (ordem: Rascunho | undefined) => void;
}) {
  const cancelar = useMudarBastiao(() => api.bastioes.cancelarOrdem(bastiao.id, item.id));
  const opcao = funcao.opcoes.find(({ id }) => id === ordem?.opcao);
  const { trabalho } = item;
  return (
    <li className="space-y-3 rounded-md border border-borda p-3">
      <div className="flex items-center justify-between gap-2">
        <h3 className="font-medium">{item.nome}</h3>
        {funcao.ref && <LerNoLivro nome={item.nome} chave={item.chave!} />}
      </div>
      {trabalho ? (
        <div className="flex flex-wrap items-center justify-between gap-3 text-sm">
          <p>
            Ocupada: {trabalho.nome.toLowerCase()}
            {trabalho.detalhe && ` (${trabalho.detalhe})`}. Faltam {plural(trabalho.faltam, 'dia', 'dias')} de {trabalho.dias}.
          </p>
          <Button disabled={cancelar.isPending} onClick={() => cancelar.mutate(undefined)}>
            Interromper
          </Button>
        </div>
      ) : funcao.fora_de_uso ? (
        <p className="text-sm text-perigo">Fora de uso neste turno.</p>
      ) : (
        <>
          <Select
            label={`Ordem para ${item.nome}`}
            value={ordem?.opcao ?? ''}
            onChange={(event) => onChange(event.target.value ? { opcao: event.target.value, valores: {} } : undefined)}
          >
            <option value="">Nenhuma</option>
            {funcao.opcoes.map(({ id, nome, ordem, nivel }) => (
              <option key={id} value={id} disabled={nivel > bastiao.nivel}>
                {ordem ? `${ordem}: ${nome.toLowerCase()}` : nome}
                {nivel > bastiao.nivel ? ` (nível ${nivel})` : ''}
              </option>
            ))}
          </Select>
          {opcao && ordem && (
            <>
              <CamposDaOrdem
                campos={opcao.campos}
                valores={ordem.valores ?? {}}
                guardados={bastiao.estado.guardados ?? []}
                onChange={(valores) => onChange({ ...ordem, valores })}
              />
              {opcao.aviso && <p className="text-sm text-suave">{opcao.aviso}</p>}
              <Combinado ordem={ordem} onChange={onChange} />
            </>
          )}
        </>
      )}
    </li>
  );
}

/** Custo e prazo do livro, a menos que o Mestre combine outros. */
function Combinado({ ordem, onChange }: { ordem: Rascunho; onChange: (ordem: Rascunho) => void }) {
  const ligado = ordem.custo_pc != null;
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
      <label className="flex min-h-9 items-center gap-2">
        <input
          type="checkbox"
          className="size-4 accent-destaque"
          checked={ligado}
          onChange={() => onChange({ ...ordem, custo_pc: ligado ? null : 0, dias: ligado ? null : 7 })}
        />
        Custo e prazo combinados com o Mestre
      </label>
      {ligado && (
        <>
          <label className="flex items-center gap-2">
            PO
            <NumberInput className="w-24" max={1_000_000} value={ordem.custo_pc! / 100} onCommit={(po) => onChange({ ...ordem, custo_pc: po * 100 })} />
          </label>
          <label className="flex items-center gap-2">
            Dias
            <NumberInput className="w-20" min={1} max={365} value={ordem.dias ?? 7} onCommit={(dias) => onChange({ ...ordem, dias })} />
          </label>
        </>
      )}
    </div>
  );
}
