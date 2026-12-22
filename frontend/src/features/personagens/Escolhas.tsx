import { useDeferredValue, useId, useMemo, useState } from 'react';

import { Button, ErrorMessage, Loading } from '@/components/ui';
import { useMagias } from '@/features/biblioteca/queries';
import { normalize } from '@/services/formato';
import type { Escolha, FiltroMagias, MagiaLista, Opcao } from '@/types';
import { useFicha } from './contexto';
import { LerNoLivro, Pagina, Passo } from './partes';

const LISTA_LONGA = 14;

export const nomeCirculo = (circulo: number) => (circulo === 0 ? 'Truques' : `${circulo}º círculo`);

/** Uma escolha da ficha. O motor diz o que pode ser marcado e por quê. */
export function EscolhaView({ escolha }: { escolha: Escolha }) {
  const { personagem, ficha } = useFicha();
  const selecionadas = personagem.ficha.escolhas[escolha.id] ?? [];
  const onChange = (valores: string[]) => ficha({ escolhas: { [escolha.id]: valores } });
  const props = { escolha, selecionadas, onChange };
  return (
    <fieldset className="min-w-0 rounded-lg border border-borda bg-painel p-4">
      <legend className="px-2 font-semibold">
        {escolha.titulo}{' '}
        <span className="font-normal text-suave">
          {escolha.quantidade > 90 ? selecionadas.length : `${selecionadas.length} de ${escolha.quantidade}`}
          {escolha.opcional && ' · opcional'}
        </span>
      </legend>
      {(escolha.ajuda || escolha.ref) && (
        <p className="mb-3 text-sm text-suave">
          {escolha.ajuda} {escolha.ref && <Pagina referencia={escolha.ref} />}
        </p>
      )}
      {escolha.problemas.length > 0 && (
        <div role="alert" className="mb-3 flex flex-wrap items-center gap-3 rounded-md border border-perigo p-3 text-sm text-perigo">
          <ul className="flex-1">
            {escolha.problemas.map((problema) => (
              <li key={problema}>{problema}</li>
            ))}
          </ul>
          <Button onClick={() => onChange([])}>Limpar</Button>
        </div>
      )}
      {escolha.magias ? <Magias {...props} filtro={escolha.magias} /> : <Opcoes {...props} opcoes={escolha.opcoes ?? []} />}
    </fieldset>
  );
}

interface CampoProps {
  escolha: Escolha;
  selecionadas: string[];
  onChange: (valores: string[]) => void;
}

/** Com uma vaga só, marcar outra opção troca. Com mais, é preciso desmarcar antes. */
function alternar({ escolha, selecionadas, onChange }: CampoProps, valor: string) {
  if (selecionadas.includes(valor)) onChange(selecionadas.filter((item) => item !== valor));
  else if (escolha.quantidade === 1) onChange([valor]);
  else onChange([...selecionadas, valor]);
}

const semVaga = ({ escolha, selecionadas }: CampoProps) =>
  escolha.quantidade > 1 && selecionadas.length >= escolha.quantidade;

function Opcoes({ opcoes, ...props }: CampoProps & { opcoes: Opcao[] }) {
  const [filtro, setFiltro] = useState('');
  const visiveis = opcoes.filter((opcao) => normalize(opcao.nome).includes(normalize(filtro)));
  const longa = opcoes.length > LISTA_LONGA;
  return (
    <>
      {longa && (
        <input
          type="search"
          aria-label={`Filtrar ${props.escolha.titulo}`}
          placeholder="Filtrar pelo nome"
          value={filtro}
          onChange={(event) => setFiltro(event.target.value)}
          className="mb-3 min-h-10 w-full rounded-md border border-borda bg-fundo px-3"
        />
      )}
      <ul className={`grid gap-1.5 sm:grid-cols-2 ${longa ? 'max-h-96 overflow-y-auto pr-1' : ''}`}>
        {visiveis.map((opcao) => (
          <li key={opcao.valor}>
            {opcao.repetivel ? <Repetivel opcao={opcao} {...props} /> : <Marcavel opcao={opcao} {...props} />}
          </li>
        ))}
      </ul>
    </>
  );
}

function Marcavel({ opcao, ...props }: CampoProps & { opcao: Opcao }) {
  const id = useId();
  const marcada = props.selecionadas.includes(opcao.valor);
  const bloqueada = !marcada && (!opcao.disponivel || semVaga(props));
  // O motivo de uma opção já marcada aparece no aviso da escolha.
  const nota = !opcao.disponivel && !marcada ? opcao.motivo : opcao.detalhe;
  return (
    <div className={`flex h-full items-start rounded-md border ${marcada ? 'border-destaque bg-destaque/10' : 'border-borda'}`}>
      <label className={`flex flex-1 items-start gap-2 p-2 ${bloqueada ? 'text-suave' : 'cursor-pointer'}`}>
        <input
          type={props.escolha.quantidade === 1 ? 'radio' : 'checkbox'}
          checked={marcada}
          disabled={bloqueada}
          aria-describedby={nota ? id : undefined}
          onChange={() => alternar(props, opcao.valor)}
          className="mt-1 size-4 accent-destaque"
        />
        <span className="min-w-0">
          <span className="break-words">{opcao.nome}</span>
          {nota && (
            <span id={id} className="block text-sm text-suave">
              {nota}
            </span>
          )}
        </span>
      </label>
      {opcao.valor.startsWith('phb:') && <LerNoLivro nome={opcao.nome} chave={opcao.valor} />}
    </div>
  );
}

function Repetivel({ opcao, ...props }: CampoProps & { opcao: Opcao }) {
  const { selecionadas, onChange } = props;
  const vezes = selecionadas.filter((item) => item === opcao.valor).length;
  const tirar = () => onChange(selecionadas.toSpliced(selecionadas.lastIndexOf(opcao.valor), 1));
  // Com uma vaga só, escolher outra opção troca, como nas demais.
  const por = () => onChange(props.escolha.quantidade === 1 ? [opcao.valor] : [...selecionadas, opcao.valor]);
  const cheia = props.escolha.quantidade === 1 ? vezes > 0 : semVaga(props);
  return (
    <div className={`flex h-full items-center gap-2 rounded-md border p-2 ${vezes ? 'border-destaque bg-destaque/10' : 'border-borda'}`}>
      <span className={`min-w-0 flex-1 ${opcao.disponivel ? '' : 'text-suave'}`}>
        <span className="break-words">{opcao.nome}</span>
        <span className="block text-sm text-suave">{opcao.motivo ?? opcao.detalhe}</span>
      </span>
      <Passo label={`Tirar ${opcao.nome}`} disabled={!vezes} onClick={tirar}>
        −
      </Passo>
      <span aria-label={`${opcao.nome} escolhido ${vezes} vezes`}>{vezes}</span>
      <Passo label={`Escolher ${opcao.nome}`} disabled={cheia || !opcao.disponivel} onClick={por}>
        +
      </Passo>
    </div>
  );
}

// Magias

/** Mesma regra que o motor aplica ao conferir a escolha. */
export function magiaPermitida(magia: MagiaLista, filtro: FiltroMagias) {
  return (
    !magia.rejeitado &&
    magia.circulo >= filtro.circulo_minimo &&
    magia.circulo <= filtro.circulo_maximo &&
    (!filtro.classes?.length || magia.classes.some((classe) => filtro.classes?.includes(classe))) &&
    (!filtro.escolas?.length || filtro.escolas.includes(magia.escola)) &&
    (!filtro.chaves || filtro.chaves.includes(magia.chave)) &&
    !filtro.excluidas?.includes(magia.chave) &&
    (!filtro.ritual || magia.ritual) &&
    (!filtro.acao || /^Ação(?! Bônus)/.test(magia.tempo_conjuracao))
  );
}

function Magias({ filtro, ...props }: CampoProps & { filtro: FiltroMagias }) {
  const { data, error, isPending, refetch } = useMagias();
  const [texto, setTexto] = useState('');
  const [circulo, setCirculo] = useState('');
  const busca = useDeferredValue(normalize(texto));
  const permitidas = useMemo(() => data?.filter((magia) => magiaPermitida(magia, filtro)) ?? [], [data, filtro]);
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;

  const circulos = [...new Set(permitidas.map((magia) => magia.circulo))].sort((a, b) => a - b);
  const visiveis = permitidas.filter(
    (magia) => (circulo === '' || magia.circulo === Number(circulo)) && normalize(magia.nome).includes(busca),
  );
  const escolhidas = data.filter((magia) => props.selecionadas.includes(magia.chave));
  return (
    <div className="space-y-3">
      {escolhidas.length > 0 && (
        <ul aria-label="Escolhidas" className="flex flex-wrap gap-2">
          {escolhidas.map((magia) => (
            <li key={magia.chave}>
              <button
                type="button"
                title="Tirar"
                aria-label={`Tirar ${magia.nome}`}
                onClick={() => alternar(props, magia.chave)}
                className="rounded-full border border-destaque bg-destaque/10 px-3 py-1 text-sm hover:line-through"
              >
                {magia.nome}
              </button>
            </li>
          ))}
        </ul>
      )}
      {permitidas.length === 0 ? (
        <p className="text-sm text-suave">
          {filtro.chaves ? 'Escolha antes as magias do seu livro.' : 'Nenhuma magia atende a esta escolha.'}
        </p>
      ) : (
        <>
          <div className="flex gap-2">
            <input
              type="search"
              aria-label={`Filtrar ${props.escolha.titulo}`}
              placeholder="Filtrar pelo nome"
              value={texto}
              onChange={(event) => setTexto(event.target.value)}
              className="min-h-10 min-w-0 flex-1 rounded-md border border-borda bg-fundo px-3"
            />
            {circulos.length > 1 && (
              <select
                aria-label="Círculo"
                value={circulo}
                onChange={(event) => setCirculo(event.target.value)}
                className="min-h-10 rounded-md border border-borda bg-fundo px-2"
              >
                <option value="">Todos os círculos</option>
                {circulos.map((item) => (
                  <option key={item} value={item}>
                    {nomeCirculo(item)}
                  </option>
                ))}
              </select>
            )}
          </div>
          <ul className="grid max-h-96 gap-1.5 overflow-y-auto pr-1 sm:grid-cols-2">
            {visiveis.map((magia) => (
              <li key={magia.chave}>
                <Marcavel
                  {...props}
                  opcao={{
                    valor: magia.chave,
                    nome: magia.nome,
                    disponivel: true,
                    motivo: null,
                    detalhe: resumoMagia(magia),
                    repetivel: false,
                  }}
                />
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

export const resumoMagia = (magia: MagiaLista) =>
  [
    magia.circulo === 0 ? 'Truque' : `${magia.circulo}º círculo`,
    magia.escola,
    magia.concentracao && 'Concentração',
    magia.ritual && 'Ritual',
  ]
    .filter(Boolean)
    .join(' · ');
