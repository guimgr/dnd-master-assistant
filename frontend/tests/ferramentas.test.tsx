import { cleanup, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';

import { emTexto } from '@/features/ferramentas/Tesouros';
import type { PnjGerado, Tesouro } from '@/types';
import { campanha, mockApi, renderApp } from './preparo';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const ref = { livro: 'dmg', pagina: 58 };
const tavernas = { id: 't1', titulo: 'Nomes de Lagoas', secao: 'Lagoas', dado: '1d2', colunas: ['Primeira', 'Segunda'], ref };
const pnj: PnjGerado = {
  alinhamento: 'Neutro e Bom', alinhamento_sorteado: true,
  sugestoes: [
    { campo: 'nome', rotulo: 'Nome', texto: 'Broa Milho', fontes: [tavernas] },
    { campo: 'segredo', rotulo: 'Segredo', texto: 'Teme gansos.', fontes: [tavernas] },
  ],
};
const tesouro: Tesouro = {
  dinheiro: { jogada: { expressao: '2d4 × 100', dados: [1, 1], total: 200 }, criaturas: 1, total: 200, moeda: 'PO', ref },
  quantos_itens: { expressao: '1d4 − 1', dados: [2], total: 1 },
  itens: [{ texto: 'Pena de pato', chave: null, raridade: 'Comum', raridade_d100: 10, tema: 'Arcanos', tema_d4: 1, item_d100: 5, valor_po: 100 }],
  refs: [ref],
};
const criado = {
  id: 'novo', campanha_id: 'c1', campanha: 'Costa da Névoa', tipo: 'pnj', nome: 'Broa Milho', resumo: '', dados: {},
  notas_mestre: '', visibilidade: 'mestre', relacoes: [], renome: [], lealdade: null, excluido_em: null,
};
type Calls = ReturnType<typeof mockApi>;
const enviado = (calls: Calls, method: string, path: string) =>
  calls.findLast((call) => call.method === method && call.path === path)?.body;

test('sorteia em uma tabela e mostra dado e página', async () => {
  const calls = mockApi({
    'GET /sorteios/tabelas': [tavernas],
    'GET /sorteios/tabelas/t1': { ...tavernas, linhas: [{ faixa: '1', celulas: ['O Pato', 'Molhado'] }] },
    'POST /sorteios': {
      tabela: tavernas,
      resultados: [
        { coluna: 'Primeira', texto: 'O Pato', dado: '1d2', valor: 1, modificador: 0 },
        { coluna: 'Segunda', texto: 'Seco', dado: '1d2', valor: 2, modificador: 0 },
      ],
    },
  });
  renderApp('/ferramentas?aba=tabelas');
  await userEvent.click(await screen.findByRole('button', { name: /Nomes de Lagoas/ }));
  await userEvent.click(screen.getByLabelText('Um dado para cada coluna'));
  await userEvent.click(screen.getByRole('button', { name: 'Sortear 1d2' }));
  expect(await screen.findByText('Seco')).toBeTruthy();
  expect(screen.getByText(/Tabela oficial · Livro do Mestre, p. 58/)).toBeTruthy();
  expect(enviado(calls, 'POST', '/sorteios')).toEqual({ tabela: 't1', modificador: 0, por_coluna: true });
});

test('gera um PNJ, refaz um campo e guarda na campanha', async () => {
  const calls = mockApi({
    'POST /sorteios/pnj': (body: { campos?: string[] }) =>
      body.campos ? { ...pnj, sugestoes: [{ ...pnj.sugestoes[1]!, texto: 'Deve dez patos.' }] } : pnj,
    'GET /campanhas?excluidas=false': [campanha],
    'POST /entidades': criado,
    'GET /entidades/novo': { ...criado, dados: { segredo: 'Deve dez patos.' } },
    'PATCH /entidades/novo': { ...criado, dados: { segredo: 'Deve dez patos.' } },
    'GET /entidades/campos': {
      pnj: [{ chave: 'segredo', rotulo: 'Segredo', publico: false, linhas: 1, opcoes: [] }],
    },
    'GET /entidades?campanha_id=c1': [], 'GET /personagens?excluidos=false': [],
  });
  renderApp('/ferramentas?aba=pnj');
  await userEvent.click(await screen.findByRole('button', { name: 'Gerar' }));
  expect(await screen.findByText('Sorteado sem tabela do livro')).toBeTruthy();
  await userEvent.click(screen.getByRole('button', { name: 'Jogar de novo: Segredo' }));
  expect(await screen.findByText('Deve dez patos.')).toBeTruthy();
  expect(screen.getByText('Broa Milho')).toBeTruthy();
  await waitFor(() => expect(screen.getByLabelText('Campanha')).toHaveProperty('value', 'c1'));
  await userEvent.click(screen.getByRole('button', { name: 'Guardar como PNJ' }));
  await waitFor(() =>
    expect(enviado(calls, 'PATCH', '/entidades/novo')).toEqual({ dados: { segredo: 'Deve dez patos.', alinhamento: 'Neutro e Bom' } }),
  );
  // A página abre com o que foi gravado, e não com o PNJ vazio de um instante antes.
  expect(await screen.findByLabelText('Segredo')).toHaveProperty('value', 'Deve dez patos.');
});

test('gera um tesouro com as jogadas', async () => {
  const calls = mockApi({ 'POST /sorteios/tesouro': tesouro, 'GET /sessoes': [] });
  renderApp('/ferramentas?aba=tesouro');
  await userEvent.click(await screen.findByRole('button', { name: 'Gerar' }));
  expect(await screen.findByText('200 PO')).toBeTruthy();
  expect(screen.getByText('2d4 × 100: 1, 1')).toBeTruthy();
  expect(screen.getByText('Pena de pato')).toBeTruthy();
  expect(enviado(calls, 'POST', '/sorteios/tesouro')).toMatchObject({ tipo: 'covil', nd: 1, nivel: 1, tema: null });
  expect(emTexto(tesouro)).toEqual(['200 PO', 'Pena de pato']);
});
