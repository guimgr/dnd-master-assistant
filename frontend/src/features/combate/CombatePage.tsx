import { ChevronRight, Dices, Play, Plus, Redo2, Undo2 } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { useNavigate, useParams } from 'react-router-dom';

import { Button, ConfirmDialog, Dialog, ErrorMessage, Loading, PageHeader, Panel } from '@/components/ui';
import type { CombateDetalhe } from '@/types';
import { Adicionar } from './Adicionar';
import { descreverSituacao } from './CombatesPage';
import { CombateProvider, naOrdem, useCombateAberto } from './contexto';
import { MesaDeDados } from './Dados';
import type { Jogada } from './dados-jogadas';
import { EfeitoForm } from './EfeitoForm';
import { Golpe } from './Golpe';
import { Iniciativa } from './Iniciativa';
import { Linha } from './Linha';
import { Painel } from './Painel';
import { Provisao } from './Provisao';
import { useCombate, useExcluirCombate, useRestaurarCombate } from './queries';

export function CombatePage() {
  const { id = '' } = useParams();
  const { data, error, isPending, refetch } = useCombate(id);
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  if (data.excluido_em) return <NaLixeira combate={data} />;
  return (
    <CombateProvider key={id} combate={data}>
      <Mesa />
    </CombateProvider>
  );
}

function NaLixeira({ combate }: { combate: CombateDetalhe }) {
  const restaurar = useRestaurarCombate();
  return (
    <>
      <PageHeader title={combate.nome} />
      <Panel>
        <p className="mb-4">Este combate está na lixeira.</p>
        {restaurar.error && <ErrorMessage error={restaurar.error} />}
        <Button disabled={restaurar.isPending} onClick={() => restaurar.mutate(combate.id)}>
          Restaurar
        </Button>
      </Panel>
    </>
  );
}

type Janela = 'adicionar' | 'iniciativa' | 'efeito' | 'encerrar' | 'excluir';

function Mesa() {
  const { combate, agir, agirEEsperar, gravando, erro } = useCombateAberto();
  const { batalha, dificuldade, avisos } = combate;
  const [janela, setJanela] = useState<Janela | null>(null);
  const [escolhido, setEscolhido] = useState<string | null>(null);
  const [marcados, setMarcados] = useState<string[]>([]);
  const [valor, setValor] = useState('');
  const [jogadas, setJogadas] = useState<Jogada[]>([]);
  const excluir = useExcluirCombate();
  const navigate = useNavigate();

  const fila = naOrdem(combate);
  // Sem escolha, o painel acompanha o turno.
  const aberto = fila.find(({ id }) => id === escolhido) ?? fila.find(({ id }) => id === batalha.vez) ?? fila[0];
  const daVez = fila.find(({ id }) => id === batalha.vez);
  // Só quem está marcado: o dado de dano fica no painel do atacante, que não é o alvo.
  const alvos = fila.filter(({ id }) => marcados.includes(id));
  const semIniciativa = fila.some(({ iniciativa, morto }) => iniciativa === null && !morto);
  const preparando = batalha.situacao === 'preparacao';
  const encerrado = batalha.situacao === 'encerrado';
  const fechar = () => setJanela(null);
  const registrar = (jogada: Jogada) => setJogadas((antes) => [jogada, ...antes].slice(0, 6));

  return (
    <>
      <PageHeader title={combate.nome}>
        {!encerrado && (
          <Button onClick={() => setJanela('adicionar')}>
            <Plus aria-hidden className="size-4" /> Adicionar
          </Button>
        )}
        {!encerrado && fila.length > 0 && (
          <Button variant={preparando && semIniciativa ? 'principal' : 'secundario'} onClick={() => setJanela('iniciativa')}>
            <Dices aria-hidden className="size-4" /> Iniciativa
          </Button>
        )}
        {batalha.situacao === 'andamento' && <Button onClick={() => setJanela('encerrar')}>Encerrar</Button>}
        {!(batalha.situacao === 'andamento') && (
          <Button variant="perigo" onClick={() => setJanela('excluir')}>
            Excluir
          </Button>
        )}
      </PageHeader>

      <div className="sticky top-0 z-10 mb-4 flex flex-wrap items-center gap-2 rounded-lg border border-borda bg-painel p-3 shadow-sm">
        <p role="status" className="min-w-40 flex-1">
          {daVez ? (
            <>
              <span className="text-suave">Rodada {batalha.rodada}.</span> Turno de <strong>{daVez.nome}</strong>
            </>
          ) : (
            descreverSituacao(batalha)
          )}
        </p>
        <Button aria-label="Desfazer" title="Desfazer" className="px-3" disabled={!combate.pode_desfazer || gravando} onClick={() => agir('desfazer')}>
          <Undo2 aria-hidden className="size-4" />
        </Button>
        <Button aria-label="Refazer" title="Refazer" className="px-3" disabled={!combate.pode_refazer || gravando} onClick={() => agir('refazer')}>
          <Redo2 aria-hidden className="size-4" />
        </Button>
        {preparando && fila.length > 0 && (
          <Button variant="principal" disabled={semIniciativa || gravando} onClick={() => agir({ tipo: 'comecar' })}>
            <Play aria-hidden className="size-4" /> Começar
          </Button>
        )}
        {batalha.situacao === 'andamento' && (
          <Button
            variant="principal"
            disabled={gravando}
            onClick={() => {
              setEscolhido(null);
              agir({ tipo: 'passar_turno' });
            }}
          >
            Próximo turno <ChevronRight aria-hidden className="size-4" />
          </Button>
        )}
      </div>

      <div className="mb-4 space-y-3 empty:hidden">
        {erro && <ErrorMessage error={erro} />}
        {avisos.map((aviso) => (
          <p key={aviso} role="alert" className="rounded-md border border-destaque bg-painel p-3">
            {aviso}
          </p>
        ))}
      </div>

      {fila.length === 0 ? (
        <Panel>
          <p className="mb-4 text-suave">
            Comece escolhendo quem vai lutar: personagens com ficha, criaturas dos livros ou criaturas que você digita.
          </p>
          <Button variant="principal" onClick={() => setJanela('adicionar')}>
            <Plus aria-hidden className="size-4" /> Adicionar participantes
          </Button>
        </Panel>
      ) : (
        <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_22rem]">
          <div className="min-w-0 space-y-6">
            <section aria-label="Ordem do combate">
              <div className="mb-2 flex min-h-9 flex-wrap items-center justify-between gap-2 text-sm">
                <h2 className="text-lg">Ordem</h2>
                {marcados.length > 0 && (
                  <button type="button" className="underline" onClick={() => setMarcados([])}>
                    Desmarcar todos
                  </button>
                )}
              </div>
              <ol className="space-y-2">
                {fila.map((item) => (
                  <Linha
                    key={item.id}
                    item={item}
                    aberto={item.id === aberto?.id}
                    marcado={marcados.includes(item.id)}
                    onOpen={() => setEscolhido(item.id)}
                    onMark={(marcado) =>
                      setMarcados(marcado ? [...marcados, item.id] : marcados.filter((id) => id !== item.id))
                    }
                  />
                ))}
              </ol>
            </section>
            {(preparando || encerrado) && (
              <Panel title="Dificuldade">
                <Provisao dificuldade={dificuldade} />
              </Panel>
            )}
            <Historico />
          </div>
          <div className="min-w-0 space-y-6">
            {!encerrado && (
              <Golpe
                alvos={alvos}
                valor={valor}
                onValor={setValor}
                onEfeito={() => setJanela('efeito')}
                onDone={() => setMarcados([])}
              />
            )}
            {aberto && (
              <Painel
                key={aberto.id}
                item={aberto}
                onRoll={(jogada, tipo) => {
                  registrar(jogada);
                  if (tipo === 'dano') setValor(String(jogada.total));
                }}
              />
            )}
            <MesaDeDados jogadas={jogadas} onRoll={registrar} />
          </div>
        </div>
      )}

      <Dialog title="Adicionar ao combate" open={janela === 'adicionar'} onClose={fechar} wide>
        <Adicionar onClose={fechar} />
      </Dialog>
      <Dialog title="Iniciativa" open={janela === 'iniciativa'} onClose={fechar} wide>
        <Iniciativa onClose={fechar} />
      </Dialog>
      <Dialog title="Aplicar condição ou efeito" open={janela === 'efeito'} onClose={fechar}>
        <EfeitoForm
          alvos={alvos}
          onClose={fechar}
          onDone={() => {
            setMarcados([]);
            fechar();
          }}
        />
      </Dialog>
      <ConfirmDialog
        title="Encerrar o combate?"
        confirmLabel="Encerrar"
        open={janela === 'encerrar'}
        pending={gravando}
        error={null}
        onConfirm={() => agirEEsperar({ tipo: 'encerrar' }).then(fechar, fechar)}
        onClose={fechar}
      >
        <p>As fichas ficam como estão agora. Se mudar de ideia, use Desfazer.</p>
      </ConfirmDialog>
      <ConfirmDialog
        title="Mover para a lixeira?"
        confirmLabel="Mover para a lixeira"
        open={janela === 'excluir'}
        pending={excluir.isPending}
        error={excluir.error}
        onConfirm={() => excluir.mutate(combate.id, { onSuccess: () => navigate('/combate') })}
        onClose={fechar}
      >
        <p>Você poderá restaurar “{combate.nome}” depois. As fichas não mudam.</p>
      </ConfirmDialog>
    </>
  );
}

function Historico() {
  const { combate, agir } = useCombateAberto();
  const [texto, setTexto] = useState('');
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (!texto.trim()) return;
    agir({ tipo: 'anotar', texto });
    setTexto('');
  };
  return (
    <Panel title="Histórico">
      <form onSubmit={submit} className="mb-3 flex gap-2">
        <input
          aria-label="Anotar no histórico"
          placeholder="Anotar o que aconteceu"
          maxLength={500}
          value={texto}
          onChange={(event) => setTexto(event.target.value)}
          className="min-h-10 w-full min-w-0 rounded-md border border-borda bg-fundo px-3"
        />
        <Button type="submit" disabled={!texto.trim()}>
          Anotar
        </Button>
      </form>
      <ol tabIndex={0} aria-label="Histórico" className="max-h-80 space-y-1 overflow-y-auto text-sm">
        {combate.historico.toReversed().flatMap(({ sequencia, linhas }) =>
          linhas.toReversed().map((linha, index) => (
            <li
              key={`${sequencia}-${index}`}
              className={/^Rodada \d+\.$/.test(linha) ? 'pt-2 font-semibold text-destaque' : ''}
            >
              {linha}
            </li>
          )),
        )}
      </ol>
    </Panel>
  );
}
