/** Quanto vale cada moeda em Peças de Cobre. Livro do Jogador, p. 213. */
export const VALOR_DA_MOEDA = { pl: 1000, po: 100, pe: 50, pp: 10, pc: 1 } as const;

export type Moeda = keyof typeof VALOR_DA_MOEDA;

export const totalEmCobre = (moedas: Partial<Record<Moeda, number>> | undefined) =>
  (Object.keys(VALOR_DA_MOEDA) as Moeda[]).reduce(
    (soma, moeda) => soma + (moedas?.[moeda] ?? 0) * VALOR_DA_MOEDA[moeda],
    0,
  );

/** 1525 vira "15 PO, 2 PP e 5 PC". */
export function formatPreco(cobre: number) {
  const partes: string[] = [];
  let resto = cobre;
  for (const moeda of ['po', 'pp', 'pc'] as const) {
    const quantas = Math.floor(resto / VALOR_DA_MOEDA[moeda]);
    resto %= VALOR_DA_MOEDA[moeda];
    if (quantas) partes.push(`${quantas.toLocaleString('pt-BR')} ${moeda.toUpperCase()}`);
  }
  if (partes.length < 2) return partes[0] ?? '0 PO';
  return `${partes.slice(0, -1).join(', ')} e ${partes.at(-1)}`;
}
