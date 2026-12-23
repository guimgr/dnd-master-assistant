import { useState } from 'react';

import { Button, CampoSalvo, ErrorMessage, Marca, Numero, Panel, Select } from '@/components/ui';
import { api } from '@/services/api';
import { formatNumber } from '@/services/formato';
import type { AndamentoDoEstagio, Estagio, EstagioEditar, TesteDeViagem, ViagemDetalhe } from '@/types';
import { useMudar } from './queries';

const RITMOS = ['Lento', 'Normal', 'Rápido'] as const;
const MOVIMENTOS = { ritmo: 'A pé ou montado', especial: 'Voo ou magia', veiculo: 'Veículo ou embarcação' };
const DESAFIOS = {
  orientar: { nome: 'Orientação', pericia: 'Sobrevivência' },
  forragear: { nome: 'Forragear', pericia: 'Sobrevivência' },
  procurar: { nome: 'Procurar', pericia: 'Percepção' },
  rastrear: { nome: 'Rastrear', pericia: 'Sobrevivência' },
};
type Desafio = keyof typeof DESAFIOS;

export function EstagioDaViagem({
  viagem,
  estagio,
  andamento,
  numero,
}: {
  viagem: ViagemDetalhe;
  estagio: Estagio;
  andamento: AndamentoDoEstagio;
  numero: number;
}) {
  const editar = useMudar('viagens', (data: EstagioEditar) => api.viagens.editarEstagio(viagem.id, estagio.id, data));
  const retirar = useMudar('viagens', () => api.viagens.retirarEstagio(viagem.id, estagio.id));
  const agir = useMudar('viagens', (acao: 'clima' | 'distancia' | 'concluir') => api.viagens.acao(viagem.id, estagio.id, acao));
  const erro = editar.error ?? retirar.error ?? agir.error;
  const trecho = [estagio.inicio, estagio.fim].filter(Boolean).join(' até ');
  const duracao = `${formatNumber(estagio.distancia_km)} km em ${formatNumber(andamento.dias)} ${andamento.dias === 1 ? 'dia' : 'dias'} (${formatNumber(andamento.horas)} h)`;

  if (estagio.concluido) {
    return (
      <Panel title={`${numero}. ${trecho || 'Estágio'}`}>
        <p className="mb-2 text-sm text-suave">
          Concluído · {estagio.terreno} · {duracao}
        </p>
        <Registro linhas={estagio.registro} />
        {estagio.notas && <p className="mt-2 text-sm whitespace-pre-wrap">{estagio.notas}</p>}
        {erro && <ErrorMessage error={erro} />}
        <Button className="mt-3" disabled={editar.isPending} onClick={() => editar.mutate({ concluido: false })}>
          Reabrir
        </Button>
        <p className="mt-2 text-sm text-suave">Reabrir não devolve a comida e a água gastas.</p>
      </Panel>
    );
  }
  return (
    <Panel title={`${numero}. ${trecho || 'Estágio'}`}>
      <div className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <CampoSalvo label="Começa em" valor={estagio.inicio} onSalvar={(inicio) => editar.mutate({ inicio })} />
          <CampoSalvo label="Termina em" valor={estagio.fim} onSalvar={(fim) => editar.mutate({ fim })} />
          <Select label="Terreno" value={estagio.terreno} onChange={(event) => editar.mutate({ terreno: event.target.value as EstagioEditar['terreno'] })}>
            {viagem.terrenos.map(({ nome, ritmo }) => (
              <option key={nome} value={nome}>
                {nome}, {ritmo ? `até ${ritmo.toLowerCase()}` : 'depende do veículo'}
              </option>
            ))}
          </Select>
          <Select label="Como viajam" value={estagio.movimento} onChange={(event) => editar.mutate({ movimento: event.target.value as EstagioEditar['movimento'] })}>
            {Object.entries(MOVIMENTOS).map(([id, nome]) => (
              <option key={id} value={id}>
                {nome}
              </option>
            ))}
          </Select>
        </div>
        <div className="flex flex-wrap items-end gap-4">
          <Numero label="Distância (km)" decimais={1} max={100_000} value={estagio.distancia_km} onChange={(distancia_km) => editar.mutate({ distancia_km })} />
          <Numero label="Horas por dia" min={1} max={24} value={estagio.horas_por_dia} onChange={(horas_por_dia) => editar.mutate({ horas_por_dia })} />
          {estagio.movimento === 'especial' && (
            <Numero label="Metros por turno" decimais={1} min={0.5} max={1000} value={estagio.deslocamento} onChange={(deslocamento) => editar.mutate({ deslocamento })} />
          )}
          {estagio.movimento === 'veiculo' ? (
            <Numero label="Km por hora" decimais={1} min={0.1} max={1000} value={estagio.km_h} onChange={(km_h) => editar.mutate({ km_h })} />
          ) : (
            <div className="min-w-32">
              <Select label="Ritmo" value={estagio.ritmo} onChange={(event) => editar.mutate({ ritmo: event.target.value as EstagioEditar['ritmo'] })}>
                {RITMOS.map((ritmo) => (
                  <option key={ritmo}>{ritmo}</option>
                ))}
              </Select>
            </div>
          )}
        </div>
        {estagio.movimento === 'veiculo' && (
          <p className="text-sm text-suave">A velocidade de cada embarcação está em Equipamentos (Jogador, p. 230).</p>
        )}
        <div className="flex flex-wrap gap-x-6">
          {estagio.movimento === 'ritmo' && (
            <>
              <Marca checked={estagio.estrada_boa} onChange={(estrada_boa) => editar.mutate({ estrada_boa })}>
                Estrada boa
              </Marca>
              <Marca checked={estagio.viajante_lento} onChange={(viajante_lento) => editar.mutate({ viajante_lento })}>
                Alguém com metade do deslocamento
              </Marca>
              <Marca checked={estagio.altitude_elevada} onChange={(altitude_elevada) => editar.mutate({ altitude_elevada })}>
                3.000 metros de altitude ou mais
              </Marca>
              {estagio.terreno === 'Ártico' && (
                <Marca checked={estagio.equipamento_artico} onChange={(equipamento_artico) => editar.mutate({ equipamento_artico })}>
                  Esquis ou outro equipamento de neve
                </Marca>
              )}
            </>
          )}
          {estagio.movimento === 'especial' && (
            <Marca checked={estagio.ignora_terreno} onChange={(ignora_terreno) => editar.mutate({ ignora_terreno })}>
              Voa ou ignora terreno difícil
            </Marca>
          )}
        </div>

        <div aria-live="polite" className="rounded-md border border-borda p-3 text-sm">
          <p className="font-medium">
            {duracao}, a {formatNumber(andamento.km_por_dia)} km por dia
          </p>
          {(estagio.atraso_pct > 0 || estagio.atraso_horas > 0) && (
            <p>Já conta o atraso{estagio.atraso_pct > 0 && ` de ${estagio.atraso_pct}% por se perder`}.</p>
          )}
          {andamento.cds_prolongada.length > 0 && (
            <p>
              Viagem prolongada: ao fim de cada hora extra, salvaguarda de Constituição CD {andamento.cds_prolongada.join(', ')}, ou 1 nível de
              Exaustão (Mestre, p. 38).
            </p>
          )}
          {andamento.avisos.map((aviso) => (
            <p key={aviso} className="text-suave">
              {aviso}
            </p>
          ))}
        </div>

        <Clima estagio={estagio} onSortear={() => agir.mutate('clima')} ocupado={agir.isPending} />
        <Teste viagem={viagem} estagio={estagio} andamento={andamento} />
        <div className="flex flex-wrap items-end gap-4">
          <Numero label="Atraso (horas)" decimais={1} max={10_000} value={estagio.atraso_horas} onChange={(atraso_horas) => editar.mutate({ atraso_horas })} />
          <Numero label="Atraso (%)" max={1000} value={estagio.atraso_pct} onChange={(atraso_pct) => editar.mutate({ atraso_pct })} />
          <Button disabled={agir.isPending} onClick={() => agir.mutate('distancia')}>
            Distância de encontro, {andamento.encontro}
          </Button>
        </div>
        <CampoSalvo label="Desafios e anotações" multiline={2} valor={estagio.notas} onSalvar={(notas) => editar.mutate({ notas })} />
        <Registro linhas={estagio.registro} />
        {erro && <ErrorMessage error={erro} />}
        <div className="flex flex-wrap gap-2">
          <Button variant="principal" disabled={agir.isPending || !estagio.distancia_km} onClick={() => agir.mutate('concluir')}>
            Concluir estágio
          </Button>
          <Button variant="perigo" disabled={retirar.isPending} onClick={() => retirar.mutate(undefined)}>
            Retirar
          </Button>
        </div>
      </div>
    </Panel>
  );
}

const Clima = ({ estagio, onSortear, ocupado }: { estagio: Estagio; onSortear: () => void; ocupado: boolean }) => (
  <div className="flex flex-wrap items-center gap-3 text-sm">
    <Button disabled={ocupado} onClick={onSortear}>
      {estagio.clima ? 'Sortear outro clima' : 'Sortear clima'}
    </Button>
    {estagio.clima && (
      <p aria-live="polite">
        {estagio.clima.temperatura} · Vento: {estagio.clima.vento.toLowerCase()} · Chuva ou neve: {estagio.clima.precipitacao.toLowerCase()}
      </p>
    )}
  </div>
);

function Teste({ viagem, estagio, andamento }: { viagem: ViagemDetalhe; estagio: Estagio; andamento: AndamentoDoEstagio }) {
  const [desafio, setDesafio] = useState<Desafio>('orientar');
  const [quem, setQuem] = useState('');
  const [vantagem, setVantagem] = useState(0);
  const [total, setTotal] = useState('');
  const testar = useMudar('viagens', (data: TesteDeViagem) => api.viagens.testar(viagem.id, estagio.id, data));
  if (viagem.viajantes.length === 0) return <p className="text-sm text-suave">Adicione viajantes para fazer os testes do estágio.</p>;
  const viajante = quem || viagem.viajantes[0]!.id;
  return (
    <form
      className="space-y-3 rounded-md border border-borda p-3"
      onSubmit={(event) => {
        event.preventDefault();
        testar.mutate(
          { desafio, viajante_id: viajante, vantagem, total: total.trim() ? Number(total) : null },
          { onSuccess: () => setTotal('') },
        );
      }}
    >
      <div className="grid gap-3 sm:grid-cols-2">
        <Select label="Teste" value={desafio} onChange={(event) => setDesafio(event.target.value as Desafio)}>
          {Object.entries(DESAFIOS).map(([id, { nome, pericia }]) => (
            <option key={id} value={id}>
              {nome}: {pericia}, CD {andamento.cds[id]}
            </option>
          ))}
        </Select>
        <Select label="Quem faz" value={viajante} onChange={(event) => setQuem(event.target.value)}>
          {viagem.viajantes.map(({ id, nome }) => (
            <option key={id} value={id}>
              {nome}
            </option>
          ))}
        </Select>
        <Select
          label="Vantagem"
          hint="A do ritmo e a da chuva já entram."
          value={vantagem}
          onChange={(event) => setVantagem(Number(event.target.value))}
        >
          <option value={0}>Nenhuma outra</option>
          <option value={1}>Vantagem, como a de Ajudar</option>
          <option value={-1}>Desvantagem</option>
        </Select>
        <ResultadoDaMesa value={total} onChange={setTotal} />
      </div>
      {testar.error && <ErrorMessage error={testar.error} />}
      <Button type="submit" disabled={testar.isPending}>
        Fazer o teste
      </Button>
    </form>
  );
}

export const ResultadoDaMesa = ({ value, onChange }: { value: string; onChange: (valor: string) => void }) => (
  <label className="space-y-1.5 text-sm font-medium">
    <span className="block">Total de quem jogou na mesa</span>
    <input
      type="number"
      min={-20}
      max={100}
      placeholder="Vazio: o aplicativo joga"
      className="min-h-10 w-full rounded-md border border-borda bg-painel px-3 py-2 text-base font-normal"
      value={value}
      onChange={(event) => onChange(event.target.value)}
    />
  </label>
);

const Registro = ({ linhas }: { linhas?: string[] }) =>
  linhas && linhas.length > 0 ? (
    <ul aria-label="O que aconteceu" aria-live="polite" className="space-y-1 border-l-2 border-destaque pl-3 text-sm">
      {linhas.map((linha, index) => (
        <li key={index}>{linha}</li>
      ))}
    </ul>
  ) : null;
