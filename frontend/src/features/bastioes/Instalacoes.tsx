import { Plus } from 'lucide-react';
import { useState } from 'react';

import { Button, ConfirmDialog, Dialog, ErrorMessage, Field, NumberInput, Panel, Select } from '@/components/ui';
import { LerNoLivro } from '@/features/personagens/partes';
import { api } from '@/services/api';
import { formatPreco } from '@/services/dinheiro';
import { plural } from '@/services/formato';
import type { BastiaoDetalhe, FuncaoDaInstalacao, Instalacao, InstalacaoEditar, InstalacaoNova } from '@/types';
import { BASICAS, descreverEspecial, Requisito } from './BastioesPage';
import { useMudarBastiao } from './queries';

type Espaco = NonNullable<InstalacaoNova['espaco']>;
// Livro do Mestre, p. 335: PO e dias.
const CONSTRUIR: Record<Espaco, [number, number]> = { Apertado: [500, 20], Espaçoso: [1000, 45], Vasto: [3000, 125] };
const AMPLIAR: Record<string, string> = { Apertado: '500 PO e 25 dias', Espaçoso: '2.000 PO e 80 dias' };

export function Instalacoes({ bastiao }: { bastiao: BastiaoDetalhe }) {
  const [adicionando, setAdicionando] = useState<'especial' | 'basica' | null>(null);
  const { instalacoes, obras = [] } = bastiao.estado;
  const cancelar = useMudarBastiao((obra: string) => api.bastioes.cancelarObra(bastiao.id, obra));
  return (
    <div className="space-y-6">
      <Panel title={`Especiais, ${bastiao.especiais} de ${bastiao.total_de_especiais}`}>
        <ul className="space-y-3">
          {instalacoes.filter(({ chave }) => chave).map((item) => (
            <Cartao key={item.id} item={item} bastiao={bastiao} funcao={bastiao.funcoes.find((f) => f.instalacao_id === item.id)} />
          ))}
        </ul>
        <Button className="mt-4" onClick={() => setAdicionando('especial')}>
          <Plus aria-hidden className="size-4" /> Instalação especial
        </Button>
      </Panel>
      <Panel title="Básicas">
        <ul className="space-y-3">
          {instalacoes.filter(({ chave }) => !chave).map((item) => (
            <Cartao key={item.id} item={item} bastiao={bastiao} />
          ))}
        </ul>
        <Button className="mt-4" onClick={() => setAdicionando('basica')}>
          <Plus aria-hidden className="size-4" /> Instalação básica
        </Button>
      </Panel>
      {obras.length > 0 && (
        <Panel title="Obras em andamento">
          <ul className="divide-y divide-borda">
            {obras.map((obra) => (
              <li key={obra.id} className="flex flex-wrap items-center justify-between gap-3 py-2">
                <p>
                  {obra.nome}
                  {obra.quadrados ? `, ${plural(obra.quadrados, 'quadrado', 'quadrados')}` : ''}
                  {obra.tipo === 'ampliar' && `, para ${obra.espaco.toLowerCase()}`}
                  <span className="block text-sm text-suave">
                    Faltam {plural(obra.faltam, 'dia', 'dias')} de {obra.dias}
                  </span>
                </p>
                <Button disabled={cancelar.isPending} onClick={() => cancelar.mutate(obra.id)}>
                  Cancelar obra
                </Button>
              </li>
            ))}
          </ul>
          {cancelar.error && <ErrorMessage error={cancelar.error} />}
        </Panel>
      )}
      <Dialog wide title="Instalação especial" open={adicionando === 'especial'} onClose={() => setAdicionando(null)}>
        <NovaEspecial bastiao={bastiao} onClose={() => setAdicionando(null)} />
      </Dialog>
      <Dialog title="Instalação básica" open={adicionando === 'basica'} onClose={() => setAdicionando(null)}>
        <NovaBasica bastiao={bastiao} onClose={() => setAdicionando(null)} />
      </Dialog>
    </div>
  );
}

function Cartao({ item, bastiao, funcao }: { item: Instalacao; bastiao: BastiaoDetalhe; funcao?: FuncaoDaInstalacao }) {
  const [removendo, setRemovendo] = useState(false);
  const editar = useMudarBastiao((data: InstalacaoEditar) => api.bastioes.editarInstalacao(bastiao.id, item.id, data));
  const ampliar = useMudarBastiao(() => api.bastioes.ampliar(bastiao.id, item.id, true));
  const remover = useMudarBastiao(() => api.bastioes.removerInstalacao(bastiao.id, item.id));
  const preparo = funcao?.preparo;
  const emObras = bastiao.estado.obras?.some(({ instalacao_id }) => instalacao_id === item.id);
  const preco = funcao ? funcao.ampliar_pc && formatPreco(funcao.ampliar_pc) : AMPLIAR[item.espaco];
  const escolhidos = item.preparo ?? [];
  return (
    <li className="space-y-3 rounded-md border border-borda p-3">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h3 className="font-medium">{item.nome}</h3>
          <p className="text-sm text-suave">
            {[item.espaco, funcao && plural(item.contratados ?? 0, 'contratado', 'contratados'), item.abastecido && 'Abastecido', funcao?.fora_de_uso && 'Fora de uso neste turno']
              .filter(Boolean)
              .join(' · ')}
          </p>
        </div>
        {funcao?.ref && <LerNoLivro nome={item.nome} chave={item.chave!} />}
      </div>
      {preparo && (
        <div className="grid gap-3 sm:grid-cols-2">
          {Array.from({ length: preparo.quantas }, (_, index) => (
            <Select
              key={index}
              label={preparo.quantas > 1 ? `${preparo.rotulo} ${index + 1}` : preparo.rotulo}
              value={escolhidos[index] ?? ''}
              onChange={(event) => {
                const novos = [...escolhidos];
                novos[index] = event.target.value;
                editar.mutate({ preparo: novos.filter(Boolean) });
              }}
            >
              <option value="">Escolha…</option>
              {preparo.opcoes.map((opcao) => (
                <option key={opcao}>{opcao}</option>
              ))}
            </Select>
          ))}
        </div>
      )}
      <Texto label={funcao ? `Nome e história dos contratados de ${item.nome}` : `Anotações de ${item.nome}`} valor={item.notas ?? ''} onSalvar={(notas) => editar.mutate({ notas })} />
      {(editar.error ?? ampliar.error) && <ErrorMessage error={(editar.error ?? ampliar.error)!} />}
      <div className="flex flex-wrap gap-2">
        {preco && !emObras && (
          <Button disabled={ampliar.isPending} onClick={() => ampliar.mutate(undefined)}>
            Ampliar por {preco}
          </Button>
        )}
        <Button onClick={() => setRemovendo(true)}>Retirar</Button>
      </div>
      <ConfirmDialog
        title={`Retirar ${item.nome}?`}
        confirmLabel="Retirar"
        open={removendo}
        pending={remover.isPending}
        error={remover.error}
        onConfirm={() => remover.mutate(undefined)}
        onClose={() => setRemovendo(false)}
      >
        <p>
          {funcao
            ? 'Ao subir de nível, o personagem pode trocar uma instalação especial por outra (Mestre, p. 335). O trabalho em andamento e as escolhas dela se perdem.'
            : 'A instalação sai do bastião.'}
        </p>
      </ConfirmDialog>
    </li>
  );
}

/** Grava ao sair do campo. */
export function Texto({ label, valor, onSalvar }: { label: string; valor: string; onSalvar: (texto: string) => void }) {
  const [texto, setTexto] = useState(valor);
  return <Field label={label} multiline={2} value={texto} onChange={(event) => setTexto(event.target.value)} onBlur={() => texto !== valor && onSalvar(texto)} />;
}

function NovaEspecial({ bastiao, onClose }: { bastiao: BastiaoDetalhe; onClose: () => void }) {
  const [todas, setTodas] = useState(false);
  const adicionar = useMudarBastiao((chave: string) => api.bastioes.adicionar(bastiao.id, { chave }));
  const presentes = new Set(bastiao.estado.instalacoes.map(({ chave }) => chave));
  const itens = bastiao.disponiveis.filter((item) => todas || (item.atende !== false && (item.repetivel || !presentes.has(item.chave))));
  return (
    <div className="space-y-3">
      <label className="flex min-h-9 items-center gap-2 text-sm">
        <input type="checkbox" className="size-4 accent-destaque" checked={todas} onChange={(event) => setTodas(event.target.checked)} />
        Mostrar também as que o personagem não pode ter
      </label>
      {adicionar.error && <ErrorMessage error={adicionar.error} />}
      <ul className="max-h-[60vh] divide-y divide-borda overflow-y-auto rounded-md border border-borda">
        {itens.map((item) => (
          <li key={item.chave} className="flex items-center gap-2 px-3 py-2">
            <div className="min-w-0 flex-1">
              <p>{item.nome}</p>
              <p className="text-sm text-suave">{descreverEspecial(item)}</p>
              <Requisito item={item} />
            </div>
            <LerNoLivro nome={item.nome} chave={item.chave} />
            <Button aria-label={`Adicionar ${item.nome}`} disabled={adicionar.isPending} onClick={() => adicionar.mutate(item.chave, { onSuccess: onClose })}>
              Adicionar
            </Button>
          </li>
        ))}
      </ul>
    </div>
  );
}

function NovaBasica({ bastiao, onClose }: { bastiao: BastiaoDetalhe; onClose: () => void }) {
  const [nome, setNome] = useState(BASICAS[0]!);
  const [espaco, setEspaco] = useState<Espaco>('Apertado');
  const adicionar = useMudarBastiao((construir: boolean) => api.bastioes.adicionar(bastiao.id, { nome, espaco, construir }));
  const [po, dias] = CONSTRUIR[espaco];
  return (
    <div className="space-y-4">
      <Select label="Instalação" value={nome} onChange={(event) => setNome(event.target.value)}>
        {BASICAS.map((item) => (
          <option key={item}>{item}</option>
        ))}
      </Select>
      <Select label="Espaço" value={espaco} onChange={(event) => setEspaco(event.target.value as Espaco)}>
        {Object.keys(CONSTRUIR).map((item) => (
          <option key={item}>{item}</option>
        ))}
      </Select>
      {adicionar.error && <ErrorMessage error={adicionar.error} />}
      <div className="flex flex-wrap justify-end gap-2">
        <Button disabled={adicionar.isPending} onClick={() => adicionar.mutate(false, { onSuccess: onClose })}>
          Adicionar já pronta
        </Button>
        <Button variant="principal" disabled={adicionar.isPending} onClick={() => adicionar.mutate(true, { onSuccess: onClose })}>
          Construir: {po.toLocaleString('pt-BR')} PO e {dias} dias
        </Button>
      </div>
    </div>
  );
}

export function Muralha({ bastiao }: { bastiao: BastiaoDetalhe }) {
  const [quadrados, setQuadrados] = useState(1);
  const construir = useMudarBastiao(() => api.bastioes.muralha(bastiao.id, quadrados, true));
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <label className="flex items-center gap-2">
          Quadrados
          <NumberInput className="w-20" min={1} max={1000} value={quadrados} onCommit={setQuadrados} />
        </label>
        <Button disabled={construir.isPending} onClick={() => construir.mutate(undefined)}>
          Construir: {(quadrados * 250).toLocaleString('pt-BR')} PO e {quadrados * 10} dias
        </Button>
      </div>
      {construir.error && <ErrorMessage error={construir.error} />}
    </div>
  );
}
