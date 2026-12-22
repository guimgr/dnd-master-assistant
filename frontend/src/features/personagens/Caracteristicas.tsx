import { Trash2 } from 'lucide-react';
import { useState, type FormEvent } from 'react';

import { Button, Field, Panel, Select } from '@/components/ui';
import { formatSigned } from '@/services/formato';
import type { Calculo } from '@/types';
import { ATRIBUTOS } from './Atributos';
import { useFicha } from './contexto';
import { TextoLivro } from './partes';

const SITUACAO: Record<string, string> = {
  calculado: 'Já está nos números',
  parcial: 'Parte está nos números',
  texto: 'Aplique na mesa',
};

export function Caracteristicas({ imprimindo }: { imprimindo: boolean }) {
  const { calculo } = useFicha().personagem;
  const origens = [...new Set(calculo.caracteristicas.map(({ origem }) => origem))];
  return (
    <div className="space-y-6">
      {origens.map((origem) => (
        <Panel key={origem} title={origem}>
          <div className="divide-y divide-borda">
            {calculo.caracteristicas
              .filter((item) => item.origem === origem)
              .map((item) => (
                <details key={`${item.nome} ${item.nivel}`} open={imprimindo || undefined} className="py-2">
                  <summary className="cursor-pointer">
                    <span className="font-medium">{item.nome}</span>{' '}
                    <span className="text-sm text-suave">
                      {[item.nivel && `nível ${item.nivel}`, SITUACAO[item.situacao], `p. ${item.ref.pagina}`]
                        .filter(Boolean)
                        .join(' · ')}
                    </span>
                  </summary>
                  <div className="py-3">
                    <TextoLivro texto={item.texto} />
                  </div>
                </details>
              ))}
          </div>
        </Panel>
      ))}
      <Panel title="Treinamento e sentidos">
        <dl className="space-y-3">
          <Linha label="Armas" itens={calculo.armas} />
          <Linha label="Armaduras" itens={calculo.armaduras} />
          <Linha label="Ferramentas" itens={calculo.ferramentas} />
          <Linha label="Idiomas" itens={calculo.idiomas} />
          <Linha label="Sentidos" itens={calculo.sentidos.map((nome) => ({ nome, origem: '' }))} />
          <Linha label="Resistências" itens={calculo.resistencias.map((nome) => ({ nome, origem: '' }))} />
        </dl>
      </Panel>
    </div>
  );
}

const Linha = ({ label, itens }: { label: string; itens: Calculo['armas'] }) => (
  <div>
    <dt className="text-sm text-suave">{label}</dt>
    <dd>{itens.length ? itens.map(({ nome }) => nome).join(', ') : 'Nenhum'}</dd>
  </div>
);

// Ajustes

const ALVOS: [string, string][] = [
  ['ca', 'Classe de Armadura'],
  ['pv', 'Pontos de Vida máximos'],
  ['iniciativa', 'Iniciativa'],
  ['deslocamento', 'Deslocamento (metros)'],
  ['ataque', 'Acerto com armas'],
  ['dano', 'Dano com armas'],
  ['cd_magia', 'CD de magia'],
  ['ataque_magia', 'Ataque de magia'],
  ['percepcao_passiva', 'Percepção Passiva'],
  ['salvaguardas', 'Todas as salvaguardas'],
  ['pericias', 'Todas as perícias'],
  ...ATRIBUTOS.map((nome): [string, string] => [`atributo:${nome}`, nome]),
  ...ATRIBUTOS.map((nome): [string, string] => [`salvaguarda:${nome}`, `Salvaguarda de ${nome}`]),
];

/** Itens mágicos, regras da mesa e o que o motor ainda não calcula. */
export function Ajustes() {
  const { personagem, ficha } = useFicha();
  const ajustes = personagem.ficha.ajustes ?? [];
  const alvos: [string, string][] = [
    ...ALVOS,
    ...personagem.calculo.pericias.map(({ nome }): [string, string] => [`pericia:${nome}`, `Perícia ${nome}`]),
  ];
  const [alvo, setAlvo] = useState('ca');
  const [valor, setValor] = useState('');
  const [motivo, setMotivo] = useState('');
  const numero = Number(valor.replace(',', '.').replace('−', '-'));
  const valido = valor.trim() !== '' && Number.isFinite(numero) && numero !== 0 && Math.abs(numero) <= 1000;
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (!valido) return;
    ficha({ ajustes: [...ajustes, { alvo: alvo as (typeof ajustes)[number]['alvo'], valor: numero, motivo }] });
    setValor('');
    setMotivo('');
  };
  return (
    <Panel title="Ajustes manuais">
      <p className="mb-4 text-sm text-suave">
        Use para itens mágicos, regras da mesa e características que a ficha não calcula. Cada ajuste aparece na conta
        do número que ele muda.
      </p>
      <ul className="mb-4 divide-y divide-borda">
        {ajustes.map((ajuste, index) => (
          <li key={index} className="flex items-center gap-3 py-2">
            <span className="w-12 text-right font-semibold">{formatSigned(ajuste.valor)}</span>
            <span className="min-w-0 flex-1">
              {alvos.find(([id]) => id === ajuste.alvo)?.[1] ?? ajuste.alvo}
              {ajuste.motivo && <span className="block text-sm text-suave">{ajuste.motivo}</span>}
            </span>
            <button
              type="button"
              aria-label={`Remover ajuste ${index + 1}`}
              title="Remover"
              onClick={() => ficha({ ajustes: ajustes.toSpliced(index, 1) })}
              className="inline-flex size-9 items-center justify-center rounded-md text-suave hover:text-perigo print:hidden"
            >
              <Trash2 aria-hidden className="size-4" />
            </button>
          </li>
        ))}
      </ul>
      <form onSubmit={submit} className="grid items-end gap-3 sm:grid-cols-[1fr_6rem_1fr_auto] print:hidden">
        <Select label="O que muda" value={alvo} onChange={(event) => setAlvo(event.target.value)}>
          {alvos.map(([id, label]) => (
            <option key={id} value={id}>
              {label}
            </option>
          ))}
        </Select>
        <Field label="Quanto" placeholder="+1" value={valor} onChange={(event) => setValor(event.target.value)} />
        <Field label="Motivo" maxLength={120} value={motivo} onChange={(event) => setMotivo(event.target.value)} />
        <Button type="submit" disabled={!valido}>
          Adicionar
        </Button>
      </form>
    </Panel>
  );
}

