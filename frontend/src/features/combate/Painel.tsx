import { Dices, X } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';

import { Button, Dialog, ErrorMessage, Field, Panel, Select } from '@/components/ui';
import { rolar } from '@/features/personagens/dados';
import { NomeDoLivro, Pagina, Usos } from '@/features/personagens/partes';
import type { Combatente } from '@/types';
import { morrendo, useCombateAberto } from './contexto';
import { TextoComDados, type AoJogar } from './Dados';

const DEFESAS = [
  ['resistencias', 'Resistências'],
  ['vulnerabilidades', 'Vulnerabilidades'],
  ['imunidades', 'Imunidades'],
] as const;

/** Tudo de um combatente: ações com dados, usos, condições e anotações. */
export function Painel({ item, onRoll }: { item: Combatente; onRoll: AoJogar }) {
  const { combate, agir } = useCombateAberto();
  const [editando, setEditando] = useState(false);
  const lembretes = combate.lembretes[item.id] ?? [];
  const encerrado = combate.batalha.situacao === 'encerrado';
  const secoes = [...new Set(item.acoes?.map(({ secao }) => secao ?? 'Ações'))];
  return (
    <Panel title={item.nome}>
      <div className="space-y-4">
        <p className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
          <span>CA {item.classe_armadura}</span>
          <span>
            PV {item.pv_atual}/{item.pv_maximo}
          </span>
          {item.deslocamento && <span>Deslocamento {item.deslocamento}</span>}
          {item.nivel_desafio && <span>ND {item.nivel_desafio}</span>}
          {item.personagem_id && (
            <Link to={`/personagens/${item.personagem_id}`} className="text-destaque underline">
              Abrir a ficha
            </Link>
          )}
          {item.chave?.includes(':') && <NomeDoLivro nome="Ler no livro" chave={item.chave} />}
        </p>
        {DEFESAS.map(([campo, nome]) =>
          item[campo]?.length ? (
            <p key={campo} className="!mt-1 text-sm">
              <span className="font-medium">{nome}:</span> {item[campo].join(', ')}
            </p>
          ) : null,
        )}
        {morrendo(item) && !encerrado && <Morte item={item} />}
        {!encerrado && <Estado item={item} />}
        {lembretes.length > 0 && (
          <section aria-label="O que lembrar">
            <h3 className="mb-1 text-sm font-semibold text-destaque">O que lembrar neste turno</h3>
            <ul className="list-disc space-y-1 pl-5 text-sm leading-relaxed">
              {lembretes.map(({ texto, ref }) => (
                <li key={texto}>
                  {texto} <Pagina referencia={ref} />
                </li>
              ))}
            </ul>
          </section>
        )}
        {item.contadores && item.contadores.length > 0 && (
          <ul className="space-y-2">
            {item.contadores.map(({ nome, total, gasto = 0, volta }) => (
              <li key={nome} className="flex flex-wrap items-center justify-between gap-2 text-sm">
                <span>
                  {nome} {volta === 'turno' && <span className="text-suave">(volta a cada turno)</span>}
                </span>
                <Usos
                  nome={nome}
                  total={total}
                  gastos={gasto}
                  onChange={(novo) => agir({ tipo: 'contador', id: item.id, nome, gasto: novo })}
                />
              </li>
            ))}
          </ul>
        )}
        {secoes.map((secao) => (
          <section key={secao} aria-label={secao}>
            <h3 className="mb-1 text-sm font-semibold text-destaque">{secao}</h3>
            <ul className="space-y-2 text-sm leading-relaxed">
              {item.acoes
                ?.filter((acao) => (acao.secao ?? 'Ações') === secao)
                .map((acao, index) => (
                  <li key={index} className="whitespace-pre-line">
                    <strong>{acao.nome}.</strong> <TextoComDados texto={acao.texto} onRoll={onRoll} />
                  </li>
                ))}
            </ul>
          </section>
        ))}
        {item.detalhes && (
          <details>
            <summary className="cursor-pointer text-sm font-medium">Atributos e outros dados</summary>
            <p className="mt-2 text-sm whitespace-pre-line">{item.detalhes}</p>
          </details>
        )}
        {item.notas && <p className="text-sm whitespace-pre-line italic">{item.notas}</p>}
        {!encerrado && (
          <div className="flex flex-wrap gap-2 border-t border-borda pt-4">
            <Button onClick={() => setEditando(true)}>Editar</Button>
            <Button onClick={() => agir({ tipo: 'vida', id: item.id, morto: !item.morto })}>
              {item.morto ? 'Trazer de volta' : 'Marcar como morto'}
            </Button>
            <Button variant="perigo" onClick={() => agir({ tipo: 'remover', id: item.id })}>
              Tirar do combate
            </Button>
          </div>
        )}
      </div>
      <Dialog title={`Editar ${item.nome}`} open={editando} onClose={() => setEditando(false)}>
        <Editar item={item} onClose={() => setEditando(false)} />
      </Dialog>
    </Panel>
  );
}

/** Livro do Jogador, p. 28-29. */
function Morte({ item }: { item: Combatente }) {
  const { agir } = useCombateAberto();
  const [dado, setDado] = useState('');
  const sucessos = item.sucessos_morte ?? 0;
  if (sucessos >= 3) return <p className="text-sm font-medium">Inconsciente e estável.</p>;
  const usar = (d20: number) => {
    agir({ tipo: 'salvaguarda_morte', id: item.id, d20 });
    setDado('');
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    usar(Number(dado));
  };
  return (
    <div className="rounded-md border border-perigo p-3">
      <p className="mb-2 text-sm">
        <strong>Salvaguarda Contra a Morte:</strong> {sucessos} de 3 sucessos, {item.falhas_morte ?? 0} de 3 falhas
      </p>
      <form onSubmit={submit} className="flex flex-wrap gap-2">
        <Button onClick={() => usar(rolar(20))}>
          <Dices aria-hidden className="size-4" /> Jogar d20
        </Button>
        <input
          type="number"
          aria-label="Resultado do d20"
          placeholder="d20"
          required
          min={1}
          max={20}
          value={dado}
          onChange={(event) => setDado(event.target.value)}
          className="min-h-10 w-16 rounded-md border border-borda bg-fundo px-2 text-center"
        />
        <Button type="submit">Usar</Button>
        <Button onClick={() => agir({ tipo: 'estabilizar', id: item.id })}>Estabilizar</Button>
      </form>
    </div>
  );
}

function Estado({ item }: { item: Combatente }) {
  const { agir } = useCombateAberto();
  const [magia, setMagia] = useState('');
  const concentrar = (event: FormEvent) => {
    event.preventDefault();
    if (!magia.trim()) return;
    agir({ tipo: 'concentracao', id: item.id, em: magia });
    setMagia('');
  };
  return (
    <div className="space-y-3">
      {item.efeitos && item.efeitos.length > 0 && (
        <ul className="flex flex-wrap gap-2">
          {item.efeitos.map(({ id, nome, chave, rodadas }) => (
            <li key={id} className="flex items-center rounded-full border border-perigo bg-perigo/10 pl-3 text-sm">
              <NomeDoLivro nome={nome} chave={chave} />
              {rodadas ? <span className="ml-1 text-suave">({rodadas})</span> : null}
              <button
                type="button"
                aria-label={`Tirar ${nome}`}
                onClick={() => agir({ tipo: 'tirar_efeito', id: item.id, efeito_id: id })}
                className="p-2 hover:text-destaque"
              >
                <X aria-hidden className="size-4" />
              </button>
            </li>
          ))}
        </ul>
      )}
      <div className="flex flex-wrap items-end gap-3">
        {item.concentracao ? (
          <p className="flex min-h-10 flex-1 items-center gap-2 text-sm">
            Concentração: <strong>{item.concentracao}</strong>
            <button
              type="button"
              className="underline"
              onClick={() => agir({ tipo: 'concentracao', id: item.id, em: null })}
            >
              Encerrar
            </button>
          </p>
        ) : (
          <form onSubmit={concentrar} className="flex min-w-40 flex-1 gap-2">
            <input
              aria-label="Concentrar-se em"
              placeholder="Concentrar-se em…"
              maxLength={120}
              value={magia}
              onChange={(event) => setMagia(event.target.value)}
              className="min-h-10 w-full min-w-0 rounded-md border border-borda bg-fundo px-3 text-sm"
            />
            {magia.trim() && <Button type="submit">Marcar</Button>}
          </form>
        )}
        <label className="flex items-center gap-2 text-sm">
          Exaustão
          <select
            value={item.exaustao ?? 0}
            onChange={(event) => agir({ tipo: 'exaustao', id: item.id, nivel: Number(event.target.value) })}
            className="min-h-10 rounded-md border border-borda bg-painel px-2"
          >
            {[0, 1, 2, 3, 4, 5, 6].map((nivel) => (
              <option key={nivel}>{nivel}</option>
            ))}
          </select>
        </label>
      </div>
    </div>
  );
}

const lista = (texto: string) =>
  texto
    .split(/[,;]/)
    .map((parte) => parte.trim())
    .filter(Boolean);

function Editar({ item, onClose }: { item: Combatente; onClose: () => void }) {
  const { agirEEsperar, gravando } = useCombateAberto();
  const [campos, setCampos] = useState({
    nome: item.nome,
    pv_atual: String(item.pv_atual),
    pv_maximo: String(item.pv_maximo),
    classe_armadura: String(item.classe_armadura),
    bonus_iniciativa: String(item.bonus_iniciativa ?? 0),
    xp: String(item.xp ?? 0),
    lado: item.lado,
    resistencias: item.resistencias?.join(', ') ?? '',
    vulnerabilidades: item.vulnerabilidades?.join(', ') ?? '',
    imunidades: item.imunidades?.join(', ') ?? '',
    notas: item.notas ?? '',
  });
  const [cai, setCai] = useState(item.cai_inconsciente ?? false);
  const [erro, setErro] = useState<Error | null>(null);
  const bind = (nome: keyof typeof campos) => ({
    value: campos[nome],
    onChange: (event: { target: { value: string } }) => setCampos({ ...campos, [nome]: event.target.value }),
  });
  const numero = { type: 'number', required: true } as const;
  const submit = (event: FormEvent) => {
    event.preventDefault();
    agirEEsperar({
      tipo: 'editar',
      id: item.id,
      campos: {
        lado: campos.lado as 'grupo' | 'inimigos',
        resistencias: lista(campos.resistencias),
        vulnerabilidades: lista(campos.vulnerabilidades),
        imunidades: lista(campos.imunidades),
        notas: campos.notas,
        ...(!item.personagem_id && {
          nome: campos.nome,
          pv_atual: Number(campos.pv_atual),
          pv_maximo: Number(campos.pv_maximo),
          classe_armadura: Number(campos.classe_armadura),
          bonus_iniciativa: Number(campos.bonus_iniciativa),
          xp: Number(campos.xp),
          cai_inconsciente: cai,
        }),
      },
    }).then(onClose, (error: Error) => setErro(error));
  };
  return (
    <form onSubmit={submit} className="space-y-4">
      {item.personagem_id ? (
        <p className="text-sm text-suave">Os outros números vêm da ficha.</p>
      ) : (
        <>
          <Field label="Nome" required maxLength={120} {...bind('nome')} />
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            <Field label="PV atuais" min={0} max={9999} {...numero} {...bind('pv_atual')} />
            <Field label="PV máximos" min={1} max={9999} {...numero} {...bind('pv_maximo')} />
            <Field label="CA" min={1} max={50} {...numero} {...bind('classe_armadura')} />
            <Field label="Bônus de Iniciativa" min={-10} max={40} {...numero} {...bind('bonus_iniciativa')} />
            <Field label="XP" min={0} max={1_000_000} {...numero} {...bind('xp')} />
          </div>
          <label className="flex items-start gap-2 text-sm">
            <input
              type="checkbox"
              className="mt-0.5 size-4 accent-destaque"
              checked={cai}
              onChange={(event) => setCai(event.target.checked)}
            />
            Cai Inconsciente com 0 PV, como um personagem (p. 28)
          </label>
        </>
      )}
      <Select label="De que lado" {...bind('lado')}>
        <option value="inimigos">Inimigos</option>
        <option value="grupo">Grupo</option>
      </Select>
      {DEFESAS.map(([campo, nome]) => (
        <Field key={campo} label={nome} {...bind(campo)} />
      ))}
      <Field label="Anotações" multiline={3} maxLength={4000} {...bind('notas')} />
      {erro && <ErrorMessage error={erro} />}
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancelar</Button>
        <Button type="submit" variant="principal" disabled={gravando}>
          Gravar
        </Button>
      </div>
    </form>
  );
}
