export const NIVEIS_DE_DESAFIO = ['0', '1/8', '1/4', '1/2', ...Array.from({ length: 30 }, (_, index) => String(index + 1))];

/** "1/4" vira 0,25. Vazio quando a criatura não tem Nível de Desafio. */
export function valorDoDesafio(nivel: string | null | undefined) {
  if (!nivel) return null;
  const [parte, todo = '1'] = nivel.split('/');
  return Number(parte) / Number(todo);
}
