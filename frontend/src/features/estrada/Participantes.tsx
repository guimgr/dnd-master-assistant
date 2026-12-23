import { Plus, Trash2 } from 'lucide-react';
import { useState, type FormEvent } from 'react';

import { Button, Dialog, ErrorMessage, Field, Numero, Panel, Select } from '@/components/ui';
import { usePersonagens } from '@/features/personagens/queries';
import { api } from '@/services/api';
import { formatNumber } from '@/services/formato';
import type { Corredor, CorredorAgora, CorredorEditar, CorredorNovo, PerseguicaoDetalhe } from '@/types';
import { useMudar } from './queries';

const SITUACOES = {
  ativo: 'Na perseguição',
  alcancada: 'Foi alcançada',
  escapou: 'Escapou',
  desistiu: 'Desistiu',
  fora: 'Saiu',
};
const ATRIBUTOS = ['Força', 'Destreza', 'Constituição', 'Inteligência', 'Sabedoria', 'Carisma'] as const;

export function Participantes({ perseguicao }: { perseguicao: PerseguicaoDetalhe }) {
  const [adicionando, setAdicionando] = useState(false);
  const corredores = new Map((perseguicao.estado.corredores ?? []).map((item) => [item.id, item]));
  const maior = Math.max(1, ...[...corredores.values()].map(({ posicao }) => posicao));
  return (
    <Panel title="Quem corre">
      <ul className="mb-3 divide-y divide-borda">
        {perseguicao.ordem.map((agora) => (
          <Linha key={agora.id} perseguicao={perseguicao} corredor={corredores.get(agora.id)!} agora={agora} maior={maior} />
        ))}
      </ul>
      <Button onClick={() => setAdicionando(true)}>
        <Plus aria-hidden className="size-4" /> Participante
      </Button>
      <Dialog title="Entrar na perseguição" open={adicionando} onClose={() => setAdicionando(false)}>
        <Novo perseguicao={perseguicao} onClose={() => setAdicionando(false)} />
      </Dialog>
    </Panel>
  );
}

function Linha({ perseguicao, corredor, agora, maior }: { perseguicao: PerseguicaoDetalhe; corredor: Corredor; agora: CorredorAgora; maior: number }) {
  const editar = useMudar('perseguicoes', (data: CorredorEditar) => api.perseguicoes.editarParticipante(perseguicao.id, corredor.id, data));
  const retirar = useMudar('perseguicoes', () => api.perseguicoes.retirar(perseguicao.id, corredor.id));
  const erro = editar.error ?? retirar.error;
  const presa = corredor.lado === 'presa';
  const ativo = corredor.situacao === 'ativo';
  const exaustao = corredor.exaustao + corredor.exaustao_inicial;
  return (
    <li className={`space-y-2 py-3 ${ativo ? '' : 'text-suave'}`}>
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="font-medium break-words">
            {corredor.nome}
            {perseguicao.da_vez === corredor.id && <span className="ml-2 text-sm font-normal text-destaque">na vez</span>}
          </p>
          <p className="text-sm text-suave">
            {[
              presa ? 'Presa' : 'Perseguidor',
              `Iniciativa ${corredor.iniciativa}`,
              agora.alvo && `${formatNumber(agora.distancia!)} m de ${agora.alvo}`,
              exaustao > 0 && `Exaustão ${exaustao}`,
              agora.complicacao && `Complicação: ${agora.complicacao.nome}`,
            ]
              .filter(Boolean)
              .join(' · ')}
          </p>
        </div>
        <Button aria-label={`Retirar ${corredor.nome}`} className="px-2.5" disabled={retirar.isPending} onClick={() => retirar.mutate(undefined)}>
          <Trash2 aria-hidden className="size-4" />
        </Button>
      </div>
      <div aria-hidden className="relative h-2 rounded-full bg-borda/50">
        <span
          className={`absolute top-1/2 size-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-destaque ${presa ? 'bg-destaque' : 'bg-painel'}`}
          style={{ left: `${2 + (corredor.posicao / maior) * 96}%` }}
        />
      </div>
      <div className="flex flex-wrap items-end gap-4">
        <Numero label="Posição (m)" decimais={1} max={10_000} value={corredor.posicao} onChange={(posicao) => editar.mutate({ posicao })} />
        <div className="min-w-40">
          <Select
            label="Situação"
            value={corredor.situacao}
            disabled={perseguicao.estado.fase === 'encerrada' || editar.isPending}
            onChange={(event) => editar.mutate({ situacao: event.target.value as CorredorEditar['situacao'] })}
          >
            {Object.entries(SITUACOES).map(([id, nome]) => (
              <option key={id} value={id}>
                {nome}
              </option>
            ))}
          </Select>
        </div>
      </div>
      {erro && <ErrorMessage error={erro} />}
    </li>
  );
}

function Novo({ perseguicao, onClose }: { perseguicao: PerseguicaoDetalhe; onClose: () => void }) {
  const { data: personagens } = usePersonagens();
  const entrar = useMudar('perseguicoes', (data: CorredorNovo) => api.perseguicoes.entrar(perseguicao.id, data));
  const presentes = new Set(perseguicao.estado.corredores?.map(({ personagem_id }) => personagem_id));
  const [quem, setQuem] = useState('');
  const [iniciativa, setIniciativa] = useState('');
  const [dados, setDados] = useState<CorredorNovo>({ lado: 'presa', nome: '', posicao: 0 });
  const mudar = (campos: Partial<CorredorNovo>) => setDados((atual) => ({ ...atual, ...campos }));
  const enviar = (event: FormEvent) => {
    event.preventDefault();
    const jogada = iniciativa.trim() ? Number(iniciativa) : null;
    entrar.mutate(
      quem
        ? { personagem_id: quem, lado: dados.lado, posicao: dados.posicao, iniciativa: jogada }
        : { ...dados, constituicao: dados.constituicao ?? 0, iniciativa: jogada },
      { onSuccess: onClose },
    );
  };
  return (
    <form onSubmit={enviar} className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <Select label="Quem" value={quem} onChange={(event) => setQuem(event.target.value)}>
          <option value="">Outra criatura</option>
          {personagens
            ?.filter(({ id }) => !presentes.has(id))
            .map(({ id, nome }) => (
              <option key={id} value={id}>
                {nome}
              </option>
            ))}
        </Select>
        <Select label="Lado" value={dados.lado} onChange={(event) => mudar({ lado: event.target.value as CorredorNovo['lado'] })}>
          <option value="presa">Presa, foge</option>
          <option value="perseguidor">Perseguidor</option>
        </Select>
      </div>
      {!quem && <Field label="Nome" required maxLength={120} value={dados.nome} onChange={(event) => mudar({ nome: event.target.value })} />}
      <div className="flex flex-wrap items-end gap-4">
        <Numero label="Posição (m)" decimais={1} max={10_000} value={dados.posicao ?? 0} onChange={(posicao) => mudar({ posicao })} />
        <label className="space-y-1.5 text-sm font-medium">
          <span className="block">Iniciativa</span>
          <input
            type="number"
            min={-20}
            max={100}
            placeholder="O app joga"
            className="min-h-10 w-32 rounded-md border border-borda bg-painel px-2 py-1 text-center font-normal"
            value={iniciativa}
            onChange={(event) => setIniciativa(event.target.value)}
          />
        </label>
        {!quem && (
          <>
            <Numero label="Bônus de Iniciativa" min={-20} max={40} value={dados.bonus_iniciativa ?? 0} onChange={(bonus_iniciativa) => mudar({ bonus_iniciativa })} />
            <Numero label="Metros por turno" decimais={1} min={0.5} max={1000} value={dados.deslocamento ?? 9} onChange={(deslocamento) => mudar({ deslocamento })} />
            <Numero label="Furtividade" min={-20} max={40} value={dados.furtividade ?? 0} onChange={(furtividade) => mudar({ furtividade })} />
            <Numero label="Percepção Passiva" max={60} value={dados.percepcao_passiva ?? 10} onChange={(percepcao_passiva) => mudar({ percepcao_passiva })} />
            <Numero label="Mod. de Constituição" min={-5} max={10} value={dados.constituicao ?? 0} onChange={(constituicao) => mudar({ constituicao })} />
          </>
        )}
      </div>
      <p className="text-sm text-suave">A posição conta do ponto de partida. A presa começa na frente: 30 m, por exemplo.</p>
      {quem ? (
        <p className="text-sm text-suave">Os outros números vêm da ficha.</p>
      ) : (
        <details>
          <summary className="cursor-pointer text-sm font-medium">Bônus de salvaguarda</summary>
          <div className="mt-3 flex flex-wrap gap-4">
            {ATRIBUTOS.map((atributo) => (
              <Numero
                key={atributo}
                label={atributo}
                min={-20}
                max={40}
                value={dados.salvaguardas?.[atributo] ?? 0}
                onChange={(valor) => mudar({ salvaguardas: { ...dados.salvaguardas, [atributo]: valor } })}
              />
            ))}
          </div>
        </details>
      )}
      {entrar.error && <ErrorMessage error={entrar.error} />}
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancelar</Button>
        <Button type="submit" variant="principal" disabled={entrar.isPending || (!quem && !dados.nome?.trim())}>
          Entrar
        </Button>
      </div>
    </form>
  );
}
