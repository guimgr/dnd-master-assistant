import { useState } from 'react';

import { Button, ErrorMessage, Field, Loading, NumberInput, Select } from '@/components/ui';
import { NomeDoLivro, Pagina } from '@/features/personagens/partes';
import { usePersonagens } from '@/features/personagens/queries';
import { descreverPersonagem } from '@/features/personagens/PersonagensPage';
import { normalize, plural } from '@/services/formato';
import type { CriaturaDados, CriaturaDetalhe, EventoNovo } from '@/types';
import { useCombateAberto } from './contexto';
import { CriaturaForm } from './CriaturaForm';
import { useCriaturas, useGravarCriatura } from './queries';

const ABAS = ['Personagens', 'Criaturas', 'Digitar'] as const;
type Lado = 'grupo' | 'inimigos';

export function Adicionar({ onClose }: { onClose: () => void }) {
  const { combate } = useCombateAberto();
  const temPersonagem = combate.batalha.combatentes?.some(({ personagem_id }) => personagem_id);
  const [aba, setAba] = useState<(typeof ABAS)[number]>(temPersonagem ? 'Criaturas' : 'Personagens');
  return (
    <>
      <nav aria-label="De onde vem" className="mb-4 flex flex-wrap gap-1 border-b border-borda">
        {ABAS.map((nome) => (
          <button
            key={nome}
            type="button"
            aria-current={aba === nome ? 'true' : undefined}
            onClick={() => setAba(nome)}
            className={`min-h-10 border-b-2 px-3 text-sm ${aba === nome ? 'border-destaque font-semibold text-destaque' : 'border-transparent hover:border-borda'}`}
          >
            {nome}
          </button>
        ))}
      </nav>
      {aba === 'Personagens' && <Personagens onClose={onClose} />}
      {aba === 'Criaturas' && <Criaturas onClose={onClose} />}
      {aba === 'Digitar' && <Digitar onClose={onClose} />}
    </>
  );
}

function useEntrada(onClose: () => void) {
  const { agirEEsperar, gravando } = useCombateAberto();
  const [erro, setErro] = useState<Error | null>(null);
  const entrar = (evento: Omit<Extract<EventoNovo, { tipo: 'adicionar' }>, 'tipo'>) =>
    agirEEsperar({ tipo: 'adicionar', ...evento }).then(onClose, (error: Error) => setErro(error));
  return { entrar, gravando, erro };
}

function Rodape({ texto, disabled, onClose, onAdd }: { texto: string; disabled: boolean; onClose: () => void; onAdd: () => void }) {
  return (
    <div className="mt-4 flex justify-end gap-2">
      <Button onClick={onClose}>Cancelar</Button>
      <Button variant="principal" disabled={disabled} onClick={onAdd}>
        {texto}
      </Button>
    </div>
  );
}

function Personagens({ onClose }: { onClose: () => void }) {
  const { combate } = useCombateAberto();
  const { data, error, isPending } = usePersonagens();
  const { entrar, gravando, erro } = useEntrada(onClose);
  const [marcados, setMarcados] = useState<string[]>([]);
  const dentro = new Set(combate.batalha.combatentes?.map(({ personagem_id }) => personagem_id));
  const livres = data?.filter(({ id }) => !dentro.has(id)) ?? [];
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} />;
  return (
    <>
      {livres.length === 0 ? (
        <p className="text-suave">
          {data?.length ? 'Todos os personagens já estão no combate.' : 'Ainda não há fichas de personagem.'} Para
          alguém sem ficha, use a aba Digitar.
        </p>
      ) : (
        <ul className="max-h-[50dvh] divide-y divide-borda overflow-y-auto">
          {livres.map((personagem) => (
            <li key={personagem.id}>
              <label className="flex items-center gap-3 py-2">
                <input
                  type="checkbox"
                  className="size-4 accent-destaque"
                  checked={marcados.includes(personagem.id)}
                  onChange={(event) =>
                    setMarcados(
                      event.target.checked
                        ? [...marcados, personagem.id]
                        : marcados.filter((id) => id !== personagem.id),
                    )
                  }
                />
                <span>
                  {personagem.nome}
                  <span className="block text-sm text-suave">
                    {descreverPersonagem(personagem)} · PV {personagem.pv_atual}/{personagem.pv_maximo}
                  </span>
                </span>
              </label>
            </li>
          ))}
        </ul>
      )}
      {erro && <ErrorMessage error={erro} />}
      <Rodape
        texto={marcados.length ? `Adicionar ${marcados.length}` : 'Adicionar'}
        disabled={!marcados.length || gravando}
        onClose={onClose}
        onAdd={() => entrar({ personagens: marcados })}
      />
    </>
  );
}

const LadoSelect = ({ valor, onChange }: { valor: Lado; onChange: (lado: Lado) => void }) => (
  <Select label="De que lado" value={valor} onChange={(event) => onChange(event.target.value as Lado)}>
    <option value="inimigos">Inimigos</option>
    <option value="grupo">Ao lado do grupo</option>
  </Select>
);

export const descreverCriatura = ({ dados }: Pick<CriaturaDetalhe, 'dados'>) =>
  [
    dados.nivel_desafio && `ND ${dados.nivel_desafio}`,
    `PV ${dados.pv_maximo}`,
    `CA ${dados.classe_armadura}`,
    dados.xp ? `${dados.xp.toLocaleString('pt-BR')} XP` : '',
  ]
    .filter(Boolean)
    .join(' · ');

function Criaturas({ onClose }: { onClose: () => void }) {
  const { data, error, isPending } = useCriaturas();
  const { entrar, gravando, erro } = useEntrada(onClose);
  const [busca, setBusca] = useState('');
  const [lado, setLado] = useState<Lado>('inimigos');
  const [quantas, setQuantas] = useState<Record<string, number>>({});
  const escolhidas = Object.entries(quantas).filter(([, quantidade]) => quantidade > 0);
  const total = escolhidas.reduce((soma, [, quantidade]) => soma + quantidade, 0);
  const visiveis = data?.filter(({ dados }) => normalize(dados.nome).includes(normalize(busca))) ?? [];
  return (
    <>
      <div className="mb-3 grid gap-3 sm:grid-cols-2">
        <Field label="Nome" type="search" value={busca} onChange={(event) => setBusca(event.target.value)} />
        <LadoSelect valor={lado} onChange={setLado} />
      </div>
      {isPending && <Loading />}
      {error && <ErrorMessage error={error} />}
      {data && visiveis.length === 0 && (
        <p className="text-suave">Nenhuma criatura encontrada. Na aba Digitar, você copia os números de outra.</p>
      )}
      <ul className="max-h-[45dvh] divide-y divide-borda overflow-y-auto pr-2">
        {visiveis.map((criatura) => (
          <li key={criatura.chave} className="flex items-center gap-3 py-2">
            <div className="min-w-0 flex-1">
              <NomeDoLivro nome={criatura.dados.nome} chave={criatura.ref && criatura.chave} />{' '}
              {criatura.ref ? <Pagina referencia={criatura.ref} /> : <span className="text-sm text-suave">sua</span>}
              <p className="text-sm text-suave">{descreverCriatura(criatura)}</p>
            </div>
            <NumberInput
              aria-label={`Quantidade de ${criatura.dados.nome}`}
              className="w-16"
              max={50}
              value={quantas[criatura.chave] ?? 0}
              onCommit={(quantidade) => setQuantas({ ...quantas, [criatura.chave]: quantidade })}
            />
          </li>
        ))}
      </ul>
      {erro && <ErrorMessage error={erro} />}
      <Rodape
        texto={total ? `Adicionar ${plural(total, 'criatura', 'criaturas')}` : 'Adicionar'}
        disabled={!total || gravando}
        onClose={onClose}
        onAdd={() => entrar({ criaturas: escolhidas.map(([chave, quantidade]) => ({ chave, quantidade, lado })) })}
      />
    </>
  );
}

function Digitar({ onClose }: { onClose: () => void }) {
  const { entrar, gravando, erro } = useEntrada(onClose);
  const guardar = useGravarCriatura();
  const [quem, setQuem] = useState<Lado | 'personagem'>('inimigos');
  const [nivel, setNivel] = useState(1);
  const [quantidade, setQuantidade] = useState(1);
  const [manter, setManter] = useState(true);
  const lado = quem === 'inimigos' ? 'inimigos' : 'grupo';

  const submit = async (dados: CriaturaDados) => {
    if (quem === 'personagem' || !manter) {
      const avulso = { dados: dados as Required<CriaturaDados>, quantidade, lado } as const;
      return entrar({ avulsos: [{ ...avulso, nivel: quem === 'personagem' ? nivel : null }] });
    }
    const criatura = await guardar.mutateAsync({ dados }).catch(() => null);
    if (criatura) await entrar({ criaturas: [{ chave: criatura.chave, quantidade, lado }] });
  };
  return (
    <CriaturaForm
      submitLabel="Adicionar ao combate"
      pending={gravando || guardar.isPending}
      error={erro ?? guardar.error}
      onSubmit={submit}
      onCancel={onClose}
    >
      <div className="grid gap-3 border-t border-borda pt-4 sm:grid-cols-2">
        <Select label="Quem é" value={quem} onChange={(event) => setQuem(event.target.value as typeof quem)}>
          <option value="inimigos">Inimigo</option>
          <option value="grupo">Aliado do grupo</option>
          <option value="personagem">Personagem sem ficha</option>
        </Select>
        {quem === 'personagem' ? (
          <Select label="Nível" value={nivel} onChange={(event) => setNivel(Number(event.target.value))}>
            {Array.from({ length: 20 }, (_, index) => (
              <option key={index}>{index + 1}</option>
            ))}
          </Select>
        ) : (
          <label className="flex items-end gap-2 pb-1 text-sm">
            Quantidade
            <NumberInput className="w-16" min={1} max={50} value={quantidade} onCommit={setQuantidade} />
          </label>
        )}
      </div>
      {quem !== 'personagem' && (
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            className="size-4 accent-destaque"
            checked={manter}
            onChange={(event) => setManter(event.target.checked)}
          />
          Guardar nas minhas criaturas para usar de novo
        </label>
      )}
    </CriaturaForm>
  );
}
