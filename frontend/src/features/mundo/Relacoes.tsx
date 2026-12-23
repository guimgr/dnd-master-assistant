import { Eye, EyeOff, X } from 'lucide-react';
import { useId, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';

import { Button, ErrorMessage, Field, Panel, Select } from '@/components/ui';
import { usePersonagens } from '@/features/personagens/queries';
import type { EntidadeDetalhe, RelacaoDetalhe } from '@/types';
import { useEntidades, useLigar, useMudarRelacao } from './queries';
import { enderecoDa, ORDEM, TIPOS } from './rotulos';

const SUGESTOES = [
  'pertence a', 'vive em', 'fica em', 'participa de', 'conhece', 'é aliado de', 'é inimigo de', 'é parente de',
  'trabalha para', 'lidera', 'ofereceu', 'acontece em', 'faz parte de', 'procura', 'deve a',
];

export function Relacoes({ entidade }: { entidade: EntidadeDetalhe }) {
  const mudar = useMudarRelacao();
  return (
    <Panel title="Relações">
      <div className="space-y-4">
        {entidade.relacoes.length > 0 && (
          <ul className="divide-y divide-borda">
            {entidade.relacoes.map((relacao) => {
              const visivel = relacao.visibilidade === 'grupo';
              const frase = `${relacao.origem.nome} ${relacao.tipo} ${relacao.destino.nome}`;
              return (
                <li key={relacao.id} className="flex items-start justify-between gap-2 py-2">
                  <div className="min-w-0 pt-1.5 break-words">
                    <Nome ponta={relacao.origem} atual={entidade.id} /> {relacao.tipo}{' '}
                    <Nome ponta={relacao.destino} atual={entidade.id} />
                    {relacao.descricao && <p className="text-sm text-suave">{relacao.descricao}</p>}
                  </div>
                  <div className="flex shrink-0">
                    <button
                      type="button"
                      aria-pressed={visivel}
                      aria-label={`Mostrar aos jogadores: ${frase}`}
                      title={visivel ? 'Os jogadores veem, se os dois lados estiverem visíveis' : 'Só o mestre vê'}
                      disabled={mudar.isPending}
                      onClick={() => mudar.mutate({ id: relacao.id, mudanca: { visibilidade: visivel ? 'mestre' : 'grupo' } })}
                      className="grid size-10 place-items-center rounded-md hover:bg-borda/40"
                    >
                      {visivel ? <Eye className="size-4" /> : <EyeOff className="size-4 text-suave" />}
                    </button>
                    <button
                      type="button"
                      aria-label={`Desfazer relação: ${frase}`}
                      disabled={mudar.isPending}
                      onClick={() => mudar.mutate({ id: relacao.id, mudanca: 'desligar' })}
                      className="grid size-10 place-items-center rounded-md hover:bg-borda/40"
                    >
                      <X className="size-4" />
                    </button>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
        {mudar.error && <ErrorMessage error={mudar.error} />}
        <Ligar entidade={entidade} />
      </div>
    </Panel>
  );
}

const Nome = ({ ponta, atual }: { ponta: RelacaoDetalhe['origem']; atual: string }) =>
  ponta.id === atual ? (
    <span className="font-medium">{ponta.nome}</span>
  ) : (
    <Link to={enderecoDa(ponta)} className="text-destaque underline">
      {ponta.nome}
    </Link>
  );

function Ligar({ entidade }: { entidade: EntidadeDetalhe }) {
  const { data: entidades } = useEntidades({ campanha_id: entidade.campanha_id });
  const { data: personagens } = usePersonagens();
  const [tipo, setTipo] = useState('');
  const [destino, setDestino] = useState('');
  const [descricao, setDescricao] = useState('');
  const ligar = useLigar();
  const lista = useId();
  const outros = entidades?.filter(({ id }) => id !== entidade.id) ?? [];
  const grupo = personagens?.filter((item) => item.campanha_id === entidade.campanha_id) ?? [];
  const submit = (event: FormEvent) => {
    event.preventDefault();
    const alvo = grupo.some(({ id }) => id === destino) ? { personagem_id: destino } : { destino_id: destino };
    ligar.mutate(
      { origem_id: entidade.id, tipo, descricao, ...alvo },
      {
        onSuccess: () => {
          setTipo('');
          setDestino('');
          setDescricao('');
        },
      },
    );
  };
  if (!outros.length && !grupo.length)
    return <p className="text-sm text-suave">Quando houver mais coisas na campanha, você poderá ligá-las aqui.</p>;
  return (
    <form onSubmit={submit} className="space-y-3 rounded-md border border-borda p-3">
      <div className="grid gap-3 sm:grid-cols-2">
        <Field
          label={`${entidade.nome}…`}
          list={lista}
          placeholder="vive em"
          maxLength={60}
          value={tipo}
          onChange={(event) => setTipo(event.target.value)}
        />
        <datalist id={lista}>
          {SUGESTOES.map((item) => (
            <option key={item} value={item} />
          ))}
        </datalist>
        <Select label="Com quem ou o quê" value={destino} onChange={(event) => setDestino(event.target.value)}>
          <option value="">Escolha…</option>
          {grupo.length > 0 && (
            <optgroup label="Personagens">
              {grupo.map(({ id, nome }) => (
                <option key={id} value={id}>
                  {nome}
                </option>
              ))}
            </optgroup>
          )}
          {ORDEM.map((item) => {
            const itens = outros.filter((outro) => outro.tipo === item);
            return itens.length ? (
              <optgroup key={item} label={TIPOS[item].varios}>
                {itens.map(({ id, nome }) => (
                  <option key={id} value={id}>
                    {nome}
                  </option>
                ))}
              </optgroup>
            ) : null;
          })}
        </Select>
      </div>
      <Field
        label="Detalhe"
        hint="Opcional. Só o mestre vê."
        value={descricao}
        onChange={(event) => setDescricao(event.target.value)}
      />
      {ligar.error && <ErrorMessage error={ligar.error} />}
      <Button type="submit" disabled={ligar.isPending || !tipo.trim() || !destino}>
        Criar relação
      </Button>
    </form>
  );
}
