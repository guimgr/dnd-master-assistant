import { Check, ChevronLeft, ChevronRight } from 'lucide-react';
import { useEffect, useRef, type ReactNode } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';

import { Button, ErrorMessage, Loading, PageHeader, Panel, Select } from '@/components/ui';
import type { Escolha, OpcaoCriacao, PersonagemDetalhe } from '@/types';
import { AtributosEtapa } from './Atributos';
import { FichaProvider, useFicha } from './contexto';
import { Detalhes } from './Detalhes';
import { EscolhaView } from './Escolhas';
import { Multiclasse } from './Multiclasse';
import { LerNoLivro } from './partes';
import { useOpcoes, usePersonagem } from './queries';

interface Etapa {
  id: string;
  label: string;
  /** Etapas do motor reunidas nesta tela. */
  motor: string[];
}

const ETAPAS: Etapa[] = [
  { id: 'classe', label: 'Classe', motor: ['classe', 'subclasse'] },
  { id: 'origem', label: 'Origem', motor: ['antecedente', 'especie'] },
  { id: 'atributos', label: 'Atributos', motor: ['atributos'] },
  { id: 'talentos', label: 'Talentos', motor: ['talentos'] },
  { id: 'proficiencias', label: 'Perícias', motor: ['proficiencias'] },
  { id: 'magias', label: 'Magias', motor: ['magias'] },
  { id: 'equipamento', label: 'Equipamento', motor: ['equipamento'] },
  { id: 'detalhes', label: 'Detalhes', motor: [] },
];

/** Tela em que se resolve uma pendência apontada pelo motor. */
export const etapaDaPendencia = (etapa: string) => ETAPAS.find(({ motor }) => motor.includes(etapa))?.id ?? 'classe';

export function CriarPage() {
  const { id = '' } = useParams();
  const { data, error, isPending, refetch } = usePersonagem(id);
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  return (
    <FichaProvider key={id} personagem={data}>
      <Criador />
    </FichaProvider>
  );
}

const temEtapa = (etapa: Etapa, { calculo }: PersonagemDetalhe) =>
  !['magias', 'talentos'].includes(etapa.id) || calculo.escolhas.some((escolha) => etapa.motor.includes(escolha.etapa));

function Criador() {
  const { personagem, erro, gravando } = useFicha();
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const title = useRef<HTMLHeadingElement>(null);
  const etapas = ETAPAS.filter((etapa) => temEtapa(etapa, personagem));
  const atual = Math.max(0, etapas.findIndex((etapa) => etapa.id === params.get('etapa')));
  const etapa = etapas[atual]!;
  const primeira = useRef(true);

  useEffect(() => {
    if (primeira.current) primeira.current = false;
    else {
      window.scrollTo(0, 0);
      title.current?.focus();
    }
  }, [etapa.id]);

  const pendencias = (item: Etapa) =>
    personagem.calculo.pendencias.filter((pendencia) => item.motor.includes(pendencia.etapa));
  const abrir = (indice: number) => setParams({ etapa: etapas[indice]!.id });
  const escolhas = personagem.calculo.escolhas.filter((escolha) => etapa.motor.includes(escolha.etapa));

  return (
    <>
      <PageHeader title={personagem.nome}>
        <Link
          to={`/personagens/${personagem.id}`}
          className="inline-flex min-h-10 items-center rounded-md border border-borda bg-painel px-4 text-sm font-medium hover:border-destaque"
        >
          Ver a ficha
        </Link>
      </PageHeader>
      <nav aria-label="Etapas da criação" className="mb-6">
        <ol className="flex flex-wrap gap-2">
          {etapas.map((item, indice) => {
            const faltam = pendencias(item).length;
            const ativa = indice === atual;
            return (
              <li key={item.id}>
                <button
                  type="button"
                  aria-current={ativa ? 'step' : undefined}
                  onClick={() => abrir(indice)}
                  className={`flex min-h-10 items-center gap-2 rounded-full border px-4 text-sm ${
                    ativa ? 'border-destaque bg-destaque text-sobre-destaque' : 'border-borda bg-painel hover:border-destaque'
                  }`}
                >
                  {item.label}
                  {faltam > 0 ? (
                    <span className="rounded-full border border-current px-1.5 text-xs" title="Falta escolher">
                      {faltam}
                    </span>
                  ) : (
                    <Check aria-label="completa" className="size-4" />
                  )}
                </button>
              </li>
            );
          })}
        </ol>
      </nav>
      {erro && (
        <div className="mb-4">
          <ErrorMessage error={erro} />
        </div>
      )}
      <h2 ref={title} tabIndex={-1} className="mb-4 text-xl outline-none">
        {etapa.label}
        <span role="status" className="ml-3 font-sans text-sm font-normal text-suave">
          {gravando ? 'Salvando…' : ''}
        </span>
      </h2>
      <div className="space-y-6">
        {etapa.id === 'classe' && <ClasseEtapa escolhas={escolhas} />}
        {etapa.id === 'origem' && <OrigemEtapa escolhas={escolhas} />}
        {etapa.id === 'atributos' && <AtributosEtapa />}
        {etapa.id === 'equipamento' && <EquipamentoEtapa escolhas={escolhas} />}
        {etapa.id === 'detalhes' && <Detalhes />}
        {['talentos', 'proficiencias', 'magias'].includes(etapa.id) && <Lista escolhas={escolhas} />}
      </div>
      <div className="mt-8 flex justify-between gap-3 border-t border-borda pt-4">
        <Button disabled={atual === 0} onClick={() => abrir(atual - 1)}>
          <ChevronLeft aria-hidden className="size-4" /> Voltar
        </Button>
        {atual < etapas.length - 1 ? (
          <Button variant="principal" onClick={() => abrir(atual + 1)}>
            {etapas[atual + 1]!.label} <ChevronRight aria-hidden className="size-4" />
          </Button>
        ) : (
          <Button variant="principal" onClick={() => navigate(`/personagens/${personagem.id}`)}>
            Abrir a ficha
          </Button>
        )}
      </div>
    </>
  );
}

const Lista = ({ escolhas }: { escolhas: Escolha[] }) =>
  escolhas.length ? (
    escolhas.map((escolha) => <EscolhaView key={escolha.id} escolha={escolha} />)
  ) : (
    <p className="text-suave">Nada para escolher aqui por enquanto. Defina antes a classe e a origem.</p>
  );

// Cartões de classe, subclasse, espécie e antecedente

function Cartoes({
  titulo,
  opcoes,
  valor,
  onChange,
}: {
  titulo: string;
  opcoes: OpcaoCriacao[];
  valor: string | null | undefined;
  onChange: (chave: string) => void;
}) {
  return (
    <fieldset className="min-w-0">
      <legend className="mb-3 text-lg font-semibold">{titulo}</legend>
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {opcoes.map((opcao) => (
          <div
            key={opcao.chave}
            className={`flex items-start rounded-lg border ${valor === opcao.chave ? 'border-destaque bg-destaque/10' : 'border-borda bg-painel'}`}
          >
            <label className="flex min-w-0 flex-1 cursor-pointer gap-3 p-3">
              <input
                type="radio"
                name={titulo}
                aria-label={opcao.nome}
                checked={valor === opcao.chave}
                onChange={() => onChange(opcao.chave)}
                className="mt-1.5 size-4 shrink-0 accent-destaque"
              />
              <span className="min-w-0">
                <span className="font-titulo text-lg">{opcao.nome}</span>
                {Object.entries(opcao.resumo).map(([rotulo, texto]) => (
                  <span key={rotulo} className="block text-sm text-suave">
                    {rotulo !== 'Lema' && <span className="text-texto">{rotulo}: </span>}
                    {texto}
                  </span>
                ))}
              </span>
            </label>
            <LerNoLivro nome={opcao.nome} chave={opcao.chave} />
          </div>
        ))}
      </div>
    </fieldset>
  );
}

function ComOpcoes({ children }: { children: (opcoes: NonNullable<ReturnType<typeof useOpcoes>['data']>) => ReactNode }) {
  const { data, error, isPending, refetch } = useOpcoes();
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  return children(data);
}

const nomeDa = (classes: OpcaoCriacao[], chave: string) => classes.find((opcao) => opcao.chave === chave)?.nome ?? '';

function ClasseEtapa({ escolhas }: { escolhas: Escolha[] }) {
  const { personagem, ficha } = useFicha();
  const { classe, subclasse, nivel, outras_classes: outras = [] } = personagem.ficha;
  const nivelNaClasse = (chave: string) => personagem.calculo.classes.find((item) => item.chave === chave)?.nivel ?? 0;
  return (
    <ComOpcoes>
      {(opcoes) => (
        <>
          <div className="max-w-xs">
            <Select
              label="Nível"
              hint="Comece no nível 1 ou no nível que a mesa combinou."
              value={nivel}
              onChange={(event) => ficha({ nivel: Number(event.target.value) })}
            >
              {Array.from({ length: 20 }, (_, index) => (
                <option key={index} value={index + 1}>
                  {index + 1}
                </option>
              ))}
            </Select>
          </div>
          <Cartoes titulo={outras.length ? 'Classe inicial' : 'Classe'} opcoes={opcoes.classes} valor={classe} onChange={(chave) => ficha({ classe: chave })} />
          {classe && nivel > 1 && <Multiclasse classes={opcoes.classes} />}
          {classe && nivelNaClasse(classe) >= 3 && (
            <Cartoes
              titulo={outras.length ? `Subclasse de ${nomeDa(opcoes.classes, classe)}` : 'Subclasse'}
              opcoes={opcoes.subclasses.filter((opcao) => opcao.classe === classe)}
              valor={subclasse}
              onChange={(chave) => ficha({ subclasse: chave })}
            />
          )}
          {outras
            .filter((outra) => nivelNaClasse(outra.classe) >= 3)
            .map((outra) => (
              <Cartoes
                key={outra.classe}
                titulo={`Subclasse de ${nomeDa(opcoes.classes, outra.classe)}`}
                opcoes={opcoes.subclasses.filter((opcao) => opcao.classe === outra.classe)}
                valor={outra.subclasse}
                onChange={(chave) =>
                  ficha({
                    outras_classes: outras.map((item) =>
                      item.classe === outra.classe ? { ...item, subclasse: chave } : item,
                    ),
                  })
                }
              />
            ))}
          {escolhas.map((escolha) => (
            <EscolhaView key={escolha.id} escolha={escolha} />
          ))}
        </>
      )}
    </ComOpcoes>
  );
}

function OrigemEtapa({ escolhas }: { escolhas: Escolha[] }) {
  const { personagem, ficha } = useFicha();
  const da = (etapa: string) =>
    escolhas
      .filter((escolha) => escolha.etapa === etapa)
      .map((escolha) => <EscolhaView key={escolha.id} escolha={escolha} />);
  return (
    <ComOpcoes>
      {(opcoes) => (
        <>
          <Cartoes
            titulo="Antecedente"
            opcoes={opcoes.antecedentes}
            valor={personagem.ficha.antecedente}
            onChange={(chave) => ficha({ antecedente: chave })}
          />
          {da('antecedente')}
          <Cartoes
            titulo="Espécie"
            opcoes={opcoes.especies}
            valor={personagem.ficha.especie}
            onChange={(chave) => ficha({ especie: chave })}
          />
          {da('especie')}
        </>
      )}
    </ComOpcoes>
  );
}

function EquipamentoEtapa({ escolhas }: { escolhas: Escolha[] }) {
  const { personagem, alterar, gravando } = useFicha();
  const { ficha } = personagem;
  const prontas = escolhas.length === 2 && escolhas.every(({ id }) => ficha.escolhas[id]?.length);
  const iniciais = ficha.inventario.filter((item) => item.origem === 'inicial');
  return (
    <>
      <Lista escolhas={escolhas} />
      <Panel title="Receber o equipamento">
        {ficha.equipamento_recebido ? (
          <>
            <p className="mb-2">
              No inventário: {iniciais.map((item) => (item.quantidade > 1 ? `${item.nome} (${item.quantidade})` : item.nome)).join(', ') || 'só dinheiro'}
              , mais {ficha.moedas_iniciais_po} PO.
            </p>
            <p className="mb-4 text-sm text-suave">
              Se você mudar a opção acima, receba de novo. Os itens que você adicionou ficam como estão.
            </p>
          </>
        ) : (
          <p className="mb-4">Coloca os itens dos dois pacotes no inventário e já veste a armadura.</p>
        )}
        <Button
          variant={ficha.equipamento_recebido ? 'secundario' : 'principal'}
          disabled={!prontas || gravando}
          onClick={() => alterar({ acao: 'equipamento', refazer: ficha.equipamento_recebido ?? false })}
        >
          {ficha.equipamento_recebido ? 'Receber de novo' : 'Receber equipamento'}
        </Button>
        <p className="mt-4">
          <Link to={`/personagens/${personagem.id}/loja`} className="text-destaque underline">
            Comprar mais na loja
          </Link>
        </p>
        {!prontas && <p className="mt-2 text-sm text-suave">Escolha antes o pacote da classe e o do antecedente.</p>}
      </Panel>
    </>
  );
}
