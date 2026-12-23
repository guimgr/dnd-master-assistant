import { cleanup, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';

import { menorPreco, precoDoLote, valorDeVenda } from '@/features/personagens/ofertas';
import { formatPreco, totalEmCobre } from '@/services/dinheiro';
import type { ItemInventario, Oferta } from '@/types';
import { personagem, ROTAS } from './ficha';
import { mockApi, renderApp } from './preparo';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const ref = { livro: 'phb', pagina: 1 };
const comum = {
  ref, bases: [], lote: 1, sintonizacao: false, requisito: null, consumivel: false, rejeitado: false,
};
const versao = { nome: '', raridade: null, peso: null };

const rolo: Oferta = {
  ...comum, chave: 'phb:equipamento:rolo', nome: 'Rolo de Massa', departamento: 'Armas', tipo: 'Utensílio',
  variantes: [{ ...versao, preco_pc: 250 }],
};
const magico: Oferta = {
  ...comum, chave: 'dmg:item_magico:rolo', nome: 'Rolo +1 ou +2', departamento: 'Armas mágicas', tipo: 'Arma',
  sintonizacao: true,
  variantes: [
    { nome: '+1', raridade: 'Incomum', peso: null, preco_pc: 40_000 },
    { nome: '+2', raridade: 'Raro', peso: null, preco_pc: 400_000 },
  ],
  bases: [
    { chave: 'phb:equipamento:rolo', nome: 'Rolo de Massa', preco_pc: 250 },
    { chave: 'phb:equipamento:pa', nome: 'Pá', preco_pc: 100 },
  ],
};
const LOJA = { departamentos: ['Armas', 'Armas mágicas'], ofertas: [rolo, magico] };
const rico = { ...personagem, ficha: { ...personagem.ficha, moedas: { pc: 0, pp: 0, pe: 0, po: 10, pl: 0 } } };
const item: ItemInventario = {
  id: 'i1', nome: 'Rolo de Massa', chave: rolo.chave, quantidade: 3, equipado: false, origem: 'manual', notas: '',
  base: null, variante: '', sintonizado: false,
};
const rotas = { ...ROTAS, 'GET /biblioteca/loja': LOJA, 'GET /personagens/p1': rico };

test('preços e troco escritos em moedas', () => {
  expect(formatPreco(150_025)).toBe('1.500 PO, 2 PP e 5 PC');
  expect(formatPreco(0)).toBe('0 PO');
  expect(totalEmCobre({ pl: 1, po: 2, pe: 1, pp: 1, pc: 1 })).toBe(1261);
  expect(menorPreco(magico)).toBe(40_100);
  expect(precoDoLote(magico, '+2', 'phb:equipamento:rolo')).toBe(400_250);
  expect(valorDeVenda({ ...rolo, lote: 20 }, item, 3)).toBe(18);
});

test('comprar envia o item e mostra quanto custou', async () => {
  const comprado = { ...rico, ficha: { ...rico.ficha, inventario: [{ ...item, quantidade: 2 }] } };
  const calls = mockApi({ ...rotas, 'POST /personagens/p1/compra': comprado });
  renderApp('/personagens/p1/loja');
  await userEvent.click(await screen.findByRole('button', { name: 'Comprar Rolo de Massa' }));
  const quantidade = screen.getByLabelText(/Quantidade/);
  await userEvent.clear(quantidade);
  await userEvent.type(quantidade, '2{Enter}');
  // O Enter do campo só confirma o número.
  expect(calls.some(({ method }) => method === 'POST')).toBe(false);
  await userEvent.click(screen.getByRole('button', { name: 'Comprar por 5 PO' }));
  expect(await screen.findByText('Rolo de Massa: comprado por 5 PO.')).toBeTruthy();
  expect(calls.find(({ method }) => method === 'POST')?.body).toEqual({
    chave: rolo.chave, variante: '', base: null, lotes: 2, preco_pc: null,
  });
});

test('sem dinheiro só dá para pegar de graça', async () => {
  const calls = mockApi({ ...rotas, 'POST /personagens/p1/compra': rico });
  renderApp('/personagens/p1/loja?secao=Armas+mágicas');
  await userEvent.click(await screen.findByRole('button', { name: 'Comprar Rolo +1 ou +2' }));
  await userEvent.selectOptions(screen.getByLabelText('Feito em'), 'phb:equipamento:pa');
  expect(screen.getByText(/Faltam 391 PO/)).toBeTruthy();
  expect(screen.getByRole<HTMLButtonElement>('button', { name: 'Comprar por 401 PO' }).disabled).toBe(true);
  await userEvent.click(screen.getByRole('radio', { name: 'De graça' }));
  await userEvent.click(screen.getByRole('button', { name: 'Adicionar de graça' }));
  await waitFor(() =>
    expect(calls.find(({ method }) => method === 'POST')?.body).toEqual({
      chave: magico.chave, variante: '+1', base: 'phb:equipamento:pa', lotes: 1, preco_pc: 0,
    }),
  );
});

test('a loja separa por seção e filtra pelo nome', async () => {
  mockApi(rotas);
  renderApp('/personagens/p1/loja');
  const secoes = within(await screen.findByRole('navigation', { name: 'Seções da loja' }));
  expect(screen.queryByText('Rolo +1 ou +2')).toBeNull();
  await userEvent.click(secoes.getByRole('button', { name: /^Tudo/ }));
  expect(await screen.findByText('Rolo +1 ou +2')).toBeTruthy();
  await userEvent.type(screen.getByLabelText('Nome'), 'massa');
  await waitFor(() => expect(screen.queryByText('Rolo +1 ou +2')).toBeNull());
  expect(secoes.getByRole('button', { name: /^Armas mágicas/ }).textContent).toContain('0');
});

test('vender sugere metade do preço', async () => {
  const dono = { ...rico, ficha: { ...rico.ficha, inventario: [item] } };
  const calls = mockApi({ ...rotas, 'GET /personagens/p1': dono, 'POST /personagens/p1/venda': rico });
  renderApp('/personagens/p1?aba=inventario');
  await userEvent.click(await screen.findByRole('button', { name: 'Vender Rolo de Massa' }));
  await userEvent.click(await screen.findByRole('button', { name: 'Vender por 1 PO, 2 PP e 5 PC' }));
  await waitFor(() =>
    expect(calls.find(({ method }) => method === 'POST')?.body).toEqual({
      item_id: 'i1', quantidade: 1, valor_pc: 125,
    }),
  );
});
