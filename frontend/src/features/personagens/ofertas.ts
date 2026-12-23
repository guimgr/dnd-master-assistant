import type { EquipamentoLista, ItemInventario, Oferta } from '@/types';

export const PERGAMINHO_DE_MAGIA = 'dmg:item_magico:pergaminho-de-magia';

/** O livro não dá preço quando o resultado é nulo. */
export function precoDoLote(oferta: Oferta, nomeVariante: string, chaveBase: string | null | undefined) {
  const variante = oferta.variantes.find(({ nome }) => nome === nomeVariante);
  if (variante?.preco_pc == null) return null;
  const bases = oferta.bases ?? [];
  const base = bases.length === 1 ? bases[0] : bases.find(({ chave }) => chave === chaveBase);
  return variante.preco_pc + (base?.preco_pc ?? 0);
}

export function menorPreco(oferta: Oferta) {
  const precos = oferta.variantes.flatMap(({ preco_pc }) => preco_pc ?? []);
  if (!precos.length) return null;
  return Math.min(...precos) + Math.min(...(oferta.bases?.length ? oferta.bases.map(({ preco_pc }) => preco_pc) : [0]));
}

export const temEscolha = (oferta: Oferta) =>
  oferta.variantes.length > 1 || (oferta.bases?.length ?? 0) > 1 || oferta.chave === PERGAMINHO_DE_MAGIA;

/** Livro do Jogador, p. 213: metade do preço. É a mesma conta do servidor. */
export function valorDeVenda(oferta: Oferta | undefined, item: ItemInventario, quantidade: number) {
  const preco = oferta && precoDoLote(oferta, item.variante ?? '', item.base);
  return preco == null ? null : Math.floor((preco * quantidade) / (2 * oferta!.lote));
}

export const emUso = (oferta: Oferta | undefined, dados: EquipamentoLista | undefined) =>
  Boolean(dados?.dano || dados?.classe_armadura || (oferta?.chave.includes(':item_magico:') && !oferta.consumivel));

/** "Anel · Raro · Requer sintonização por um druida" */
export function descreverOferta(oferta: Oferta) {
  const raridades = [...new Set(oferta.variantes.flatMap(({ raridade }) => raridade ?? []))];
  return [
    oferta.tipo,
    raridades.join(', '),
    oferta.sintonizacao && `Requer sintonização${oferta.requisito ? ` por ${oferta.requisito}` : ''}`,
    oferta.consumivel && 'Consumível',
    oferta.lote > 1 && `Vem com ${oferta.lote}`,
  ]
    .filter(Boolean)
    .join(' · ');
}
