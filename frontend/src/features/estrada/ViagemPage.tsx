import { Plus, Trash2 } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { useParams } from 'react-router-dom';

import { Button, CampoSalvo, Dialog, ErrorMessage, Field, Loading, Marca, Numero, Panel, Select } from '@/components/ui';
import { PassarNoCalendario } from '@/features/calendario/PassarDias';
import { usePersonagens } from '@/features/personagens/queries';
import { api } from '@/services/api';
import { formatNumber, formatSigned } from '@/services/formato';
import type { ViagemDetalhe, ViagemEditar, ViajanteNovo } from '@/types';
import { Cabecalho, NaLixeira } from './Cabecalho';
import { EstagioDaViagem } from './Estagio';
import { useMudar, useViagem } from './queries';

const TAMANHOS = ['Minúsculo', 'Pequeno', 'Médio', 'Grande', 'Enorme', 'Colossal'] as const;

export function ViagemPage() {
  const { id = '' } = useParams();
  const { data, error, isPending, refetch } = useViagem(id);
  const novo = useMudar('viagens', () => api.viagens.novoEstagio(id));
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  if (data.excluido_em) return <NaLixeira tipo="viagens" item={data} />;
  const estagios = data.estado.estagios ?? [];
  const km = estagios.reduce((soma, item) => soma + item.distancia_km, 0);
  const dias = data.andamentos.reduce((soma, item) => soma + item.dias, 0);
  const ultimo = estagios.findLastIndex(({ concluido }) => concluido);
  return (
    <>
      <Cabecalho tipo="viagens" item={data} />
      <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_22rem]">
        <div className="space-y-4">
          <p className="text-suave">
            Caminho todo: {formatNumber(km)} km em {formatNumber(dias)} {dias === 1 ? 'dia' : 'dias'} de viagem.
          </p>
          <ol className="space-y-4">
            {estagios.map((estagio, index) => (
              <li key={estagio.id}>
                <EstagioDaViagem viagem={data} estagio={estagio} andamento={data.andamentos[index]!} numero={index + 1} />
              </li>
            ))}
          </ol>
          {novo.error && <ErrorMessage error={novo.error} />}
          <Button disabled={novo.isPending} onClick={() => novo.mutate(undefined)}>
            <Plus aria-hidden className="size-4" /> Estágio
          </Button>
        </div>
        <div className="space-y-6">
          <Grupo viagem={data} />
          <Suprimentos viagem={data} />
          {data.campanha_id && ultimo >= 0 && (
            <PassarNoCalendario
              key={ultimo}
              campanhaId={data.campanha_id}
              dias={data.andamentos[ultimo]!.dias}
              motivo={`Viagem “${data.nome}”, estágio ${ultimo + 1}`.slice(0, 120)}
            />
          )}
        </div>
      </div>
    </>
  );
}

function Grupo({ viagem }: { viagem: ViagemDetalhe }) {
  const [adicionando, setAdicionando] = useState(false);
  const retirar = useMudar('viagens', (viajante: string) => api.viagens.retirarViajante(viagem.id, viajante));
  return (
    <Panel title="Quem viaja">
      {viagem.viajantes.length === 0 && <p className="mb-3 text-suave">Adicione os personagens e os animais do grupo.</p>}
      <ul className="mb-3 divide-y divide-borda">
        {viagem.viajantes.map((item) => (
          <li key={item.id} className="flex items-center justify-between gap-2 py-2">
            <div className="min-w-0">
              <p className="break-words">
                {item.quantidade > 1 && `${item.quantidade} × `}
                {item.nome}
              </p>
              <p className="text-sm text-suave">
                {item.tamanho} · Sobrevivência {formatSigned(item.sobrevivencia)} · Percepção {formatSigned(item.percepcao)}
              </p>
            </div>
            <Button aria-label={`Retirar ${item.nome}`} className="px-2.5" disabled={retirar.isPending} onClick={() => retirar.mutate(item.id)}>
              <Trash2 aria-hidden className="size-4" />
            </Button>
          </li>
        ))}
      </ul>
      {retirar.error && <ErrorMessage error={retirar.error} />}
      <Button onClick={() => setAdicionando(true)}>
        <Plus aria-hidden className="size-4" /> Viajante
      </Button>
      <Dialog title="Adicionar viajante" open={adicionando} onClose={() => setAdicionando(false)}>
        <NovoViajante viagem={viagem} onClose={() => setAdicionando(false)} />
      </Dialog>
    </Panel>
  );
}

function NovoViajante({ viagem, onClose }: { viagem: ViagemDetalhe; onClose: () => void }) {
  const { data: personagens } = usePersonagens();
  const adicionar = useMudar('viagens', (data: ViajanteNovo) => api.viagens.adicionarViajante(viagem.id, data));
  const [dados, setDados] = useState<Required<Omit<ViajanteNovo, 'personagem_id'>>>({
    nome: '', quantidade: 1, tamanho: 'Médio', sobrevivencia: 0, percepcao: 0, sabedoria: 0,
  });
  const presentes = new Set(viagem.viajantes.map(({ personagem_id }) => personagem_id));
  const livres = personagens?.filter(({ id }) => !presentes.has(id)) ?? [];
  const enviar = (event: FormEvent) => {
    event.preventDefault();
    adicionar.mutate(dados, { onSuccess: onClose });
  };
  return (
    <div className="space-y-5">
      {livres.length > 0 && (
        <div>
          <h3 className="mb-2 font-medium">Personagens</h3>
          <div className="flex flex-wrap gap-2">
            {livres.map(({ id, nome }) => (
              <Button key={id} disabled={adicionar.isPending} onClick={() => adicionar.mutate({ personagem_id: id })}>
                {nome}
              </Button>
            ))}
          </div>
        </div>
      )}
      <form onSubmit={enviar} className="space-y-3">
        <h3 className="font-medium">Outra criatura</h3>
        <Field label="Nome" required maxLength={120} value={dados.nome} onChange={(event) => setDados({ ...dados, nome: event.target.value })} />
        <Select
          label="Tamanho"
          hint="Define a comida e a água de cada dia."
          value={dados.tamanho}
          onChange={(event) => setDados({ ...dados, tamanho: event.target.value as typeof dados.tamanho })}
        >
          {TAMANHOS.map((tamanho) => (
            <option key={tamanho}>{tamanho}</option>
          ))}
        </Select>
        <div className="flex flex-wrap gap-4 text-sm">
          <Numero label="Quantas" min={1} max={1000} value={dados.quantidade} onChange={(quantidade) => setDados({ ...dados, quantidade })} />
          <Numero label="Sobrevivência" min={-20} max={40} value={dados.sobrevivencia} onChange={(sobrevivencia) => setDados({ ...dados, sobrevivencia })} />
          <Numero label="Percepção" min={-20} max={40} value={dados.percepcao} onChange={(percepcao) => setDados({ ...dados, percepcao })} />
          <Numero label="Mod. de Sabedoria" min={-20} max={40} value={dados.sabedoria} onChange={(sabedoria) => setDados({ ...dados, sabedoria })} />
        </div>
        {adicionar.error && <ErrorMessage error={adicionar.error} />}
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Fechar</Button>
          <Button type="submit" variant="principal" disabled={!dados.nome.trim() || adicionar.isPending}>
            Adicionar
          </Button>
        </div>
      </form>
    </div>
  );
}

function Suprimentos({ viagem }: { viagem: ViagemDetalhe }) {
  const editar = useMudar('viagens', (data: ViagemEditar) => api.viagens.editar(viagem.id, data));
  const { estado } = viagem;
  const duram = [
    [estado.comida_kg, viagem.comida_por_dia],
    [estado.agua_l, viagem.agua_por_dia],
  ].map(([tem, gasta]) => (gasta ? tem! / gasta : null));
  return (
    <Panel title="Comida e água">
      <div className="space-y-3">
        <Marca checked={estado.contar_suprimentos} onChange={(contar_suprimentos) => editar.mutate({ contar_suprimentos })}>
          Contar suprimentos
        </Marca>
        {estado.contar_suprimentos && (
          <>
            <div className="flex flex-wrap gap-4 text-sm">
              <Numero label="Comida (kg)" decimais={2} max={1_000_000} value={estado.comida_kg} onChange={(comida_kg) => editar.mutate({ comida_kg })} />
              <Numero label="Água (L)" decimais={2} max={1_000_000} value={estado.agua_l} onChange={(agua_l) => editar.mutate({ agua_l })} />
            </div>
            <p className="text-sm text-suave">
              O grupo gasta {formatNumber(viagem.comida_por_dia)} kg e {formatNumber(viagem.agua_por_dia)} L por dia
              {duram[0] !== null && ` (há comida para ${formatNumber(duram[0]!)} e água para ${formatNumber(duram[1]!)} dias)`}. Jogador,
              p. 366 e 367.
            </p>
          </>
        )}
        <CampoSalvo label="Anotações da viagem" multiline={3} valor={estado.notas} onSalvar={(notas) => editar.mutate({ notas })} />
        {editar.error && <ErrorMessage error={editar.error} />}
      </div>
    </Panel>
  );
}
