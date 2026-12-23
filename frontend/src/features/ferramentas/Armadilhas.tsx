import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Plus } from 'lucide-react';
import { useState, type FormEvent } from 'react';

import { Button, Dialog, ErrorMessage, Field, Loading, Marca, Numero, Panel, Select } from '@/components/ui';
import { jogar } from '@/features/combate/dados-jogadas';
import { LerNoLivro } from '@/features/personagens/partes';
import { api } from '@/services/api';
import { formatSigned } from '@/services/formato';
import type { ArmadilhaDados, ArmadilhaGravar, ArmadilhaPropria, PerigoDoLivro, PerigosLista } from '@/types';
import { Oficial } from './Oficial';

const TIPOS = { armadilha: 'Armadilhas', perigo: 'Perigos', veneno: 'Venenos', contagio: 'Contágios' };
type Tipo = keyof typeof TIPOS;
const ATRIBUTOS = ['Força', 'Destreza', 'Constituição', 'Inteligência', 'Sabedoria', 'Carisma'] as const;
const VAZIA: ArmadilhaDados = {
  gravidade: 'incômoda', nivel_minimo: 1, nivel_maximo: 4, gatilho: '', duracao: 'Instantânea', resolucao: 'salvaguarda',
  atributo: 'Destreza', cd: 11, ataque: 4, dano: '1d10', tipo_dano: '', metade: true, efeito: '', detectar: '',
};

const useProprias = (lixeira: boolean) =>
  useQuery({ queryKey: ['armadilhas', 'proprias', lixeira], queryFn: () => api.armadilhas.proprias(lixeira) });

function useMudarArmadilha<T>(mutationFn: (input: T) => Promise<unknown>) {
  const client = useQueryClient();
  return useMutation({ mutationFn, onSuccess: () => client.invalidateQueries({ queryKey: ['armadilhas', 'proprias'] }) });
}

export function Armadilhas() {
  const { data, error, isPending, refetch } = useQuery({ queryKey: ['armadilhas', 'livro'], queryFn: api.armadilhas.doLivro, staleTime: Infinity });
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  return (
    <div className="grid items-start gap-6 xl:grid-cols-2">
      <DoLivro itens={data.itens} />
      <DaMesa livro={data} />
    </div>
  );
}

function DoLivro({ itens }: { itens: PerigoDoLivro[] }) {
  const [tipo, setTipo] = useState<Tipo>('armadilha');
  const [nivel, setNivel] = useState('');
  const doTipo = itens.filter((item) => item.tipo === tipo);
  const comNivel = tipo === 'armadilha' || tipo === 'perigo';
  const visiveis = doTipo.filter(
    ({ gravidades }) => !nivel || !comNivel || gravidades?.some((g) => Number(nivel) >= g.nivel_minimo && Number(nivel) <= g.nivel_maximo),
  );
  return (
    <Panel title="Do Livro do Mestre">
      <div className="mb-3 grid gap-3 sm:grid-cols-2">
        <Select label="Tipo" value={tipo} onChange={(event) => setTipo(event.target.value as Tipo)}>
          {Object.entries(TIPOS).map(([id, nome]) => (
            <option key={id} value={id}>
              {nome}
            </option>
          ))}
        </Select>
        {comNivel && (
          <Select label="Nível do grupo" value={nivel} onChange={(event) => setNivel(event.target.value)}>
            <option value="">Todos</option>
            {Array.from({ length: 20 }, (_, i) => (
              <option key={i} value={i + 1}>
                {i + 1}
              </option>
            ))}
          </Select>
        )}
      </div>
      {itens.length === 0 && <p className="text-suave">Importe o Livro do Mestre para ver as armadilhas e os perigos.</p>}
      {itens.length > 0 && visiveis.length === 0 && (
        <p className="text-suave">Nenhum exemplo do livro é para este nível. Muitos trazem no texto como subir de nível: escolha Todos para ler.</p>
      )}
      <ul className="divide-y divide-borda">
        {visiveis.map((item) => (
          <li key={item.chave} className="flex items-start justify-between gap-2 py-2">
            <div className="min-w-0">
              <p>{item.nome}</p>
              <p className="text-sm text-suave">
                {[...(item.gravidades ?? []).map(descreverGravidade), `p. ${item.ref.pagina}`].join(' · ')}
              </p>
              {item.detalhe && <p className="text-sm">{item.detalhe}</p>}
            </div>
            <LerNoLivro nome={item.nome} chave={item.chave} />
          </li>
        ))}
      </ul>
    </Panel>
  );
}

const descreverGravidade = ({ gravidade, nivel_minimo, nivel_maximo }: { gravidade: string; nivel_minimo: number; nivel_maximo: number }) =>
  `${gravidade[0]!.toUpperCase()}${gravidade.slice(1)}, níveis ${nivel_minimo} a ${nivel_maximo}`;

function DaMesa({ livro }: { livro: PerigosLista }) {
  const [lixeira, setLixeira] = useState(false);
  const [editando, setEditando] = useState<ArmadilhaPropria | 'nova' | null>(null);
  const { data, error, refetch } = useProprias(lixeira);
  return (
    <Panel title="Criadas pela mesa">
      <div className="mb-3 flex flex-wrap gap-2">
        {!lixeira && (
          <Button variant="principal" onClick={() => setEditando('nova')}>
            <Plus aria-hidden className="size-4" /> Criar armadilha
          </Button>
        )}
        <Button onClick={() => setLixeira(!lixeira)}>{lixeira ? 'Voltar às armadilhas' : 'Lixeira'}</Button>
      </div>
      {error && <ErrorMessage error={error} onRetry={refetch} />}
      {data?.length === 0 && (
        <p className="text-suave">
          {lixeira ? 'A lixeira está vazia.' : 'Nenhuma ainda. O nível e a gravidade já trazem a CD, o ataque e o dano da tabela do livro.'}
        </p>
      )}
      <ul className="divide-y divide-borda">
        {data?.map((item) => (
          <Propria key={item.id} item={item} onEditar={() => setEditando(item)} />
        ))}
      </ul>
      <Dialog wide title={editando === 'nova' ? 'Criar armadilha' : 'Editar armadilha'} open={editando !== null} onClose={() => setEditando(null)}>
        <Formulario item={editando === 'nova' ? null : editando} livro={livro} onClose={() => setEditando(null)} />
      </Dialog>
    </Panel>
  );
}

function Propria({ item, onEditar }: { item: ArmadilhaPropria; onEditar: () => void }) {
  const dados = item.dados as ArmadilhaDados;
  const [jogada, setJogada] = useState<ReturnType<typeof jogar>>(null);
  const excluir = useMudarArmadilha(() => api.armadilhas.excluir(item.id));
  const restaurar = useMudarArmadilha(() => api.armadilhas.restaurar(item.id));
  const erro = excluir.error ?? restaurar.error;
  const resolucao = {
    salvaguarda: `Salvaguarda de ${dados.atributo || 'atributo a escolher'}, CD ${dados.cd}`,
    ataque: `Ataque ${formatSigned(dados.ataque)}`,
    nenhum: '',
  }[dados.resolucao];
  return (
    <li className="space-y-2 py-3">
      <p className="font-medium">
        {item.nome}
        <span className="ml-2 inline-block rounded border border-dashed border-suave px-1.5 py-0.5 text-xs font-normal text-suave">Homebrew</span>
      </p>
      <p className="text-sm text-suave">{[descreverGravidade(dados), dados.duracao].filter(Boolean).join(' · ')}</p>
      {dados.gatilho && (
        <p className="text-sm">
          <strong>Gatilho.</strong> {dados.gatilho}
        </p>
      )}
      <p className="text-sm">
        {[resolucao, dados.dano && `${dados.dano} de dano ${dados.tipo_dano}`.trim(), dados.resolucao === 'salvaguarda' && dados.dano && dados.metade && 'metade se passar']
          .filter(Boolean)
          .join(' · ')}
      </p>
      {dados.efeito && <p className="text-sm whitespace-pre-wrap">{dados.efeito}</p>}
      {dados.detectar && (
        <p className="text-sm whitespace-pre-wrap">
          <strong>Detectar e desarmar.</strong> {dados.detectar}
        </p>
      )}
      {erro && <ErrorMessage error={erro} />}
      <div className="flex flex-wrap items-center gap-2">
        {item.excluido_em ? (
          <Button disabled={restaurar.isPending} onClick={() => restaurar.mutate(undefined)}>
            Restaurar
          </Button>
        ) : (
          <>
            {dados.dano && <Button onClick={() => setJogada(jogar(dados.dano))}>Jogar dano</Button>}
            <Button onClick={onEditar}>Editar</Button>
            <Button variant="perigo" disabled={excluir.isPending} onClick={() => excluir.mutate(undefined)}>
              Mover para a lixeira
            </Button>
          </>
        )}
        {jogada && (
          <p aria-live="polite">
            <strong>{jogada.total}</strong> de dano ({jogada.dados.join(', ')}){dados.metade && `, metade: ${Math.floor(jogada.total / 2)}`}
          </p>
        )}
      </div>
    </li>
  );
}

function Formulario({ item, livro, onClose }: { item: ArmadilhaPropria | null; livro: PerigosLista; onClose: () => void }) {
  const [nome, setNome] = useState(item?.nome ?? '');
  const [dados, setDados] = useState<ArmadilhaDados>({ ...VAZIA, ...item?.dados });
  const mudar = (campos: Partial<ArmadilhaDados>) => setDados((atual) => ({ ...atual, ...campos }));
  const gravar = useMudarArmadilha((data: ArmadilhaGravar) => (item ? api.armadilhas.editar(item.id, data) : api.armadilhas.criar(data)));
  const medida = livro.construir.find((m) => m.gravidade === dados.gravidade && m.nivel_minimo === dados.nivel_minimo);

  /** Trocar o nível ou a gravidade traz de novo os números da tabela. */
  const medir = (campos: Partial<ArmadilhaDados>) => {
    const novos = { ...dados, ...campos };
    const linha = livro.construir.find((m) => m.gravidade === novos.gravidade && m.nivel_minimo === novos.nivel_minimo);
    mudar({
      ...campos,
      ...(linha && {
        nivel_maximo: linha.nivel_maximo, cd: Math.round((linha.cd_minima + linha.cd_maxima) / 2), ataque: linha.ataque, dano: linha.dano,
      }),
    });
  };
  const enviar = (event: FormEvent) => {
    event.preventDefault();
    gravar.mutate({ nome, dados, derivado_de: item?.derivado_de ?? null }, { onSuccess: onClose });
  };
  return (
    <form onSubmit={enviar} className="space-y-4">
      <Field label="Nome" required maxLength={120} value={nome} onChange={(event) => setNome(event.target.value)} />
      <div className="grid gap-4 sm:grid-cols-2">
        <Select label="Níveis" value={dados.nivel_minimo} onChange={(event) => medir({ nivel_minimo: Number(event.target.value) })}>
          {livro.construir
            .filter(({ gravidade }) => gravidade === 'mortal')
            .map(({ nivel_minimo, nivel_maximo }) => (
              <option key={nivel_minimo} value={nivel_minimo}>
                {nivel_minimo} a {nivel_maximo}
              </option>
            ))}
        </Select>
        <Select label="Gravidade" value={dados.gravidade} onChange={(event) => medir({ gravidade: event.target.value as ArmadilhaDados['gravidade'] })}>
          <option value="incômoda">Incômoda</option>
          <option value="mortal">Mortal</option>
        </Select>
      </div>
      {medida && (
        <p className="text-sm text-suave">
          A tabela sugere CD de {medida.cd_minima} a {medida.cd_maxima}, ataque {formatSigned(medida.ataque)} e {medida.media} ({medida.dano}) de dano no total. Se
          também impuser uma condição, considere menos dano. <Oficial referencia={livro.ref_construir} />
        </p>
      )}
      <Field label="Gatilho" multiline={2} value={dados.gatilho} onChange={(event) => mudar({ gatilho: event.target.value })} />
      <div className="grid gap-4 sm:grid-cols-2">
        <Select label="Como se evita" value={dados.resolucao} onChange={(event) => mudar({ resolucao: event.target.value as ArmadilhaDados['resolucao'] })}>
          <option value="salvaguarda">Salvaguarda</option>
          <option value="ataque">Jogada de ataque da armadilha</option>
          <option value="nenhum">Não se evita</option>
        </Select>
        {dados.resolucao === 'salvaguarda' && (
          <Select label="Atributo" value={dados.atributo} onChange={(event) => mudar({ atributo: event.target.value as ArmadilhaDados['atributo'] })}>
            {ATRIBUTOS.map((atributo) => (
              <option key={atributo}>{atributo}</option>
            ))}
          </Select>
        )}
      </div>
      <div className="flex flex-wrap items-end gap-4">
        {dados.resolucao === 'salvaguarda' && <Numero label="CD" max={30} value={dados.cd} onChange={(cd) => mudar({ cd })} />}
        {dados.resolucao === 'ataque' && <Numero label="Bônus de ataque" min={-5} max={20} value={dados.ataque} onChange={(ataque) => mudar({ ataque })} />}
        <div className="w-28">
          <Field label="Dano" placeholder="2d10" value={dados.dano} onChange={(event) => mudar({ dano: event.target.value })} />
        </div>
        <div className="w-40">
          <Field label="Tipo de dano" maxLength={120} placeholder="ígneo" value={dados.tipo_dano} onChange={(event) => mudar({ tipo_dano: event.target.value })} />
        </div>
        {dados.resolucao === 'salvaguarda' && (
          <Marca checked={dados.metade} onChange={(metade) => mudar({ metade })}>
            Metade do dano se passar
          </Marca>
        )}
      </div>
      <Field label="Duração" maxLength={120} value={dados.duracao} onChange={(event) => mudar({ duracao: event.target.value })} />
      <Field label="Outros efeitos" multiline={2} value={dados.efeito} onChange={(event) => mudar({ efeito: event.target.value })} />
      <Field label="Detectar e desarmar" multiline={3} value={dados.detectar} onChange={(event) => mudar({ detectar: event.target.value })} />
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
