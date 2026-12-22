import { useState } from 'react';

import { Button, Panel, Select } from '@/components/ui';
import { plural } from '@/services/formato';
import type { OpcaoCriacao } from '@/types';
import { useFicha } from './contexto';
import { classeDoNivel, darNivel } from './niveis';
import { Pagina, Passo } from './partes';

/** Divide os níveis entre as classes. O nível 1 é sempre da classe inicial. */
export function Multiclasse({ classes }: { classes: OpcaoCriacao[] }) {
  const { personagem, ficha: gravar } = useFicha();
  const { ficha, calculo } = personagem;
  const [nova, setNova] = useState('');
  const niveis = Array.from({ length: ficha.nivel }, (_, index) => index + 1);
  const niveisDe = (chave: string) => niveis.filter((nivel) => classeDoNivel(ficha, nivel) === chave);
  const outras = (ficha.outras_classes ?? []).filter(({ classe }) => niveisDe(classe).length);
  const usadas = [ficha.classe, ...outras.map(({ classe }) => classe)];
  const nome = (chave: string) => classes.find((opcao) => opcao.chave === chave)?.nome ?? chave;
  const daInicial = niveisDe(ficha.classe!);
  const passar = (nivel: number, classe: string) => gravar({ outras_classes: darNivel(ficha, nivel, classe) });
  const avisos = calculo.pendencias.filter(({ texto }) => texto.startsWith('Multiclasse'));

  return (
    <Panel title="Multiclasse">
      <p className="mb-4 text-sm text-suave">
        Opcional. Cada classe pede 13 no atributo primário dela e no das classes que o personagem já tem.{' '}
        <Pagina referencia={{ livro: 'phb', pagina: 44 }} />
      </p>
      <ul className="divide-y divide-borda">
        <li className="flex min-h-12 items-center justify-between gap-3 py-2">
          <span>
            {nome(ficha.classe!)} <span className="text-sm text-suave">(inicial)</span>
          </span>
          <span>{plural(daInicial.length, 'nível', 'níveis')}</span>
        </li>
        {outras.map(({ classe }) => {
          const ganhos = niveisDe(classe);
          return (
            <li key={classe} className="flex min-h-12 items-center justify-between gap-3 py-2">
              <span>
                {nome(classe)}{' '}
                <span className="block text-sm text-suave">
                  {ganhos.length === 1 ? 'No nível' : 'Nos níveis'} {ganhos.join(', ')} do personagem
                </span>
              </span>
              <span className="flex items-center gap-2">
                <Passo label={`Tirar um nível de ${nome(classe)}`} onClick={() => passar(ganhos.at(-1)!, ficha.classe!)}>
                  −
                </Passo>
                <span aria-label={`Níveis de ${nome(classe)}: ${ganhos.length}`} className="min-w-6 text-center">
                  {ganhos.length}
                </span>
                <Passo
                  label={`Dar um nível a ${nome(classe)}`}
                  disabled={daInicial.length < 2}
                  onClick={() => passar(daInicial.at(-1)!, classe)}
                >
                  +
                </Passo>
              </span>
            </li>
          );
        })}
      </ul>
      {avisos.length > 0 && (
        <ul role="alert" className="mt-3 space-y-1 rounded-md border border-perigo p-3 text-sm text-perigo">
          {avisos.map(({ texto }) => (
            <li key={texto}>{texto}</li>
          ))}
        </ul>
      )}
      {daInicial.length > 1 && (
        <form
          className="mt-4 flex flex-wrap items-end gap-3"
          onSubmit={(event) => {
            event.preventDefault();
            passar(daInicial.at(-1)!, nova);
            setNova('');
          }}
        >
          <Select label="Outra classe" value={nova} onChange={(event) => setNova(event.target.value)}>
            <option value="">Escolha</option>
            {classes
              .filter(({ chave }) => !usadas.includes(chave))
              .map((opcao) => (
                <option key={opcao.chave} value={opcao.chave}>
                  {opcao.nome}
                </option>
              ))}
          </Select>
          <Button type="submit" disabled={!nova}>
            Adicionar
          </Button>
        </form>
      )}
    </Panel>
  );
}
