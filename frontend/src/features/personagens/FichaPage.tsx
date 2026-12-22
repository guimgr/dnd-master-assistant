import { Download, Printer, Star, TrendingUp } from 'lucide-react';
import { useEffect, useState } from 'react';
import { flushSync } from 'react-dom';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';

import { Button, ConfirmDialog, Dialog, ErrorMessage, Loading, NumberInput, PageHeader, Panel } from '@/components/ui';
import { api } from '@/services/api';
import { formatNumber, formatSigned, plural } from '@/services/formato';
import type { PersonagemDetalhe } from '@/types';
import { Ajustes, Caracteristicas } from './Caracteristicas';
import { Combate } from './Combate';
import { FichaProvider, useFicha } from './contexto';
import { etapaDaPendencia } from './CriarPage';
import { Detalhes } from './Detalhes';
import { Inventario } from './Inventario';
import { MagiasAba } from './MagiasAba';
import { Numero } from './partes';
import { useExcluirPersonagem, usePersonagem, useRestaurarPersonagem } from './queries';
import { SubirNivel } from './SubirNivel';
import { Vida } from './Vida';

export function FichaPage() {
  const { id = '' } = useParams();
  const { data, error, isPending, refetch } = usePersonagem(id);
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  if (data.excluido_em) return <NaLixeira personagem={data} />;
  return (
    <FichaProvider key={id} personagem={data}>
      <FichaDeJogo />
    </FichaProvider>
  );
}

function NaLixeira({ personagem }: { personagem: PersonagemDetalhe }) {
  const restaurar = useRestaurarPersonagem();
  return (
    <>
      <PageHeader title={personagem.nome} />
      <Panel>
        <p className="mb-4">Este personagem está na lixeira.</p>
        {restaurar.error && <ErrorMessage error={restaurar.error} />}
        <Button disabled={restaurar.isPending} onClick={() => restaurar.mutate(personagem.id)}>
          Restaurar
        </Button>
      </Panel>
    </>
  );
}

/** Ao imprimir, todas as abas entram no papel. */
function useImprimindo() {
  const [imprimindo, setImprimindo] = useState(false);
  useEffect(() => {
    const antes = () => flushSync(() => setImprimindo(true));
    const depois = () => setImprimindo(false);
    window.addEventListener('beforeprint', antes);
    window.addEventListener('afterprint', depois);
    return () => {
      window.removeEventListener('beforeprint', antes);
      window.removeEventListener('afterprint', depois);
    };
  }, []);
  return imprimindo;
}

function FichaDeJogo() {
  const { personagem, erro } = useFicha();
  const { calculo } = personagem;
  const [params, setParams] = useSearchParams();
  const imprimindo = useImprimindo();
  const abas = [
    { id: 'combate', label: 'Combate', conteudo: <Combate /> },
    ...(calculo.magias.length || calculo.conjuracoes.length
      ? [{ id: 'magias', label: 'Magias', conteudo: <MagiasAba /> }]
      : []),
    { id: 'caracteristicas', label: 'Características', conteudo: <Caracteristicas imprimindo={imprimindo} /> },
    { id: 'inventario', label: 'Inventário', conteudo: <Inventario /> },
    { id: 'ajustes', label: 'Ajustes', conteudo: <Ajustes /> },
    { id: 'anotacoes', label: 'Anotações', conteudo: <Detalhes /> },
  ];
  const atual = abas.find(({ id }) => id === params.get('aba')) ?? abas[0]!;

  return (
    <>
      <Cabecalho />
      {erro && (
        <div className="mb-4">
          <ErrorMessage error={erro} />
        </div>
      )}
      <Avisos />
      <Numeros />
      {/* No celular, os Pontos de Vida vêm antes dos atributos. */}
      <div className="grid gap-6 lg:grid-cols-[18rem_minmax(0,1fr)] lg:grid-rows-[auto_1fr] print:grid-cols-1 print:grid-rows-none">
        <Vida />
        <AtributosEPericias />
        <div className="min-w-0 space-y-6">
          {!imprimindo && (
            <nav aria-label="Partes da ficha" className="flex flex-wrap gap-1 border-b border-borda">
              {abas.map(({ id, label }) => (
                <button
                  key={id}
                  type="button"
                  aria-current={id === atual.id ? 'true' : undefined}
                  onClick={() => setParams({ aba: id }, { replace: true })}
                  className={`min-h-10 border-b-2 px-3 text-sm ${id === atual.id ? 'border-destaque font-semibold text-destaque' : 'border-transparent hover:border-borda'}`}
                >
                  {label}
                </button>
              ))}
            </nav>
          )}
          {imprimindo ? abas[0]!.conteudo : atual.conteudo}
        </div>
      </div>
      {imprimindo && abas.slice(1).map(({ id, conteudo }) => <div key={id} className="mt-6">{conteudo}</div>)}
    </>
  );
}

function Cabecalho() {
  const { personagem } = useFicha();
  const { calculo, ficha } = personagem;
  const [subindo, setSubindo] = useState(false);
  const [excluindo, setExcluindo] = useState(false);
  const [erroExportar, setErroExportar] = useState<Error | null>(null);
  const excluir = useExcluirPersonagem();
  const navigate = useNavigate();

  const exportar = async () => {
    try {
      setErroExportar(null);
      const data = await api.personagens.exportar(personagem.id);
      const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }));
      const link = document.createElement('a');
      link.href = url;
      link.download = `${personagem.nome.replace(/[\\/:*?"<>|]/g, '-')}.json`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      setErroExportar(error as Error);
    }
  };

  return (
    <>
      <PageHeader title={personagem.nome}>
        <div className="flex flex-wrap gap-2 print:hidden">
          <Button variant="principal" disabled={!ficha.classe || ficha.nivel === 20} onClick={() => setSubindo(true)}>
            <TrendingUp aria-hidden className="size-4" /> Subir de nível
          </Button>
          <Link
            to={`/personagens/${personagem.id}/criar`}
            className="inline-flex min-h-10 items-center rounded-md border border-borda bg-painel px-4 text-sm font-medium hover:border-destaque"
          >
            Editar escolhas
          </Link>
          <Button onClick={() => window.print()}>
            <Printer aria-hidden className="size-4" /> Imprimir
          </Button>
          <Button onClick={exportar}>
            <Download aria-hidden className="size-4" /> Exportar
          </Button>
          <Button variant="perigo" onClick={() => setExcluindo(true)}>
            Excluir
          </Button>
        </div>
      </PageHeader>
      <p className="-mt-3 mb-4 text-suave">
        {[
          calculo.classe ? `${calculo.classe} ${calculo.nivel}` : `Nível ${calculo.nivel}`,
          calculo.subclasse,
          calculo.especie,
          calculo.antecedente,
          calculo.tamanho && `Tamanho ${calculo.tamanho}`,
          personagem.jogador && `Jogador: ${personagem.jogador}`,
        ]
          .filter(Boolean)
          .join(' · ')}
      </p>
      {erroExportar && <ErrorMessage error={erroExportar} />}
      <Dialog title="Subir de nível" open={subindo} onClose={() => setSubindo(false)}>
        <SubirNivel onClose={() => setSubindo(false)} />
      </Dialog>
      <ConfirmDialog
        title="Mover para a lixeira?"
        confirmLabel="Mover para a lixeira"
        open={excluindo}
        pending={excluir.isPending}
        error={excluir.error}
        onConfirm={() => excluir.mutate(personagem.id, { onSuccess: () => navigate('/personagens') })}
        onClose={() => setExcluindo(false)}
      >
        <p>Você poderá restaurar “{personagem.nome}” depois, com todos os dados.</p>
      </ConfirmDialog>
    </>
  );
}

function Avisos() {
  const { calculo, id } = useFicha().personagem;
  const { pendencias, alertas } = calculo;
  if (!pendencias.length && !alertas.length) return null;
  return (
    <div className="mb-6 space-y-3 print:hidden">
      {pendencias.length > 0 && (
        <details className="rounded-lg border border-destaque bg-painel p-4">
          <summary className="cursor-pointer font-medium">
            {pendencias.length === 1 ? 'Falta' : 'Faltam'} {plural(pendencias.length, 'escolha', 'escolhas')} para
            terminar a ficha
          </summary>
          <ul className="mt-3 space-y-1">
            {pendencias.map(({ etapa, texto }) => (
              <li key={texto}>
                <Link
                  to={`/personagens/${id}/criar?etapa=${etapaDaPendencia(etapa)}`}
                  className="text-destaque underline"
                >
                  {texto}
                </Link>
              </li>
            ))}
          </ul>
        </details>
      )}
      {alertas.length > 0 && (
        <ul className="space-y-1 rounded-lg border border-perigo bg-painel p-4 text-sm">
          {alertas.map((alerta) => (
            <li key={alerta}>{alerta}</li>
          ))}
        </ul>
      )}
    </div>
  );
}

const caixa = 'rounded-lg border border-borda bg-painel p-3 text-center';

function Numeros() {
  const { personagem, estado: mudar, ficha: mudarFicha } = useFicha();
  const { calculo, estado, ficha } = personagem;
  const destaque = 'text-2xl font-semibold';
  return (
    <>
      <dl className="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-5 print:grid-cols-5">
        <div className={caixa}>
          <dt className="text-sm text-suave">Classe de Armadura</dt>
          <dd>
            <Numero label="Classe de Armadura" resultado={calculo.classe_armadura} className={destaque} />
          </dd>
        </div>
        <div className={caixa}>
          <dt className="text-sm text-suave">Iniciativa</dt>
          <dd>
            <Numero sinal label="Iniciativa" resultado={calculo.iniciativa} className={destaque} />
          </dd>
        </div>
        <div className={caixa}>
          <dt className="text-sm text-suave">Deslocamento</dt>
          <dd>
            <Numero label="Deslocamento" sufixo=" m" resultado={calculo.deslocamento} className={destaque} />
            {calculo.outros_deslocamentos.map((texto) => (
              <span key={texto} className="block text-sm">
                {texto}
              </span>
            ))}
          </dd>
        </div>
        <div className={caixa}>
          <dt className="text-sm text-suave">Proficiência</dt>
          <dd>
            <Numero sinal label="Bônus de Proficiência" resultado={calculo.bonus_proficiencia} className={destaque} />
          </dd>
        </div>
        <div className={caixa}>
          <dt className="text-sm text-suave">Percepção Passiva</dt>
          <dd>
            <Numero label="Percepção Passiva" resultado={calculo.percepcao_passiva} className={destaque} />
          </dd>
        </div>
      </dl>
      <div className="mb-6 flex flex-wrap items-center gap-x-6 gap-y-3 text-sm">
        <button
          type="button"
          aria-pressed={estado.inspiracao}
          onClick={() => mudar({ inspiracao: !estado.inspiracao })}
          className={`inline-flex min-h-10 items-center gap-2 rounded-full border px-4 ${estado.inspiracao ? 'border-destaque bg-destaque/10 font-medium' : 'border-borda'}`}
        >
          <Star aria-hidden className={`size-4 text-destaque ${estado.inspiracao ? 'fill-current' : ''}`} />
          Inspiração Heroica
        </button>
        <label className="flex items-center gap-2">
          XP
          <NumberInput className="w-28" max={10_000_000} value={ficha.xp ?? 0} onCommit={(xp) => mudarFicha({ xp })} />
          {calculo.xp_proximo !== null && (
            <span className={(ficha.xp ?? 0) >= calculo.xp_proximo ? 'font-medium text-destaque' : 'text-suave'}>
              {(ficha.xp ?? 0) >= calculo.xp_proximo
                ? 'Já pode subir de nível'
                : `Próximo nível: ${formatNumber(calculo.xp_proximo)}`}
            </span>
          )}
        </label>
        {estado.concentracao && (
          <p className="flex items-center gap-2 rounded-full border border-destaque py-1 pr-1 pl-4">
            Concentração: <strong>{estado.concentracao}</strong>
            <button
              type="button"
              onClick={() => mudar({ concentracao: null })}
              className="rounded-full px-3 py-1 underline print:hidden"
            >
              Encerrar
            </button>
          </p>
        )}
      </div>
    </>
  );
}

const GRAU: Record<string, [string, string]> = {
  proficiente: ['●', 'proficiente'],
  especialista: ['◆', 'especialista'],
  metade: ['◐', 'metade da proficiência'],
  nenhuma: ['○', 'sem proficiência'],
};

const Marca = ({ grau }: { grau: string }) => (
  <span className="w-4 text-center text-destaque" title={GRAU[grau]?.[1]}>
    <span aria-hidden>{GRAU[grau]?.[0]}</span>
    <span className="sr-only">{GRAU[grau]?.[1]}</span>
  </span>
);

function AtributosEPericias() {
  const { calculo } = useFicha().personagem;
  return (
    <section aria-label="Atributos e perícias" className="grid content-start gap-3 sm:grid-cols-2 lg:col-start-1 lg:row-span-2 lg:row-start-1 lg:grid-cols-1 print:order-first print:col-auto print:row-auto print:grid-cols-3">
      {calculo.atributos.map((atributo) => (
        <div key={atributo.nome} className="break-inside-avoid rounded-lg border border-borda bg-painel p-3">
          <div className="mb-1 flex items-baseline justify-between gap-2">
            <h2 className="text-base">{atributo.nome}</h2>
            <p className="whitespace-nowrap">
              <strong className="text-xl">{formatSigned(atributo.modificador)}</strong>{' '}
              <span className="text-sm text-suave">
                (<Numero label={atributo.nome} resultado={atributo.valor} />)
              </span>
            </p>
          </div>
          <ul className="text-sm">
            <li className="flex items-center gap-2 py-0.5">
              <Marca grau={atributo.proficiente ? 'proficiente' : 'nenhuma'} />
              <span className="flex-1">Salvaguarda</span>
              <Numero sinal label={`Salvaguarda de ${atributo.nome}`} resultado={atributo.salvaguarda} />
            </li>
            {calculo.pericias
              .filter((pericia) => pericia.atributo === atributo.nome)
              .map((pericia) => (
                <li key={pericia.nome} className="flex items-center gap-2 py-0.5">
                  <Marca grau={pericia.grau} />
                  <span className="flex-1">{pericia.nome}</span>
                  <Numero sinal label={pericia.nome} resultado={pericia.total} />
                </li>
              ))}
          </ul>
        </div>
      ))}
    </section>
  );
}
