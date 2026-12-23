import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { Link } from 'react-router-dom';

import { Button, ErrorMessage, NumberInput, Panel, Select } from '@/components/ui';
import { NomeDoLivro } from '@/features/personagens/partes';
import { tituloDaSessao } from '@/features/sessoes/ListaSessoes';
import { useSessoes } from '@/features/sessoes/queries';
import { api } from '@/services/api';
import { formatNumber } from '@/services/formato';
import type { GerarTesouro, Tesouro } from '@/types';
import { Oficial } from './Oficial';

const TEMAS = { Arcanos: 'Arcano', Bélicos: 'Bélico', Utilitários: 'Utilitário', Religiosos: 'Religioso' };

export function Tesouros() {
  const [pedido, setPedido] = useState<Required<GerarTesouro>>({
    tipo: 'covil', nd: 1, criaturas: 1, media: false, nivel: 1, tema: null,
  });
  const gerar = useMutation({ mutationFn: api.sorteios.tesouro });
  const mudar = (campos: Partial<typeof pedido>) => setPedido({ ...pedido, ...campos });
  const covil = pedido.tipo === 'covil';
  return (
    <Panel title="Gerar tesouro">
      <div className="space-y-4">
        <div className="flex flex-wrap items-end gap-4">
          <Select label="Tesouro" value={pedido.tipo} onChange={(event) => mudar({ tipo: event.target.value as GerarTesouro['tipo'] })}>
            <option value="covil">De covil</option>
            <option value="individual">Com as criaturas</option>
          </Select>
          <Numero label={covil ? 'ND de quem guarda' : 'ND das criaturas'} min={0} max={30} value={pedido.nd} onCommit={(nd) => mudar({ nd })} />
          {covil ? (
            <>
              <Numero label="Nível do grupo" min={1} max={20} value={pedido.nivel} onCommit={(nivel) => mudar({ nivel })} />
              <Select label="Tema dos itens" value={pedido.tema ?? ''} onChange={(event) => mudar({ tema: (event.target.value || null) as typeof pedido.tema })}>
                <option value="">Sortear</option>
                {Object.entries(TEMAS).map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </Select>
            </>
          ) : (
            <Numero label="Quantas criaturas" min={1} max={100} value={pedido.criaturas} onCommit={(criaturas) => mudar({ criaturas })} />
          )}
        </div>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" className="size-4 accent-destaque" checked={pedido.media} onChange={(event) => mudar({ media: event.target.checked })} />
          Usar a média do livro para o dinheiro
        </label>
        <Button variant="principal" disabled={gerar.isPending} onClick={() => gerar.mutate(pedido)}>
          {gerar.data ? 'Gerar outro' : 'Gerar'}
        </Button>
        {!covil && (
          <p className="text-sm text-suave">Para uma recompensa de busca, gere um tesouro de covil com o ND igual ao nível do grupo.</p>
        )}
        {gerar.error && <ErrorMessage error={gerar.error} />}
        {gerar.data && <Resultado key={gerar.submittedAt} tesouro={gerar.data} />}
      </div>
    </Panel>
  );
}

const Numero = ({ label, ...props }: { label: string } & Parameters<typeof NumberInput>[0]) => (
  <label className="space-y-1.5 text-sm font-medium">
    <span className="block">{label}</span>
    <NumberInput className="w-24" {...props} />
  </label>
);

export function emTexto({ dinheiro, itens }: Tesouro) {
  return [`${formatNumber(dinheiro.total)} ${dinheiro.moeda}`, ...itens.map(({ texto }) => texto)];
}

function Resultado({ tesouro }: { tesouro: Tesouro }) {
  const { dinheiro, itens, quantos_itens: quantos } = tesouro;
  return (
    <div aria-live="polite" className="space-y-4 border-t border-borda pt-4">
      <div>
        <p className="text-2xl font-semibold">
          {formatNumber(dinheiro.total)} {dinheiro.moeda}
        </p>
        <p className="mb-1 text-sm text-suave">
          {dinheiro.jogada
            ? `${dinheiro.jogada.expressao}: ${dinheiro.jogada.dados.join(', ')}`
            : 'Média do livro'}
          {dinheiro.criaturas > 1 && `, vezes ${dinheiro.criaturas} criaturas`}
        </p>
        <Oficial referencia={dinheiro.ref} />
        <p className="mt-2 text-sm text-suave">
          Pode estar em moedas, barras, pedras preciosas ou objetos de arte.{' '}
          <Link to="?aba=tabelas" className="text-destaque underline">
            Sortear as peças
          </Link>
        </p>
      </div>
      {quantos && (
        <div>
          <h3 className="font-medium">
            {quantos.total === 0 ? 'Nenhum item mágico' : quantos.total === 1 ? '1 item mágico' : `${quantos.total} itens mágicos`}
          </h3>
          <p className="text-sm text-suave">
            {quantos.expressao}: {quantos.dados.join(', ')}
          </p>
          <ul className="divide-y divide-borda">
            {itens.map((item, index) => (
              <li key={index} className="py-2">
                <NomeDoLivro nome={item.texto} chave={item.chave} />
                <p className="text-sm text-suave">
                  {item.raridade} ({item.raridade_d100}), {TEMAS[item.tema as keyof typeof TEMAS]}
                  {item.tema_d4 ? ` (${item.tema_d4})` : ''}, item {item.item_d100}. Referência da raridade:{' '}
                  {formatNumber(item.valor_po)} PO.
                </p>
              </li>
            ))}
          </ul>
          {itens.length > 0 && (
            <p className="text-sm text-suave">
              Consumíveis valem metade, menos pergaminhos de magia. Some o preço da arma ou armadura comum, se houver.
            </p>
          )}
        </div>
      )}
      <Guardar tesouro={tesouro} />
    </div>
  );
}

function Guardar({ tesouro }: { tesouro: Tesouro }) {
  const client = useQueryClient();
  const { data } = useSessoes({});
  const [sessao, setSessao] = useState('');
  const planejadas = data?.filter(({ situacao }) => situacao === 'planejada') ?? [];
  const gravar = useMutation({
    mutationFn: async () => {
      const { dados } = await api.sessoes.abrir(sessao);
      const novas = emTexto(tesouro).map((texto) => ({ id: crypto.randomUUID(), texto, feito: false }));
      return api.sessoes.editar(sessao, { recompensas: [...dados.recompensas, ...novas] });
    },
    onSuccess: (nova) => client.setQueryData(['sessoes', 'detalhe', nova.id], nova),
  });
  if (!planejadas.length) return null;
  return (
    <div className="space-y-3 rounded-md border border-borda p-3">
      <div className="flex flex-wrap items-end gap-3">
        <Select label="Guardar nas recompensas de" value={sessao} onChange={(event) => setSessao(event.target.value)}>
          <option value="">Escolha a sessão…</option>
          {planejadas.map((item) => (
            <option key={item.id} value={item.id}>
              {item.campanha}, {tituloDaSessao(item)}
            </option>
          ))}
        </Select>
        <Button disabled={!sessao || gravar.isPending || gravar.isSuccess} onClick={() => gravar.mutate()}>
          {gravar.isSuccess ? 'Guardado' : 'Guardar'}
        </Button>
        {gravar.isSuccess && (
          <Link to={`/sessoes/${gravar.data.id}`} className="self-center text-sm text-destaque underline">
            Abrir a sessão
          </Link>
        )}
      </div>
      {gravar.error && <ErrorMessage error={gravar.error} />}
    </div>
  );
}
