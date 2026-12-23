import { rolar } from '@/features/personagens/dados';

export interface Jogada {
  /** O que foi jogado, como "1d6 + 3" ou "d20 + 5". */
  expressao: string;
  total: number;
  dados: number[];
}

const PARTE = /([+-]?)(?:(\d*)d(\d+)|(\d+))/gi;

/** "2d6 + 1d4 - 1". Devolve nulo quando não é uma jogada. */
export function jogar(texto: string, sorteio = rolar): Jogada | null {
  const limpo = texto.replace(/[−–]/g, '-').replace(/\s/g, '');
  if (!/^[+-]?(\d*d\d+|\d+)([+-](\d*d\d+|\d+))*$/i.test(limpo) || !/d/i.test(limpo)) return null;
  const dados: number[] = [];
  let total = 0;
  for (const [, sinal, quantos, lados, fixo] of limpo.matchAll(PARTE)) {
    const vezes = sinal === '-' ? -1 : 1;
    if (fixo !== undefined) {
      total += vezes * Number(fixo);
      continue;
    }
    const quantidade = Number(quantos || 1);
    if (quantidade > 100 || Number(lados) < 2 || Number(lados) > 1000) return null;
    for (let i = 0; i < quantidade; i += 1) {
      const dado = sorteio(Number(lados));
      dados.push(dado);
      total += vezes * dado;
    }
  }
  return { expressao: texto.trim(), total: Math.max(0, total), dados };
}

// "+5 para acertar", "Ataque à distância: +5, alcance", "1d6 + 3" e "2d4−1", como os livros e a ficha escrevem.
export const TRECHO_COM_DADOS = /((?<=Ataque [^:.]{0,40}: )[+−–-]\d+|[+−–-]\d+(?= para acertar))|(\d+d\d+(?:\s*[+−–-]\s*\d+)?)/g;
