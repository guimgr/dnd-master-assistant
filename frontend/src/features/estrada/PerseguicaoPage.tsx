import { Undo2 } from 'lucide-react';
import { useState } from 'react';
import { useParams } from 'react-router-dom';

import { Button, ErrorMessage, Loading, Marca, Numero, Panel, Select } from '@/components/ui';
import { api } from '@/services/api';
import { formatNumber } from '@/services/formato';
import type { Corredor, CorredorAgora, FugaPedida, PerseguicaoDetalhe, PerseguicaoEditar, TurnoDePerseguicao } from '@/types';
import { Cabecalho, NaLixeira } from './Cabecalho';
import { ResultadoDaMesa } from './Estagio';
import { Participantes } from './Participantes';
import { useMudar, usePerseguicao } from './queries';

export function PerseguicaoPage() {
  const { id = '' } = useParams();
  const { data, error, isPending, refetch } = usePerseguicao(id);
  const desfazer = useMudar('perseguicoes', () => api.perseguicoes.desfazer(id));
  const editar = useMudar('perseguicoes', (dados: PerseguicaoEditar) => api.perseguicoes.editar(id, dados));
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  if (data.excluido_em) return <NaLixeira tipo="perseguicoes" item={data} />;
  const corredores = data.estado.corredores ?? [];
  const registro = data.estado.registro ?? [];
  const daVez = corredores.find(({ id }) => id === data.da_vez);
  const temOsDois = (['presa', 'perseguidor'] as const).every((lado) => corredores.some((c) => c.lado === lado && c.situacao === 'ativo'));
  return (
    <>
      <Cabecalho tipo="perseguicoes" item={data}>
        <Button disabled={!data.pode_desfazer || desfazer.isPending} onClick={() => desfazer.mutate(undefined)}>
          <Undo2 aria-hidden className="size-4" /> Desfazer
        </Button>
      </Cabecalho>
      {desfazer.error && <ErrorMessage error={desfazer.error} />}
      <div className="grid items-start gap-6 xl:grid-cols-2">
        <div className="space-y-6">
          {data.estado.fase === 'encerrada' ? (
            <Fim corredores={corredores} />
          ) : !temOsDois ? (
            <Panel title="Antes de começar">
              <p className="text-suave">Coloque pelo menos uma presa e um perseguidor, e a distância entre eles.</p>
            </Panel>
          ) : data.estado.fase === 'fuga' ? (
            <TentativaDeFuga key={data.estado.rodada} perseguicao={data} />
          ) : (
            daVez && <TurnoDe key={`${data.estado.rodada}-${daVez.id}`} perseguicao={data} corredor={daVez} agora={data.ordem.find(({ id }) => id === daVez.id)!} />
          )}
          <Panel title="O que aconteceu">
            {registro.length === 0 && <p className="text-suave">Nada ainda.</p>}
            <ol aria-live="polite" tabIndex={0} aria-label="O que aconteceu" className="max-h-80 space-y-1 overflow-y-auto text-sm">
              {registro.toReversed().map((linha, index) => (
                <li key={registro.length - index} className={index > 3 ? 'text-suave' : ''}>
                  {linha}
                </li>
              ))}
            </ol>
          </Panel>
        </div>
        <div className="space-y-6">
          <Participantes perseguicao={data} />
          <Panel title="Onde acontece">
            <Select
              label="Tabela de complicações"
              value={data.estado.ambiente}
              onChange={(event) => editar.mutate({ ambiente: event.target.value as PerseguicaoEditar['ambiente'] })}
            >
              <option value="urbana">Na cidade</option>
              <option value="natureza">Na natureza</option>
            </Select>
            <p className="mt-2 text-sm text-suave">
              Ao fim de cada turno, um d12 pode criar uma complicação para quem vem depois (Mestre, p. 90 e 91).
            </p>
            {editar.error && <ErrorMessage error={editar.error} />}
          </Panel>
        </div>
      </div>
    </>
  );
}

function TurnoDe({ perseguicao, corredor, agora }: { perseguicao: PerseguicaoDetalhe; corredor: Corredor; agora: CorredorAgora }) {
  const [corridas, setCorridas] = useState(1);
  const [resposta, setResposta] = useState('');
  const [total, setTotal] = useState('');
  const [metros, setMetros] = useState<number | null>(null);
  const jogar = useMudar('perseguicoes', (turno: TurnoDePerseguicao) => api.perseguicoes.turno(perseguicao.id, turno));
  const { complicacao } = agora;
  const pedeResposta = complicacao && complicacao.cd > 0;
  const alem = Math.max(0, corridas - agora.corridas_livres);
  const enviar = () =>
    jogar.mutate({
      corridas,
      metros,
      resposta: resposta || null,
      total: total.trim() && pedeResposta && resposta !== 'metros' ? Number(total) : null,
    });
  return (
    <Panel title={`Rodada ${perseguicao.estado.rodada}: ${corredor.nome}`}>
      <div className="space-y-4">
        <p className="text-sm text-suave">
          {corredor.lado === 'presa' ? 'Presa' : 'Perseguidor'} · {formatNumber(agora.metros)} m por turno
          {agora.alvo && ` · ${formatNumber(agora.distancia!)} m de ${agora.alvo}`}
          {perseguicao.lider === corredor.id && ' · Líder'}
        </p>
        {complicacao && (
          <div className="space-y-3 rounded-md border border-destaque p-3">
            <p className="font-medium">Complicação: {complicacao.nome}</p>
            {complicacao.lembrete && <p className="text-sm">{complicacao.lembrete}</p>}
            {pedeResposta && (
              <div className="grid gap-3 sm:grid-cols-2">
                <Select label="Como enfrenta" value={resposta} onChange={(event) => setResposta(event.target.value)}>
                  <option value="">Escolha…</option>
                  {complicacao.atributos.map((atributo) => (
                    <option key={atributo} value={atributo}>
                      Salvaguarda de {atributo}, CD {complicacao.cd}
                    </option>
                  ))}
                  {complicacao.evitar > 0 && <option value="metros">Gastar {formatNumber(complicacao.evitar)} m para evitar</option>}
                </Select>
                {resposta !== 'metros' && <ResultadoDaMesa value={total} onChange={setTotal} />}
              </div>
            )}
          </div>
        )}
        <fieldset>
          <legend className="mb-1.5 text-sm font-medium">Ações Correr neste turno</legend>
          <div className="flex flex-wrap gap-2">
            {[0, 1, 2, 3].map((vezes) => (
              <Button key={vezes} variant={corridas === vezes ? 'principal' : 'secundario'} aria-pressed={corridas === vezes} onClick={() => setCorridas(vezes)}>
                {vezes || 'Nenhuma'}
              </Button>
            ))}
          </div>
          <p className="mt-1.5 text-sm text-suave">
            Mais de uma só com uma característica que permita.{' '}
            {alem > 0
              ? 'Passa do limite: salvaguarda de Constituição CD 10 ou 1 nível de Exaustão.'
              : `Sem se cansar, ainda pode Correr ${agora.corridas_livres} ${agora.corridas_livres === 1 ? 'vez' : 'vezes'} (Mestre, p. 89).`}
          </p>
        </fieldset>
        <div className="flex flex-wrap items-end gap-4">
          <Marca checked={metros !== null} onChange={(ligado) => setMetros(ligado ? agora.metros : null)}>
            Andou outra distância
          </Marca>
          {metros !== null && <Numero label="Metros" decimais={1} max={10_000} value={metros} onChange={setMetros} />}
        </div>
        {jogar.error && <ErrorMessage error={jogar.error} />}
        <Button variant="principal" disabled={jogar.isPending || Boolean(pedeResposta && !resposta)} onClick={enviar}>
          Terminar o turno
        </Button>
      </div>
    </Panel>
  );
}

function TentativaDeFuga({ perseguicao }: { perseguicao: PerseguicaoDetalhe }) {
  const presas = (perseguicao.estado.corredores ?? []).filter((c) => c.lado === 'presa' && c.situacao === 'ativo');
  const [fugas, setFugas] = useState<Record<string, FugaPedida>>({});
  const tentar = useMudar('perseguicoes', () => api.perseguicoes.fuga(perseguicao.id, Object.values(fugas)));
  const lider = perseguicao.estado.corredores?.find(({ id }) => id === perseguicao.lider);
  return (
    <Panel title={`Fim da rodada ${perseguicao.estado.rodada}: a presa tenta escapar`}>
      <div className="space-y-4">
        <p className="text-sm text-suave">
          Furtividade contra a maior Percepção Passiva de quem persegue, que é {perseguicao.percepcao_do_grupo}. Empate não escapa (Mestre, p. 90).
        </p>
        {presas.map((presa) => {
          const fuga = fugas[presa.id] ?? { corredor_id: presa.id };
          const mudar = (campos: Partial<FugaPedida>) => setFugas({ ...fugas, [presa.id]: { ...fuga, ...campos } });
          return (
            <div key={presa.id} className="space-y-3 rounded-md border border-borda p-3">
              <h3 className="font-medium">{presa.nome}</h3>
              <Marca checked={fuga.a_vista ?? false} onChange={(a_vista) => mudar({ a_vista })}>
                Nunca saiu da vista de {lider?.nome ?? 'quem lidera'}: não escapa
              </Marca>
              {!fuga.a_vista && (
                <div className="grid gap-3 sm:grid-cols-2">
                  <Select label="O lugar" value={fuga.vantagem ?? 0} onChange={(event) => mudar({ vantagem: Number(event.target.value) })}>
                    <option value={0}>Comum</option>
                    <option value={1}>Movimentado ou com muito onde se esconder: Vantagem</option>
                    <option value={-1}>Vazio ou com pouco onde se esconder: Desvantagem</option>
                  </Select>
                  <ResultadoDaMesa value={fuga.total == null ? '' : String(fuga.total)} onChange={(total) => mudar({ total: total.trim() ? Number(total) : null })} />
                </div>
              )}
            </div>
          );
        })}
        {tentar.error && <ErrorMessage error={tentar.error} />}
        <Button variant="principal" disabled={tentar.isPending} onClick={() => tentar.mutate(undefined)}>
          Testar e começar a próxima rodada
        </Button>
      </div>
    </Panel>
  );
}

const Fim = ({ corredores }: { corredores: Corredor[] }) => {
  const cansados = corredores.filter(({ exaustao }) => exaustao > 0);
  return (
    <Panel title="A perseguição terminou">
      {cansados.length > 0 ? (
        <p>
          Exaustão ganha na corrida: {cansados.map(({ nome, exaustao }) => `${nome}, ${exaustao}`).join('; ')}. Anote na ficha. Ela sai com um Descanso
          Curto ou Longo (Mestre, p. 89).
        </p>
      ) : (
        <p>Ninguém ganhou Exaustão.</p>
      )}
    </Panel>
  );
};
