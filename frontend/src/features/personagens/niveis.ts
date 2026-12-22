import type { ClasseFicha, Ficha } from '@/types';

type Outras = NonNullable<Ficha['outras_classes']>;

/** "Guardião 4 (Caçador) / Feiticeiro 3" */
export const descreverClasses = (classes: ClasseFicha[], nivel: number) =>
  classes.map((item) => `${item.nome} ${item.nivel}${item.subclasse ? ` (${item.subclasse})` : ''}`).join(' / ') ||
  `Nível ${nivel}`;

/** Chave da classe em que o personagem ganhou aquele nível. */
export const classeDoNivel = (ficha: Ficha, nivel: number) =>
  ficha.outras_classes?.find(({ niveis }) => niveis.includes(nivel))?.classe ?? ficha.classe;

/** Passa um nível do personagem para uma classe. Uma classe que fica sem níveis sai da lista. */
export function darNivel(ficha: Ficha, nivel: number, classe: string): Outras {
  const outras = (ficha.outras_classes ?? []).map((item) => ({
    ...item,
    niveis: item.niveis.filter((outro) => outro !== nivel),
  }));
  if (classe !== ficha.classe) {
    const atual = outras.find((item) => item.classe === classe);
    if (atual) atual.niveis = [...atual.niveis, nivel].sort((a, b) => a - b);
    else outras.push({ classe, subclasse: null, niveis: [nivel] });
  }
  return outras.filter(({ niveis }) => niveis.length);
}
