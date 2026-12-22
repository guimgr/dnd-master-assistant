import { Dices } from 'lucide-react';

import { Button, NumberInput } from '@/components/ui';
import { formatSigned } from '@/services/formato';
import type { Ficha } from '@/types';
import { useFicha } from './contexto';
import { rolarAtributo } from './dados';
import { Numero, Passo } from './partes';

type Atributo = 'Força' | 'Destreza' | 'Constituição' | 'Inteligência' | 'Sabedoria' | 'Carisma';
type Valores = Record<Atributo, number | null>;
type Metodo = NonNullable<Ficha['metodo_atributos']>;

export const ATRIBUTOS: Atributo[] = ['Força', 'Destreza', 'Constituição', 'Inteligência', 'Sabedoria', 'Carisma'];

// Livro do Jogador, p. 38. O motor confere os mesmos números.
const PADRAO = [15, 14, 13, 12, 10, 8];
const PONTOS = 27;
const CUSTO: Record<number, number> = { 8: 0, 9: 1, 10: 2, 11: 3, 12: 4, 13: 5, 14: 7, 15: 9 };

const METODOS: { id: Metodo; label: string; ajuda: string }[] = [
  { id: 'padrao', label: 'Conjunto padrão', ajuda: 'Distribua 15, 14, 13, 12, 10 e 8.' },
  { id: 'pontos', label: 'Compra de pontos', ajuda: 'Gaste 27 pontos. Cada atributo vai de 8 a 15.' },
  { id: 'rolagem', label: 'Jogar dados', ajuda: 'Seis vezes 4d6, somando os três maiores.' },
  { id: 'manual', label: 'Digitar', ajuda: 'Para valores combinados com o mestre ou dados jogados na mesa.' },
];

const todos = (valor: number | null) => Object.fromEntries(ATRIBUTOS.map((nome) => [nome, valor])) as Valores;

export function AtributosEtapa() {
  const { personagem, ficha } = useFicha();
  const { calculo } = personagem;
  const metodo = personagem.ficha.metodo_atributos ?? 'padrao';
  const valores = { ...todos(null), ...personagem.ficha.atributos };
  const rolagens = personagem.ficha.rolagens ?? [];
  const pendencias = calculo.pendencias.filter(({ etapa }) => etapa === 'atributos');

  const trocarMetodo = (novo: Metodo) =>
    ficha({
      metodo_atributos: novo,
      ...(novo !== 'manual' && { atributos: todos(novo === 'pontos' ? 8 : null) }),
      ...(novo === 'rolagem' && { rolagens: [] }),
    });
  const definir = (nome: Atributo, valor: number | null) => ficha({ atributos: { [nome]: valor } });
  const gasto = ATRIBUTOS.reduce((soma, nome) => soma + (CUSTO[valores[nome] ?? 8] ?? 0), 0);

  return (
    <>
      <fieldset>
        <legend className="mb-2 font-semibold">Como definir os valores</legend>
        <div className="grid gap-2 sm:grid-cols-2">
          {METODOS.map((item) => (
            <label
              key={item.id}
              className={`flex cursor-pointer gap-2 rounded-md border p-3 ${metodo === item.id ? 'border-destaque bg-destaque/10' : 'border-borda bg-painel'}`}
            >
              <input
                type="radio"
                name="metodo"
                checked={metodo === item.id}
                onChange={() => trocarMetodo(item.id)}
                className="mt-1 size-4 accent-destaque"
              />
              <span>
                {item.label}
                <span className="block text-sm text-suave">{item.ajuda}</span>
              </span>
            </label>
          ))}
        </div>
      </fieldset>

      {metodo === 'rolagem' && (
        <div className="flex flex-wrap items-center gap-3">
          <Button
            onClick={() => ficha({ rolagens: Array.from({ length: 6 }, rolarAtributo), atributos: todos(null) })}
          >
            <Dices aria-hidden className="size-4" /> {rolagens.length ? 'Jogar de novo' : 'Jogar os dados'}
          </Button>
          {rolagens.length > 0 && <p role="status">Resultados: {rolagens.toSorted((a, b) => b - a).join(', ')}</p>}
        </div>
      )}
      {metodo === 'pontos' && (
        <p role="status" className={gasto > PONTOS ? 'text-perigo' : ''}>
          Pontos usados: <strong>{gasto}</strong> de {PONTOS}
        </p>
      )}
      {metodo === 'padrao' && calculo.sugestao_atributos && (
        <Button onClick={() => ficha({ atributos: calculo.sugestao_atributos as Valores })}>
          Usar a sugestão do livro para {calculo.classes[0]?.nome}
        </Button>
      )}

      <div className="overflow-x-auto rounded-lg border border-borda bg-painel">
        <table className="w-full">
          <thead>
            <tr className="border-b border-borda text-left text-sm text-suave">
              <th className="p-3 font-medium">Atributo</th>
              <th className="p-3 font-medium">Valor</th>
              <th className="p-3 font-medium">Final</th>
              <th className="p-3 font-medium">Modificador</th>
            </tr>
          </thead>
          <tbody>
            {calculo.atributos.map((linha) => {
              const nome = linha.nome as Atributo;
              return (
                <tr key={nome} className="border-b border-borda last:border-0">
                  <th scope="row" className="p-3 text-left font-medium">
                    {nome}
                  </th>
                  <td className="p-3">
                    <Campo
                      nome={nome}
                      metodo={metodo}
                      valores={valores}
                      conjunto={metodo === 'rolagem' ? rolagens : PADRAO}
                      onChange={(valor) => definir(nome, valor)}
                    />
                  </td>
                  <td className="p-3">{valores[nome] ? <Numero label={nome} resultado={linha.valor} /> : '—'}</td>
                  <td className="p-3 text-lg font-semibold">{valores[nome] ? formatSigned(linha.modificador) : '—'}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {pendencias.length > 0 && (
        <ul className="text-sm text-suave">
          {pendencias.map(({ texto }) => (
            <li key={texto}>{texto}</li>
          ))}
        </ul>
      )}
    </>
  );
}

function Campo({
  nome,
  metodo,
  valores,
  conjunto,
  onChange,
}: {
  nome: Atributo;
  metodo: Metodo;
  valores: Valores;
  conjunto: number[];
  onChange: (valor: number | null) => void;
}) {
  const valor = valores[nome];
  if (metodo === 'pontos') {
    const atual = valor ?? 8;
    return (
      <span className="inline-flex items-center gap-2">
        <Passo label={`Diminuir ${nome}`} disabled={atual <= 8} onClick={() => onChange(atual - 1)}>
          −
        </Passo>
        <span className="w-6 text-center">{atual}</span>
        <Passo label={`Aumentar ${nome}`} disabled={atual >= 15} onClick={() => onChange(atual + 1)}>
          +
        </Passo>
      </span>
    );
  }
  if (metodo === 'manual') {
    return <NumberInput aria-label={nome} className="w-20" min={1} max={30} value={valor ?? 10} onCommit={onChange} />;
  }
  // Sobram os valores do conjunto que nenhum outro atributo está usando.
  const livres = [...conjunto];
  for (const outro of ATRIBUTOS) {
    const usado = outro === nome ? -1 : livres.indexOf(valores[outro] ?? -1);
    if (usado >= 0) livres.splice(usado, 1);
  }
  const opcoes = [...new Set(livres)].sort((a, b) => b - a);
  return (
    <select
      aria-label={nome}
      value={valor ?? ''}
      onChange={(event) => onChange(event.target.value ? Number(event.target.value) : null)}
      className="min-h-10 rounded-md border border-borda bg-fundo px-2"
    >
      <option value="">—</option>
      {opcoes.map((opcao) => (
        <option key={opcao} value={opcao}>
          {opcao}
        </option>
      ))}
    </select>
  );
}
