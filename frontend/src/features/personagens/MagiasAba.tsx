import { useState } from 'react';
import { Link } from 'react-router-dom';

import { Button, Dialog, Panel } from '@/components/ui';
import { useMagias } from '@/features/biblioteca/queries';
import type { Calculo, MagiaLista } from '@/types';
import { useFicha } from './contexto';
import { nomeCirculo } from './Escolhas';
import { NomeDoLivro, Numero, Usos } from './partes';

type MagiaFicha = Calculo['magias'][number];

const PREPARO: Record<string, string> = { sempre: 'Sempre preparada', grimorio: 'No livro, não preparada' };

export function MagiasAba() {
  const { personagem, estado: mudar } = useFicha();
  const { calculo, estado } = personagem;
  const { data } = useMagias();
  const [conjurando, setConjurando] = useState<MagiaFicha | null>(null);
  const doLivro = new Map(data?.map((magia) => [magia.chave, magia]));
  const circulos = [...new Set(calculo.magias.map(({ circulo }) => circulo ?? 0))].sort((a, b) => a - b);
  const { pacto } = calculo;

  return (
    <div className="space-y-6">
      <Panel title="Conjuração">
        <dl className="flex flex-wrap gap-x-8 gap-y-3">
          {calculo.conjuracoes.map((item) => (
            <div key={`${item.origem} ${item.atributo}`}>
              <dt className="text-sm text-suave">
                {item.origem} ({item.atributo})
              </dt>
              <dd>
                CD <Numero label={`CD de ${item.origem}`} resultado={item.cd} className="font-semibold" /> · Ataque{' '}
                <Numero sinal label={`Ataque de ${item.origem}`} resultado={item.ataque} className="font-semibold" />
              </dd>
            </div>
          ))}
        </dl>
        {(calculo.espacos.length > 0 || pacto) && (
          <ul className="mt-4 grid gap-x-8 gap-y-2 border-t border-borda pt-4 sm:grid-cols-2">
            {calculo.espacos.map(({ circulo, total }) => (
              <li key={circulo} className="flex items-center justify-between gap-3">
                {nomeCirculo(circulo)}
                <Usos
                  nome={`Espaços de ${circulo}º círculo`}
                  total={total}
                  gastos={estado.espacos_gastos?.[String(circulo)] ?? 0}
                  onChange={(gastos) => mudar({ espacos_gastos: { [circulo]: gastos } })}
                />
              </li>
            ))}
            {pacto && (
              <li className="flex items-center justify-between gap-3">
                Pacto ({pacto.circulo}º círculo)
                <Usos
                  nome="Espaços de pacto"
                  total={pacto.total}
                  gastos={estado.pacto_gastos ?? 0}
                  onChange={(pacto_gastos) => mudar({ pacto_gastos })}
                />
              </li>
            )}
          </ul>
        )}
      </Panel>
      {circulos.map((circulo) => (
        <Panel key={circulo} title={nomeCirculo(circulo)}>
          <ul className="divide-y divide-borda">
            {calculo.magias
              .filter((magia) => (magia.circulo ?? 0) === circulo)
              .map((magia) => (
                <Linha
                  key={`${magia.nome} ${magia.origem}`}
                  magia={magia}
                  dados={doLivro.get(magia.chave ?? '')}
                  onCast={() => setConjurando(magia)}
                />
              ))}
          </ul>
        </Panel>
      ))}
      <Link
        to={`/personagens/${personagem.id}/criar?etapa=magias`}
        className="inline-block text-destaque underline print:hidden"
      >
        Trocar magias
      </Link>
      <Dialog title={`Conjurar ${conjurando?.nome ?? ''}`} open={conjurando !== null} onClose={() => setConjurando(null)}>
        {conjurando && (
          <Conjurar
            magia={conjurando}
            dados={doLivro.get(conjurando.chave ?? '')}
            onClose={() => setConjurando(null)}
          />
        )}
      </Dialog>
    </div>
  );
}

function Linha({ magia, dados, onCast }: { magia: MagiaFicha; dados: MagiaLista | undefined; onCast: () => void }) {
  return (
    <li className="flex items-center justify-between gap-3 py-2">
      <div className={`min-w-0 ${magia.preparo === 'grimorio' ? 'text-suave' : ''}`}>
        <NomeDoLivro nome={magia.nome} chave={magia.chave} />
        <p className="text-sm text-suave">
          {[
            dados?.tempo_conjuracao,
            dados?.alcance,
            dados?.concentracao && 'Concentração',
            dados?.ritual && 'Ritual',
            magia.origem,
            magia.circulo ? PREPARO[magia.preparo] : null,
          ]
            .filter(Boolean)
            .join(' · ')}
        </p>
      </div>
      {(magia.circulo || dados?.concentracao) && (magia.preparo !== 'grimorio' || dados?.ritual) ? (
        <Button className="shrink-0 print:hidden" aria-label={`Conjurar ${magia.nome}`} onClick={onCast}>
          Conjurar
        </Button>
      ) : null}
    </li>
  );
}

function Conjurar({ magia, dados, onClose }: { magia: MagiaFicha; dados: MagiaLista | undefined; onClose: () => void }) {
  const { personagem, estado: mudar } = useFicha();
  const { calculo, estado } = personagem;
  const circulo = magia.circulo ?? 0;
  const preparada = magia.preparo !== 'grimorio';
  const atual = estado.concentracao;

  const conjurar = (gasto: Parameters<typeof mudar>[0]) => {
    mudar({ ...gasto, ...(dados?.concentracao && { concentracao: magia.nome }) });
    onClose();
  };
  const espacos = circulo > 0 && preparada ? calculo.espacos.filter((espaco) => espaco.circulo >= circulo) : [];
  const { pacto } = calculo;
  const pactoRestante = pacto ? pacto.total - (estado.pacto_gastos ?? 0) : 0;
  return (
    <div className="space-y-4">
      {dados?.concentracao && atual && (
        <p className="rounded-md border border-destaque p-3 text-sm">
          Você está concentrado em {atual}. Conjurar esta magia encerra a anterior.
        </p>
      )}
      {(espacos.length > 0 || (pacto && preparada && circulo > 0 && pacto.circulo >= circulo)) && (
        <div>
          <p className="mb-2">Qual espaço gastar?</p>
          <div className="flex flex-wrap gap-2">
            {espacos.map((espaco) => {
              const gastos = estado.espacos_gastos?.[String(espaco.circulo)] ?? 0;
              const restam = espaco.total - gastos;
              return (
                <Button
                  key={espaco.circulo}
                  disabled={restam <= 0}
                  onClick={() => conjurar({ espacos_gastos: { [espaco.circulo]: gastos + 1 } })}
                >
                  {nomeCirculo(espaco.circulo)} (restam {restam})
                </Button>
              );
            })}
            {pacto && preparada && pacto.circulo >= circulo && (
              <Button
                disabled={pactoRestante <= 0}
                onClick={() => conjurar({ pacto_gastos: (estado.pacto_gastos ?? 0) + 1 })}
              >
                Pacto, {pacto.circulo}º círculo (restam {pactoRestante})
              </Button>
            )}
          </div>
        </div>
      )}
      <Button onClick={() => conjurar({})}>Conjurar sem gastar espaço</Button>
      <p className="text-sm text-suave">
        Sem espaço vale para truques{dados?.ritual && ', rituais'} e magias que uma característica deixa conjurar de
        graça. Marque o uso em Recursos quando houver.
      </p>
    </div>
  );
}
