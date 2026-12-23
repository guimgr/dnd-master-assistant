import { ChevronLeft, ChevronRight, Eye, Plus } from 'lucide-react';
import { useState } from 'react';

import { Button, Dialog, ErrorMessage, Field, Loading, Marca, Numero, Panel } from '@/components/ui';
import { api } from '@/services/api';
import { plural } from '@/services/formato';
import type { AvancarCalendario, CalendarioDetalhe, CalendarioEditar, CalendarioCriar, DataDoCalendario } from '@/types';
import { EscolherData } from './EscolherData';
import { Estrutura } from './Estrutura';
import { MarcoForm } from './MarcoForm';
import { Aconteceu } from './PassarDias';
import { useCalendario, useMudarCalendario, type Mes } from './queries';

type MarcoVisto = CalendarioDetalhe['marcos'][number];
/** Um dia para marcar, ou uma data já marcada. */
type Editando = { data: DataDoCalendario } | { visto: MarcoVisto } | null;

export function Calendario({ campanhaId }: { campanhaId: string }) {
  const [mes, setMes] = useState<Mes>();
  const { data, error, isPending, refetch } = useCalendario(campanhaId, mes);
  const [editando, setEditando] = useState<Editando>(null);
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  if (!data) return <Criar campanhaId={campanhaId} />;
  return (
    <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_22rem]">
      <div className="space-y-6">
        <MesDoCalendario detalhe={data} onMes={setMes} onDia={(numero) => setEditando({ data: { ano: data.mes.ano, periodo: data.mes.periodo, numero } })} />
        <Marcadas detalhe={data} onNova={() => setEditando({ data: data.hoje.data })} onAbrir={(visto) => setEditando({ visto })} />
      </div>
      <div className="space-y-6">
        <Hoje campanhaId={campanhaId} detalhe={data} onPassou={() => setMes(undefined)} />
        <Proximas detalhe={data} />
        <Registro detalhe={data} />
        <Ajustes campanhaId={campanhaId} detalhe={data} />
      </div>
      <Dialog title={editando && 'visto' in editando ? 'Data marcada' : 'Marcar data'} open={editando !== null} onClose={() => setEditando(null)}>
        {editando && (
          <MarcoForm
            campanhaId={campanhaId}
            detalhe={data}
            visto={'visto' in editando ? editando.visto : undefined}
            data={'visto' in editando ? editando.visto.data : editando.data}
            onClose={() => setEditando(null)}
          />
        )}
      </Dialog>
    </div>
  );
}

function Criar({ campanhaId }: { campanhaId: string }) {
  const [ano, setAno] = useState(1);
  const criar = useMudarCalendario(campanhaId, (data: CalendarioCriar) => api.calendario.criar(campanhaId, data));
  const opcoes = [
    ['greyhawk', 'De Greyhawk', '12 meses de 28 dias, 4 festivais, estações e 2 luas (Mestre, p. 145 e 146).'],
    ['comum', 'Comum', 'De janeiro a dezembro, com 365 dias. Não é do livro, que sugere nomes conhecidos por serem mais fáceis (Mestre, p. 145).'],
  ] as const;
  return (
    <Panel title="Calendário da campanha">
      <div className="space-y-4">
        <p>Escolha por onde começar. Depois você pode mudar meses, dias da semana, estações e luas.</p>
        <div>
          <Numero label="Ano em que a campanha começa" max={99_999} value={ano} onChange={setAno} />
        </div>
        <ul className="grid gap-3 sm:grid-cols-2">
          {opcoes.map(([modelo, nome, texto]) => (
            <li key={modelo} className="space-y-3 rounded-md border border-borda p-4">
              <h3 className="font-medium">{nome}</h3>
              <p className="text-sm text-suave">{texto}</p>
              <Button disabled={criar.isPending} onClick={() => criar.mutate({ modelo, ano })}>
                Usar este
              </Button>
            </li>
          ))}
        </ul>
        {criar.error && <ErrorMessage error={criar.error} />}
      </div>
    </Panel>
  );
}

function MesDoCalendario({ detalhe, onMes, onDia }: { detalhe: CalendarioDetalhe; onMes: (mes?: Mes) => void; onDia: (numero: number) => void }) {
  const { mes, calendario, hoje } = detalhe;
  const mudar = (passo: number) => {
    const total = calendario.periodos.length;
    const posicao = mes.ano * total + mes.periodo + passo;
    if (posicao >= 0) onMes({ ano: Math.floor(posicao / total), periodo: posicao % total });
  };
  // Festivais ficam fora da semana: os dias só vão em fila.
  const semana = mes.comeca_em === null ? [] : calendario.semana;
  const colunas = semana.length || 6;
  return (
    <Panel>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg">
          {mes.nome}, ano {mes.ano}
        </h2>
        <div className="flex gap-2">
          <Button className="px-2.5" aria-label="Mês anterior" onClick={() => mudar(-1)}>
            <ChevronLeft aria-hidden className="size-4" />
          </Button>
          <Button onClick={() => onMes(undefined)}>Hoje</Button>
          <Button className="px-2.5" aria-label="Próximo mês" onClick={() => mudar(1)}>
            <ChevronRight aria-hidden className="size-4" />
          </Button>
        </div>
      </div>
      <div className="overflow-x-auto">
        <div className="grid gap-1" style={{ gridTemplateColumns: `repeat(${colunas}, minmax(${colunas > 8 ? '3rem' : '0'}, 1fr))` }}>
          {semana.map((nome, index) => (
            <span key={index} title={nome} className="truncate text-center text-xs text-suave">
              {nome}
            </span>
          ))}
          {mes.dias.map(({ dia, numero, marcos, luas }, index) => (
            <button
              key={dia}
              type="button"
              aria-label={[`Marcar algo em ${numero} de ${mes.nome}`, ...marcos, ...luas.map(({ nome, fase }) => `${nome} ${fase?.toLowerCase()}`)].join(', ')}
              aria-current={dia === hoje.dia ? 'date' : undefined}
              onClick={() => onDia(numero)}
              style={index === 0 && mes.comeca_em !== null ? { gridColumnStart: mes.comeca_em + 1 } : undefined}
              className={`flex min-h-14 min-w-0 flex-col items-start gap-0.5 rounded border p-1.5 text-left text-xs hover:border-destaque sm:min-h-20 ${
                dia === hoje.dia ? 'border-destaque ring-1 ring-destaque' : 'border-borda'
              } ${dia < hoje.dia ? 'text-suave' : ''}`}
            >
              <span className="flex w-full justify-between">
                <span className={`text-sm ${dia === hoje.dia ? 'font-semibold text-destaque' : ''}`}>{numero}</span>
                <span>{luas.map(({ fase }) => (fase === 'Cheia' ? '○' : '●')).join('')}</span>
              </span>
              {marcos.slice(0, 2).map((titulo, i) => (
                <span key={i} className="hidden w-full truncate rounded bg-destaque px-1 text-sobre-destaque sm:block">
                  {titulo}
                </span>
              ))}
              {marcos.length > 2 && <span className="hidden sm:block">mais {marcos.length - 2}</span>}
              {marcos.length > 0 && <span className="size-2 rounded-full bg-destaque sm:hidden" />}
            </button>
          ))}
        </div>
      </div>
      <p className="mt-3 text-sm text-suave">
        Clique em um dia para marcar algo.{calendario.luas?.some(({ cheia }) => cheia !== null) && ' ○ lua cheia, ● lua nova.'}
      </p>
    </Panel>
  );
}

function Hoje({ campanhaId, detalhe, onPassou }: { campanhaId: string; detalhe: CalendarioDetalhe; onPassou: () => void }) {
  const [dias, setDias] = useState(1);
  const [motivo, setMotivo] = useState('');
  const passar = useMudarCalendario(campanhaId, (data: AvancarCalendario) => api.calendario.avancar(campanhaId, data));
  const avancar = (quantos: number) =>
    passar.mutate(
      { dias: quantos, motivo },
      {
        onSuccess: () => {
          setMotivo('');
          onPassou();
        },
      },
    );
  const { hoje } = detalhe;
  return (
    <Panel title="Hoje">
      <div className="space-y-3">
        <div>
          <p className="text-lg">{hoje.texto}</p>
          <p className="text-sm text-suave">{[hoje.semana, hoje.estacao].filter(Boolean).join(' · ')}</p>
          <ul className="text-sm text-suave">
            {hoje.luas.map(({ nome, fase }) => (
              <li key={nome}>
                {nome}: {fase?.toLowerCase() ?? 'diga um dia de lua cheia em Ajustes'}
              </li>
            ))}
          </ul>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button disabled={passar.isPending} onClick={() => avancar(1)}>
            Passar 1 dia
          </Button>
          <Button disabled={passar.isPending} onClick={() => avancar(7)}>
            7 dias
          </Button>
        </div>
        <Field label="Motivo (opcional)" maxLength={120} value={motivo} onChange={(event) => setMotivo(event.target.value)} />
        <div className="flex flex-wrap items-end gap-3">
          <Numero label="Quantos dias" min={-36_500} max={36_500} value={dias} onChange={setDias} />
          <Button disabled={passar.isPending || !dias} onClick={() => avancar(dias)}>
            {dias < 0 ? 'Voltar no tempo' : 'Passar'}
          </Button>
        </div>
        {passar.error && <ErrorMessage error={passar.error} />}
        {passar.data && passar.data.hoje.dia === hoje.dia && passar.data.aconteceu.length > 0 && <Aconteceu detalhe={passar.data} />}
      </div>
    </Panel>
  );
}

const quando = (faltam: number) =>
  faltam < 0 ? 'acontecendo agora' : faltam === 0 ? 'hoje' : `em ${plural(faltam, 'dia', 'dias')}`;

const Proximas = ({ detalhe }: { detalhe: CalendarioDetalhe }) => (
  <Panel title="Próximas datas">
    {detalhe.proximos.length === 0 && <p className="text-suave">Nada marcado daqui em diante.</p>}
    <ul className="divide-y divide-borda">
      {detalhe.proximos.map(({ marco_id, titulo, texto, faltam }) => (
        <li key={marco_id} className="py-2">
          <p className="break-words">{titulo}</p>
          <p className="text-sm text-suave">
            {texto} · {quando(faltam)}
          </p>
        </li>
      ))}
    </ul>
  </Panel>
);

const Registro = ({ detalhe }: { detalhe: CalendarioDetalhe }) =>
  detalhe.registro.length > 0 && (
    <Panel title="Tempo que passou">
      <ul className="max-h-72 space-y-1 overflow-y-auto text-sm">
        {detalhe.registro.map(({ texto, dias, motivo }, index) => (
          <li key={index}>
            {dias < 0 ? `Voltou ${plural(-dias, 'dia', 'dias')}` : plural(dias, 'dia', 'dias')}, até {texto}
            {motivo && `: ${motivo}`}
          </li>
        ))}
      </ul>
    </Panel>
  );

const REPETE = { nunca: '', ano: 'todo ano', dias: '' };

const Marcadas = ({ detalhe, onNova, onAbrir }: { detalhe: CalendarioDetalhe; onNova: () => void; onAbrir: (visto: MarcoVisto) => void }) => (
  <Panel title="Datas marcadas">
    <Button onClick={onNova}>
      <Plus aria-hidden className="size-4" /> Marcar data
    </Button>
    <ul className="mt-3 divide-y divide-borda">
      {detalhe.marcos.map((visto) => {
        const { marco, texto, entidade } = visto;
        return (
          <li key={marco.id} className="flex items-start justify-between gap-3 py-2">
            <div className="min-w-0">
              <p className="flex items-center gap-2 break-words">
                <span className="min-w-0">{marco.titulo}</span>
                {marco.visivel && <Eye role="img" aria-label="Visível para os jogadores" className="size-4 shrink-0 text-suave" />}
              </p>
              <p className="text-sm text-suave">
                {[
                  texto,
                  marco.duracao > 1 && `dura ${marco.duracao} dias`,
                  marco.repete === 'dias' ? `a cada ${plural(marco.a_cada, 'dia', 'dias')}` : REPETE[marco.repete as 'nunca' | 'ano'],
                  entidade,
                ]
                  .filter(Boolean)
                  .join(' · ')}
              </p>
            </div>
            <Button aria-label={`Editar ${marco.titulo}`} onClick={() => onAbrir(visto)}>
              Editar
            </Button>
          </li>
        );
      })}
    </ul>
  </Panel>
);

function Ajustes({ campanhaId, detalhe }: { campanhaId: string; detalhe: CalendarioDetalhe }) {
  const [aberto, setAberto] = useState<'data' | 'estrutura' | null>(null);
  const [hoje, setHoje] = useState<DataDoCalendario>(detalhe.hoje.data);
  const editar = useMudarCalendario(campanhaId, (data: CalendarioEditar) => api.calendario.editar(campanhaId, data));
  const { calendario } = detalhe;
  return (
    <Panel title="Ajustes">
      <div className="space-y-3">
        <p className="text-sm text-suave">
          {calendario.nome}.{' '}
          {calendario.origem === 'greyhawk' ? 'Do Livro do Mestre, p. 145 e 146.' : 'Criado pela mesa, fora do livro.'}
        </p>
        <Marca checked={calendario.visivel} onChange={(visivel) => editar.mutate({ visivel })}>
          Mostrar a data de hoje aos jogadores
        </Marca>
        <div className="flex flex-wrap gap-2">
          <Button
            onClick={() => {
              setHoje(detalhe.hoje.data);
              setAberto('data');
            }}
          >
            Mudar a data de hoje
          </Button>
          <Button onClick={() => setAberto('estrutura')}>Meses, semana e luas</Button>
        </div>
        {editar.error && <ErrorMessage error={editar.error} />}
      </div>
      <Dialog title="Data de hoje" open={aberto === 'data'} onClose={() => setAberto(null)}>
        <div className="space-y-4">
          <EscolherData periodos={calendario.periodos} data={hoje} onChange={setHoje} />
          <div className="flex justify-end gap-2">
            <Button onClick={() => setAberto(null)}>Cancelar</Button>
            <Button variant="principal" disabled={editar.isPending} onClick={() => editar.mutate({ hoje }, { onSuccess: () => setAberto(null) })}>
              Salvar
            </Button>
          </div>
        </div>
      </Dialog>
      <Dialog title="Meses, semana e luas" wide open={aberto === 'estrutura'} onClose={() => setAberto(null)}>
        {aberto === 'estrutura' && <Estrutura campanhaId={campanhaId} detalhe={detalhe} onClose={() => setAberto(null)} />}
      </Dialog>
    </Panel>
  );
}
