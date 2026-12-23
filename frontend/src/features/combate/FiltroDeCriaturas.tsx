import { useDeferredValue, useState } from 'react';

import { Field, Select } from '@/components/ui';
import { normalize, plural } from '@/services/formato';
import type { CriaturaDetalhe } from '@/types';
import { NIVEIS_DE_DESAFIO } from './desafio';

const LIMITE = 100;

/** Nome e Nível de Desafio. Com o Livro dos Monstros são centenas, e a lista mostra só as primeiras. */
export function useFiltroDeCriaturas(criaturas: CriaturaDetalhe[]) {
  const [busca, setBusca] = useState('');
  const [nivel, setNivel] = useState('');
  const texto = useDeferredValue(normalize(busca));
  const achadas = criaturas.filter(
    ({ dados }) => normalize(dados.nome).includes(texto) && (!nivel || dados.nivel_desafio === nivel),
  );
  return {
    visiveis: achadas.slice(0, LIMITE),
    campos: (
      <>
        <Field label="Nome" type="search" value={busca} onChange={(event) => setBusca(event.target.value)} />
        <Select label="Nível de Desafio" value={nivel} onChange={(event) => setNivel(event.target.value)}>
          <option value="">Todos</option>
          {NIVEIS_DE_DESAFIO.map((item) => (
            <option key={item}>{item}</option>
          ))}
        </Select>
      </>
    ),
    sobra: achadas.length > LIMITE && (
      <p className="py-2 text-sm text-suave">
        E mais {plural(achadas.length - LIMITE, 'criatura', 'criaturas')}. Procure pelo nome ou pelo Nível de Desafio.
      </p>
    ),
  };
}
