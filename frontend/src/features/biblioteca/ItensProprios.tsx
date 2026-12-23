import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Plus } from 'lucide-react';
import { useState, type FormEvent } from 'react';

import { Button, Dialog, ErrorMessage, Field, Loading, NumberInput, Panel, Select } from '@/components/ui';
import { NomeDoLivro } from '@/features/personagens/partes';
import { usePersonagens } from '@/features/personagens/queries';
import { api } from '@/services/api';
import type { ItemProprio, ItemProprioDados, ItemProprioGravar } from '@/types';
import { RARIDADES, useItensMagicos } from './ItensMagicosPage';

const CATEGORIAS = ['Anel', 'Arma', 'Armadura', 'Cajado', 'Cetro', 'Item maravilhoso', 'Pergaminho', 'Poção', 'Varinha'] as const;
const VAZIO: ItemProprioDados = {
  categoria: 'Item maravilhoso', raridade: 'Comum', sintonizacao: false, sintonizacao_requisito: '',
  cargas: 0, recarga: '', maldicao: '', descricao: '',
};

function useMudarItem<T>(mutationFn: (input: T) => Promise<unknown>) {
  const client = useQueryClient();
  return useMutation({ mutationFn, onSuccess: () => client.invalidateQueries({ queryKey: ['itens-proprios'] }) });
}

export function ItensProprios() {
  const [lixeira, setLixeira] = useState(false);
  const [editando, setEditando] = useState<ItemProprio | 'novo' | null>(null);
  const { data, error, isPending, refetch } = useQuery({
    queryKey: ['itens-proprios', lixeira],
    queryFn: () => api.itensMagicos.proprios(lixeira),
  });
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        {!lixeira && (
          <Button variant="principal" onClick={() => setEditando('novo')}>
            <Plus aria-hidden className="size-4" /> Criar item
          </Button>
        )}
        <Button onClick={() => setLixeira(!lixeira)}>{lixeira ? 'Voltar aos itens' : 'Lixeira'}</Button>
      </div>
      {isPending && <Loading />}
      {error && <ErrorMessage error={error} onRetry={refetch} />}
      {data?.length === 0 && (
        <p className="text-suave">{lixeira ? 'A lixeira está vazia.' : 'Nenhum item criado. Comece do zero ou de um item do livro.'}</p>
      )}
      <ul className="grid gap-4 lg:grid-cols-2">
        {data?.map((item) => (
          <li key={item.id} className="min-w-0">
            <Cartao item={item} onEditar={() => setEditando(item)} />
          </li>
        ))}
      </ul>
      <Dialog wide title={editando === 'novo' ? 'Criar item mágico' : 'Editar item mágico'} open={editando !== null} onClose={() => setEditando(null)}>
        <Formulario item={editando === 'novo' ? null : editando} onClose={() => setEditando(null)} />
      </Dialog>
    </div>
  );
}

function Cartao({ item, onEditar }: { item: ItemProprio; onEditar: () => void }) {
  const { dados } = item;
  const { data: personagens } = usePersonagens();
  const [para, setPara] = useState('');
  const client = useQueryClient();
  const excluir = useMudarItem(() => api.itensMagicos.excluir(item.id));
  const restaurar = useMudarItem(() => api.itensMagicos.restaurar(item.id));
  const entregar = useMutation({
    mutationFn: () => api.itensMagicos.entregar(item.id, para),
    onSuccess: () => client.invalidateQueries({ queryKey: ['personagens'] }),
  });
  const erro = excluir.error ?? restaurar.error ?? entregar.error;
  return (
    <Panel title={item.nome}>
      <div className="space-y-3">
        <p className="text-sm">
          <span className="mr-2 inline-block rounded border border-dashed border-suave px-1.5 py-0.5 text-xs text-suave">Homebrew</span>
          {[
            dados.categoria,
            dados.raridade,
            dados.sintonizacao && `Requer sintonização${dados.sintonizacao_requisito ? ` por ${dados.sintonizacao_requisito}` : ''}`,
          ]
            .filter(Boolean)
            .join(' · ')}
        </p>
        {item.derivado_de && (
          <p className="text-sm text-suave">
            Baseado em <NomeDoLivro nome={item.derivado_de_nome ?? ''} chave={item.derivado_de} />
          </p>
        )}
        {dados.descricao && <p className="whitespace-pre-wrap">{dados.descricao}</p>}
        {(dados.cargas ?? 0) > 0 && (
          <p className="text-sm">
            {dados.cargas} cargas. {dados.recarga}
          </p>
        )}
        {dados.maldicao && (
          <p className="text-sm whitespace-pre-wrap">
            <strong>Maldição.</strong> {dados.maldicao}
          </p>
        )}
        {erro && <ErrorMessage error={erro} />}
        {item.excluido_em ? (
          <Button disabled={restaurar.isPending} onClick={() => restaurar.mutate(undefined)}>
            Restaurar
          </Button>
        ) : (
          <>
            <div className="flex flex-wrap items-end gap-2">
              <Select
                label="Entregar a"
                value={para}
                onChange={(event) => {
                  setPara(event.target.value);
                  entregar.reset();
                }}
              >
                <option value="">Escolha…</option>
                {personagens?.map(({ id, nome }) => (
                  <option key={id} value={id}>
                    {nome}
                  </option>
                ))}
              </Select>
              <Button disabled={!para || entregar.isPending || entregar.isSuccess} onClick={() => entregar.mutate()}>
                {entregar.isSuccess ? 'Entregue' : 'Entregar'}
              </Button>
            </div>
            <p className="text-sm text-suave">Os efeitos não entram sozinhos na ficha. Use a aba Ajustes do personagem.</p>
            <div className="flex gap-2">
              <Button onClick={onEditar}>Editar</Button>
              <Button variant="perigo" disabled={excluir.isPending} onClick={() => excluir.mutate(undefined)}>
                Mover para a lixeira
              </Button>
            </div>
          </>
        )}
      </div>
    </Panel>
  );
}

function Formulario({ item, onClose }: { item: ItemProprio | null; onClose: () => void }) {
  const { data: doLivro } = useItensMagicos();
  const [nome, setNome] = useState(item?.nome ?? '');
  const [base, setBase] = useState(item?.derivado_de ?? '');
  const [dados, setDados] = useState<ItemProprioDados>({ ...VAZIO, ...item?.dados });
  const mudar = (campos: Partial<ItemProprioDados>) => setDados((atual) => ({ ...atual, ...campos }));
  const gravar = useMudarItem((data: ItemProprioGravar) => (item ? api.itensMagicos.editar(item.id, data) : api.itensMagicos.criar(data)));

  const usarBase = async (chave: string) => {
    setBase(chave);
    const original = doLivro?.find((outro) => outro.chave === chave);
    if (!original) return;
    const raridade = RARIDADES.find((r) => r === original.raridades[0]);
    mudar({
      categoria: CATEGORIAS.find((c) => c === original.categoria) ?? dados.categoria,
      raridade: raridade ?? dados.raridade,
      sintonizacao: original.sintonizacao,
      sintonizacao_requisito: original.sintonizacao_requisito ?? '',
    });
    if (!nome) setNome(`${original.nome} (variante)`);
  };

  const enviar = (event: FormEvent) => {
    event.preventDefault();
    gravar.mutate({ nome, dados, derivado_de: base || null }, { onSuccess: onClose });
  };

  return (
    <form onSubmit={enviar} className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <Select label="Baseado em um item do livro" hint="Copia a categoria, a raridade e a sintonização. O original não muda." value={base} onChange={(event) => usarBase(event.target.value)}>
          <option value="">Nenhum</option>
          {doLivro?.map(({ chave, nome }) => (
            <option key={chave} value={chave}>
              {nome}
            </option>
          ))}
        </Select>
        <Field label="Nome" required maxLength={120} value={nome} onChange={(event) => setNome(event.target.value)} />
        <Select label="Categoria" value={dados.categoria} onChange={(event) => mudar({ categoria: event.target.value as ItemProprioDados['categoria'] })}>
          {CATEGORIAS.map((valor) => (
            <option key={valor}>{valor}</option>
          ))}
        </Select>
        <Select label="Raridade" value={dados.raridade} onChange={(event) => mudar({ raridade: event.target.value as ItemProprioDados['raridade'] })}>
          {RARIDADES.map((valor) => (
            <option key={valor}>{valor}</option>
          ))}
        </Select>
      </div>
      <label className="flex min-h-9 items-center gap-2 text-sm">
        <input type="checkbox" className="size-4 accent-destaque" checked={dados.sintonizacao} onChange={(event) => mudar({ sintonizacao: event.target.checked })} />
        Requer sintonização
      </label>
      {dados.sintonizacao && (
        <Field label="Quem pode se sintonizar" maxLength={120} value={dados.sintonizacao_requisito} onChange={(event) => mudar({ sintonizacao_requisito: event.target.value })} />
      )}
      <Field label="Descrição e efeitos" multiline={5} value={dados.descricao} onChange={(event) => mudar({ descricao: event.target.value })} />
      <div className="flex flex-wrap items-end gap-4">
        <label className="space-y-1.5 text-sm font-medium">
          <span className="block">Cargas</span>
          <NumberInput className="w-24" max={1000} value={dados.cargas ?? 0} onCommit={(cargas) => mudar({ cargas })} />
        </label>
        {(dados.cargas ?? 0) > 0 && <Field label="Como recarrega" maxLength={120} value={dados.recarga} onChange={(event) => mudar({ recarga: event.target.value })} />}
      </div>
      <Field label="Maldição (só o mestre deve saber antes da hora)" multiline={2} value={dados.maldicao} onChange={(event) => mudar({ maldicao: event.target.value })} />
      {gravar.error && <ErrorMessage error={gravar.error} />}
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancelar</Button>
        <Button type="submit" variant="principal" disabled={!nome.trim() || gravar.isPending}>
          Salvar
        </Button>
      </div>
    </form>
  );
}
