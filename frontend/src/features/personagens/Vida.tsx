import { Dices, Heart, Moon, Shield, Sun, Swords } from 'lucide-react';
import { useState, type FormEvent } from 'react';

import { Button, Dialog, ErrorMessage, NumberInput, Panel } from '@/components/ui';
import { formatSigned, plural } from '@/services/formato';
import { useFicha } from './contexto';
import { rolar } from './dados';
import { Numero } from './partes';

export function Vida() {
  const { personagem, alterar, estado: mudar } = useFicha();
  const { calculo, estado } = personagem;
  const [valor, setValor] = useState('');
  const [critico, setCritico] = useState(false);
  const [testeConcentracao, setTesteConcentracao] = useState<number | null>(null);
  const [descanso, setDescanso] = useState<'curto' | 'longo' | null>(null);
  const maximo = calculo.pontos_vida.valor;
  const atual = estado.pv_atual ?? maximo;
  const quantia = /^\d{1,4}$/.test(valor.trim()) ? Number(valor) : 0;

  const aplicar = (tipo: 'dano' | 'cura' | 'temporarios') => {
    if (!quantia) return;
    alterar({ acao: 'pv', tipo, valor: quantia, critico: tipo === 'dano' && atual === 0 && critico });
    // p. 364: 10 ou metade do dano, o que for maior, até 30.
    if (tipo === 'dano' && estado.concentracao)
      setTesteConcentracao(Math.min(30, Math.max(10, Math.floor(quantia / 2))));
    setValor('');
    setCritico(false);
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    aplicar('dano');
  };

  return (
    <Panel title="Pontos de Vida">
      <div className="flex flex-wrap items-end gap-x-6 gap-y-3">
        <p className="text-4xl font-semibold">
          <span aria-label={`Pontos de Vida atuais: ${atual}`}>{atual}</span>
          <span className="text-2xl font-normal text-suave">
            {' / '}
            <Numero label="Pontos de Vida máximos" resultado={calculo.pontos_vida} />
          </span>
        </p>
        <label className="flex items-center gap-2 text-sm">
          PV Temporários
          <NumberInput
            className="w-16"
            max={999}
            value={estado.pv_temporarios ?? 0}
            onCommit={(pv_temporarios) => mudar({ pv_temporarios })}
          />
        </label>
      </div>
      <div className="mt-3 h-2 overflow-hidden rounded-full bg-borda print:hidden">
        <div
          className={`h-full ${atual * 2 > maximo ? 'bg-destaque' : 'bg-perigo'}`}
          style={{ width: `${maximo ? Math.min(100, (atual / maximo) * 100) : 0}%` }}
        />
      </div>

      <form onSubmit={submit} className="mt-4 flex flex-wrap items-center gap-2 print:hidden">
        <input
          inputMode="numeric"
          aria-label="Quantidade de pontos"
          placeholder="0"
          value={valor}
          onChange={(event) => setValor(event.target.value)}
          className="min-h-10 w-20 rounded-md border border-borda bg-fundo px-2 text-center text-lg"
        />
        <Button type="submit" variant="perigo" disabled={!quantia}>
          <Swords aria-hidden className="size-4" /> Dano
        </Button>
        <Button disabled={!quantia || estado.morto} onClick={() => aplicar('cura')}>
          <Heart aria-hidden className="size-4" /> Cura
        </Button>
        <Button disabled={!quantia} onClick={() => aplicar('temporarios')}>
          <Shield aria-hidden className="size-4" /> Temporários
        </Button>
        {atual === 0 && !estado.morto && (
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={critico} onChange={(event) => setCritico(event.target.checked)} className="size-4 accent-destaque" />
            Acerto Crítico
          </label>
        )}
      </form>

      {estado.concentracao && testeConcentracao !== null && (
        <div role="alert" className="mt-3 flex flex-wrap items-center gap-3 rounded-md border border-destaque p-3 text-sm">
          <p className="flex-1">
            Para manter a Concentração: salvaguarda de Constituição, CD {testeConcentracao} (você soma{' '}
            {formatSigned(calculo.atributos.find(({ nome }) => nome === 'Constituição')?.salvaguarda.valor ?? 0)}).
          </p>
          <Button onClick={() => setTesteConcentracao(null)}>Mantive</Button>
          <Button
            onClick={() => {
              setTesteConcentracao(null);
              mudar({ concentracao: null });
            }}
          >
            Perdi
          </Button>
        </div>
      )}
      {(atual === 0 || estado.morto) && maximo > 0 && <Morte />}

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-borda pt-4">
        <p className="text-sm">
          Dados de Vida:{' '}
          {calculo.dados_vida.map(({ lados, total }, index) => (
            <span key={lados}>
              {index > 0 && ' · '}
              <strong>{total - (estado.dados_vida_gastos?.[lados] ?? 0)}</strong> de {total} (d{lados})
            </span>
          ))}
        </p>
        <div className="flex gap-2 print:hidden">
          <Button disabled={atual < 1 || estado.morto} onClick={() => setDescanso('curto')}>
            <Sun aria-hidden className="size-4" /> Descanso Curto
          </Button>
          <Button disabled={atual < 1 || estado.morto} onClick={() => setDescanso('longo')}>
            <Moon aria-hidden className="size-4" /> Descanso Longo
          </Button>
        </div>
      </div>
      <Dialog title="Descanso Curto" open={descanso === 'curto'} onClose={() => setDescanso(null)}>
        <DescansoCurto onClose={() => setDescanso(null)} />
      </Dialog>
      <Dialog title="Descanso Longo" open={descanso === 'longo'} onClose={() => setDescanso(null)}>
        <p>
          Recupera todos os Pontos de Vida, Dados de Vida, espaços de magia e recursos, e reduz a Exaustão em 1. Os PV
          Temporários e a Concentração acabam.
        </p>
        <div className="mt-4 flex justify-end gap-2">
          <Button onClick={() => setDescanso(null)}>Cancelar</Button>
          <Button
            variant="principal"
            onClick={() => {
              alterar({ acao: 'descansar', tipo: 'longo' });
              setDescanso(null);
            }}
          >
            Descansar
          </Button>
        </div>
      </Dialog>
    </Panel>
  );
}

/** Livro do Jogador, p. 28-29. */
function Morte() {
  const { personagem, estado: mudar, alterar } = useFicha();
  const { estado } = personagem;
  const [ultimo, setUltimo] = useState<number | null>(null);
  const sucessos = estado.sucessos_morte ?? 0;
  const falhas = estado.falhas_morte ?? 0;
  const estavel = sucessos >= 3;

  if (estado.morto)
    return (
      <div className="mt-4 flex flex-wrap items-center gap-3 rounded-md border border-perigo p-3">
        <p className="flex-1 font-semibold text-perigo">Personagem morto</p>
        <Button onClick={() => mudar({ morto: false })}>Trazer de volta</Button>
      </div>
    );

  const contar = (campo: 'sucessos_morte' | 'falhas_morte', quantos = 1) =>
    mudar({ [campo]: Math.min(3, (campo === 'sucessos_morte' ? sucessos : falhas) + quantos) });
  const jogar = () => {
    const dado = rolar(20);
    setUltimo(dado);
    if (dado === 20) alterar({ acao: 'pv', tipo: 'cura', valor: 1 });
    else if (dado === 1) contar('falhas_morte', 2);
    else contar(dado >= 10 ? 'sucessos_morte' : 'falhas_morte');
  };
  return (
    <div className="mt-4 rounded-md border border-perigo p-3">
      <p className="mb-2 font-semibold">{estavel ? 'Inconsciente e estável' : 'Salvaguarda Contra a Morte'}</p>
      <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
        <Contagem label="Sucessos" valor={sucessos} />
        <Contagem label="Falhas" valor={falhas} />
        {!estavel && (
          <div className="flex flex-wrap gap-2 print:hidden">
            <Button onClick={jogar}>
              <Dices aria-hidden className="size-4" /> Jogar d20
            </Button>
            <Button onClick={() => contar('sucessos_morte')}>Sucesso</Button>
            <Button onClick={() => contar('falhas_morte')}>Falha</Button>
          </div>
        )}
      </div>
      {ultimo !== null && (
        <p role="status" className="mt-2 text-sm text-suave">
          Último resultado: {ultimo}
        </p>
      )}
    </div>
  );
}

const Contagem = ({ label, valor }: { label: string; valor: number }) => (
  <p className="flex items-center gap-2 text-sm" aria-label={`${label}: ${valor} de 3`}>
    {label}
    {[1, 2, 3].map((item) => (
      <span
        key={item}
        className={`size-4 rounded-full border-2 border-perigo ${valor >= item ? 'bg-perigo' : ''}`}
      />
    ))}
  </p>
);

function DescansoCurto({ onClose }: { onClose: () => void }) {
  const { personagem, alterarEEsperar, gravando } = useFicha();
  const { calculo, estado } = personagem;
  const [dados, setDados] = useState<{ lados: number; resultado: number }[]>([]);
  const [erro, setErro] = useState<Error | null>(null);
  const tipos = calculo.dados_vida.map(({ lados, total }) => ({
    lados,
    restantes:
      total - (estado.dados_vida_gastos?.[lados] ?? 0) - dados.filter((dado) => dado.lados === lados).length,
  }));
  const constituicao = calculo.atributos.find(({ nome }) => nome === 'Constituição')?.modificador ?? 0;
  const cura = dados.reduce((soma, dado) => soma + Math.max(1, dado.resultado + constituicao), 0);
  const terminar = () =>
    alterarEEsperar({ acao: 'descansar', tipo: 'curto', dados }).then(onClose, (error: Error) => setErro(error));
  return (
    <div className="space-y-4">
      <p>
        Gaste Dados de Vida para se curar. Cada um cura o resultado {formatSigned(constituicao)} (Constituição), no
        mínimo 1.
      </p>
      <div className="flex flex-wrap gap-2">
        {tipos.map(({ lados, restantes }) => (
          <Button
            key={lados}
            disabled={restantes <= 0}
            onClick={() => setDados([...dados, { lados, resultado: rolar(lados) }])}
          >
            <Dices aria-hidden className="size-4" /> Gastar um d{lados} ({plural(restantes, 'resta', 'restam')})
          </Button>
        ))}
      </div>
      {dados.length > 0 && (
        <>
          <p className="text-sm text-suave">Jogou na mesa? Troque o resultado abaixo.</p>
          <div className="flex flex-wrap gap-2">
            {dados.map((dado, index) => (
              <label key={index} className="flex items-center gap-1 text-sm">
                d{dado.lados}
                <NumberInput
                  aria-label={`Resultado do dado ${index + 1}`}
                  className="w-16"
                  min={1}
                  max={dado.lados}
                  value={dado.resultado}
                  onCommit={(resultado) => setDados(dados.with(index, { ...dado, resultado }))}
                />
              </label>
            ))}
          </div>
          <p role="status">
            Cura total: <strong>{cura}</strong>
          </p>
        </>
      )}
      {erro && <ErrorMessage error={erro} />}
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancelar</Button>
        <Button variant="principal" disabled={gravando} onClick={terminar}>
          Terminar o descanso
        </Button>
      </div>
    </div>
  );
}
