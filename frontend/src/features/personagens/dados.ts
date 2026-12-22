/** Dados jogados no próprio computador. */
export function rolar(lados: number) {
  // Descarta a sobra do intervalo para que todos os lados tenham a mesma chance.
  const limite = Math.floor(0x1_0000_0000 / lados) * lados;
  const sorteio = new Uint32Array(1);
  do crypto.getRandomValues(sorteio);
  while (sorteio[0]! >= limite);
  return (sorteio[0]! % lados) + 1;
}

/** Livro do Jogador, p. 38: joga 4d6 e soma os três maiores. */
export function rolarAtributo() {
  const dados = Array.from({ length: 4 }, () => rolar(6)).sort((a, b) => b - a);
  return dados[0]! + dados[1]! + dados[2]!;
}
