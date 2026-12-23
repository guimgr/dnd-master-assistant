import { cleanup, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';

import { valorDoDesafio } from '@/features/combate/desafio';
import type { MonstroLista, RegistroDetalhe } from '@/types';
import { mockApi, renderApp } from './preparo';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const monstro = (nome: string, mais: Partial<MonstroLista> = {}): MonstroLista => ({
  chave: `mm:criatura:${nome.toLowerCase()}`, nome, ref: { livro: 'mm', pagina: 20 }, descricao: '', tipo: 'Fera',
  tamanhos: ['Pequeno'], nivel_desafio: '1/4', xp: 50, classe_armadura: '12', pontos_vida: '9 (2d6 + 2)',
  habitats: ['Lagoa'], tesouro: '', lendaria: false, rejeitado: false, ...mais,
});
const ganso = monstro('Ganso', { nivel_desafio: '10', xp: 5900, tamanhos: ['Enorme'], habitats: ['Urbano'], lendaria: true });
const pato = monstro('Pato');
const cisne = monstro('Cisne', { nivel_desafio: '1/2', tipo: 'Celestial' });
const ROTAS = { 'GET /criaturas/bestiario': [cisne, ganso, pato] };

const nomes = () =>
  within(screen.getByRole('main'))
    .getAllByRole('button')
    .map((item) => /Ganso|Pato|Cisne/.exec(item.textContent)?.[0])
    .filter(Boolean);

test('o Nível de Desafio em fração vale menos que 1', () => {
  expect(['0', '1/8', '1/2', '30', null].map(valorDoDesafio)).toEqual([0, 0.125, 0.5, 30, null]);
});

test('filtra por Nível de Desafio, tipo e habitat, e ordena', async () => {
  mockApi(ROTAS);
  renderApp('/bestiario');
  await screen.findByText('3 criaturas');
  expect(nomes()).toEqual(['Cisne', 'Ganso', 'Pato']);
  await userEvent.selectOptions(screen.getByLabelText('Ordem'), 'Por Nível de Desafio');
  expect(nomes()).toEqual(['Pato', 'Cisne', 'Ganso']);
  await userEvent.selectOptions(screen.getByLabelText('ND, até'), '1/2');
  expect(nomes()).toEqual(['Pato', 'Cisne']);
  await userEvent.selectOptions(screen.getByLabelText('Tipo'), 'Celestial');
  expect(nomes()).toEqual(['Cisne']);
  await userEvent.selectOptions(screen.getByLabelText('Habitat'), 'Urbano');
  expect(screen.getByText('0 criaturas')).toBeTruthy();
});

test('sem o Livro dos Monstros, avisa que faltam criaturas', async () => {
  mockApi({ 'GET /criaturas/bestiario': [monstro('Pato', { ref: { livro: 'phb', pagina: 350 } })] });
  renderApp('/bestiario');
  expect(await screen.findByText(/Importe o Livro dos Monstros/)).toBeTruthy();
});

test('a ficha leva ao texto do livro sobre a criatura', async () => {
  const ficha: RegistroDetalhe = {
    chave: pato.chave, nome: 'Pato', categoria: 'criatura', situacao: 'extraido', divergencias: 0,
    referencia: { livro: 'mm', livro_titulo: 'Livro Fictício', pagina: 20 }, caminho: ['Monstros de A a Z', 'Patos'],
    secao_id: 7, grupo: { id: 5, secao_mae_id: 1, titulo: 'Patos', nivel: 2, pagina: 19 }, natureza: 'regra',
    conteudo: {}, blocos: [], pendencias: [], correcoes: [], campos: [], observacao: '', revisao_desatualizada: false,
  };
  const calls = mockApi({
    ...ROTAS,
    [`GET /biblioteca/registros/${encodeURIComponent(pato.chave)}`]: ficha,
    'GET /biblioteca/secoes/5': {
      id: 5, titulo: 'Patos', caminho: ['Monstros de A a Z'], referencia: { ...ficha.referencia, pagina: 19 },
      pagina_fim: 20, blocos: [{ tipo: 'paragrafo', texto: 'Aves molhadas.' }], filhas: [],
    },
  });
  renderApp('/bestiario');
  await userEvent.click(await screen.findByRole('button', { name: /Pato/ }));
  await userEvent.click(await screen.findByRole('button', { name: 'Texto do livro sobre Patos' }));
  expect(await screen.findByText('Aves molhadas.')).toBeTruthy();
  await waitFor(() => expect(calls.at(-1)?.path).toBe('/biblioteca/secoes/5'));
});
