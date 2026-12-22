import { Panel, Select } from '@/components/ui';
import { formatSigned } from '@/services/formato';
import { useRegistros } from '@/features/biblioteca/queries';
import { useFicha } from './contexto';
import { LerNoLivro, NomeDoLivro, Numero, Usos } from './partes';

const EXAUSTAO = 'phb:condicao:exaustao';
const RECARGA = {
  curto: 'volta no Descanso Curto ou Longo',
  curto_um: 'volta 1 no Descanso Curto e tudo no Longo',
  longo: 'volta no Descanso Longo',
} as Record<string, string>;

export function Combate() {
  return (
    <div className="space-y-6">
      <Ataques />
      <Recursos />
      <Condicoes />
    </div>
  );
}

function Ataques() {
  const { calculo } = useFicha().personagem;
  return (
    <Panel title="Ataques">
      {calculo.ataques_por_acao > 1 && (
        <p className="mb-3 text-sm">
          {calculo.ataques_por_acao} ataques em cada ação Atacar.
        </p>
      )}
      <div className="overflow-x-auto">
        <table className="w-full min-w-md print:min-w-0">
          <thead>
            <tr className="border-b border-borda text-left text-sm text-suave">
              <th className="py-2 pr-3 font-medium">Ataque</th>
              <th className="py-2 pr-3 font-medium">Acerto</th>
              <th className="py-2 pr-3 font-medium">Dano</th>
              <th className="py-2 font-medium">Alcance</th>
            </tr>
          </thead>
          <tbody>
            {calculo.ataques.map((ataque) => (
              <tr key={ataque.id} className="border-b border-borda align-top last:border-0">
                <td className="py-2 pr-3">
                  <NomeDoLivro nome={ataque.nome} chave={ataque.chave} />
                  <p className="text-sm text-suave">
                    {[...ataque.propriedades, ataque.maestria && `Maestria: ${ataque.maestria}`, ...ataque.notas]
                      .filter(Boolean)
                      .join(' · ')}
                  </p>
                </td>
                <td className="py-2 pr-3">
                  <Numero sinal label={`Acerto com ${ataque.nome}`} resultado={ataque.bonus} className="font-semibold" />
                </td>
                <td className="py-2 pr-3 whitespace-nowrap">
                  {ataque.dano}
                  {ataque.bonus_dano.valor !== 0 && (
                    <Numero sinal label={`Dano de ${ataque.nome}`} resultado={ataque.bonus_dano}>
                      {formatSigned(ataque.bonus_dano.valor)}
                    </Numero>
                  )}{' '}
                  <span className="text-sm text-suave">{ataque.tipo_dano}</span>
                </td>
                <td className="py-2 text-sm">{ataque.alcance}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-3 text-sm text-suave">Aparecem todas as armas do inventário.</p>
    </Panel>
  );
}

function Recursos() {
  const { personagem, estado } = useFicha();
  const { recursos } = personagem.calculo;
  if (!recursos.length) return null;
  return (
    <Panel title="Recursos">
      <ul className="divide-y divide-borda">
        {recursos.map((recurso) => (
          <li key={recurso.nome} className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
            <div className="min-w-0">
              <p className="font-medium">{recurso.nome}</p>
              <p className="text-sm text-suave">
                {[recurso.detalhe, RECARGA[recurso.recarga], `p. ${recurso.ref.pagina}`].filter(Boolean).join(' · ')}
              </p>
            </div>
            <Usos
              nome={recurso.nome}
              total={recurso.maximo}
              gastos={personagem.estado.recursos_gastos?.[recurso.nome] ?? 0}
              onChange={(gastos) => estado({ recursos_gastos: { [recurso.nome]: gastos } })}
            />
          </li>
        ))}
      </ul>
    </Panel>
  );
}

function Condicoes() {
  const { personagem, estado: mudar } = useFicha();
  const { data } = useRegistros({ livro: 'phb', categoria: 'condicao' });
  const ativas = personagem.estado.condicoes ?? [];
  const condicoes = data?.registros.filter(({ chave }) => chave !== EXAUSTAO) ?? [];
  return (
    <Panel title="Condições">
      <ul className="flex flex-wrap gap-2">
        {condicoes.map(({ chave, nome }) => {
          const ativa = ativas.includes(chave);
          return (
            <li
              key={chave}
              className={`flex items-center rounded-full border pl-3 ${ativa ? 'border-perigo bg-perigo/10 font-medium' : 'border-borda print:hidden'}`}
            >
              <button
                type="button"
                aria-pressed={ativa}
                onClick={() => mudar({ condicoes: ativa ? ativas.filter((item) => item !== chave) : [...ativas, chave] })}
                className="min-h-9 text-sm"
              >
                {nome}
              </button>
              <LerNoLivro nome={nome} chave={chave} />
            </li>
          );
        })}
      </ul>
      <p className="mt-2 text-sm text-suave">
        As condições ficam marcadas, mas só a Exaustão muda os números da ficha.
      </p>
      <div className="mt-4 flex items-end gap-1">
        <div className="w-40">
          <Select
            label="Nível de Exaustão"
            value={personagem.estado.exaustao}
            onChange={(event) => mudar({ exaustao: Number(event.target.value) })}
          >
            {[0, 1, 2, 3, 4, 5, 6].map((nivel) => (
              <option key={nivel} value={nivel}>
                {nivel === 0 ? 'Nenhuma' : nivel === 6 ? '6 (morte)' : nivel}
              </option>
            ))}
          </Select>
        </div>
        <LerNoLivro nome="Exaustão" chave={EXAUSTAO} />
      </div>
    </Panel>
  );
}
