import { cleanup, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';

import type { BastiaoDetalhe, InstalacaoDisponivel, ItemMagicoLista, ItemProprio, TurnoDetalhe } from '@/types';
import { mockApi, renderApp } from './preparo';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const ref = { livro: 'dmg', pagina: 340 };
const lagoa: InstalacaoDisponivel = {
  chave: 'dmg.instalacao_bastiao.lagoa', nome: 'Lagoa', nivel: 5, espaco: 'Espaçoso', contratados: 1, ordem: 'Coletar',
  pre_requisito: null, atende: true, repetivel: false, ref,
};
const bastiao: BastiaoDetalhe = {
  id: 'b1', nome: 'Casa do Pato', personagem_id: 'p1', personagem: 'Broa', nivel: 5, especiais: 1, defensores: 2,
  turnos: 0, evento_pendente: false, excluido_em: null, descricao: '', moedas_pc: 50_000, total_de_especiais: 2,
  avisos: [], disponiveis: [lagoa], historico: [],
  estado: {
    muralha_quadrados: 0, muralha_completa: false, tenentes: 0, tenentes_alojados: true, exercito: 0, refugiados: 0,
    monstro_amigo: false, conjurador_dias: 0, paz_interior: false,
    instalacoes: [{ id: 'i1', nome: 'Lagoa', chave: lagoa.chave, espaco: 'Espaçoso', contratados: 1, ampliada: false, fora_ate: 0, abastecido: false, notas: '' }],
  },
  funcoes: [{
    instalacao_id: 'i1', ref, fora_de_uso: false, preparo: null, ampliar_pc: null,
    opcoes: [
      {
        id: 'pesca', nome: 'Peixes', ordem: 'Coletar', nivel: 0, aviso: '',
        campos: [{ nome: 'peixe', rotulo: 'Peixe', tipo: 'escolha', opcoes: ['Truta', 'Carpa'], minimo: 0, maximo: 0, opcional: false }],
      },
      { id: 'gansos', nome: 'Gansos', ordem: 'Recrutar', nivel: 9, aviso: '', campos: [] },
    ],
  }],
};
const turno: TurnoDetalhe = {
  id: 't1', numero: 1, dias: 7, zelar: true, ausente: false, ordens: [], resultados: [], custo_pc: 0, renda_pc: 0,
  notas: '', criado_em: '2026-12-23T12:00:00Z',
  eventos: [{ nome: 'Boa oferta', valor: 77, textos: ['Um vendedor chegou.'], decisao: 'pagar', opcoes: ['sim', 'nao'], custo_pc: 50_000, tesouro: 0 }],
};

test('funda um bastião com a instalação escolhida', async () => {
  const calls = mockApi({
    'GET /bastioes': [],
    'GET /personagens?excluidos=false': [{ id: 'p1', nome: 'Broa', nivel: 5 }],
    'GET /bastioes/disponiveis/p1': [{ ...lagoa, chave: 'pomar', nome: 'Pomar', pre_requisito: 'Ser um ganso', atende: false }, lagoa],
    'POST /bastioes': bastiao,
    'GET /bastioes/b1': bastiao,
  });
  renderApp('/bastioes');
  await userEvent.click((await screen.findAllByRole('button', { name: /Fundar/ }))[0]!);
  await screen.findByRole('option', { name: 'Broa, nível 5' });
  await userEvent.selectOptions(screen.getByLabelText('Dono'), 'p1');
  await userEvent.type(screen.getByLabelText('Nome do bastião'), 'Casa do Pato');
  const [primeira, segunda] = await screen.findAllByRole('checkbox');
  expect(primeira!.closest('li')!.textContent).toContain('Lagoa');
  expect(segunda!.closest('li')!.textContent).toContain('Não atende: Ser um ganso');
  await userEvent.click(primeira!);
  await userEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Fundar' }));
  expect(await screen.findByRole('heading', { name: 'Casa do Pato' })).toBeTruthy();
  expect(calls.find(({ method }) => method === 'POST')?.body).toMatchObject({
    personagem_id: 'p1', nome: 'Casa do Pato', especiais: [lagoa.chave],
  });
});

test('dá uma ordem, confere o custo e só então passa o turno', async () => {
  const calls = mockApi({
    'GET /bastioes/b1': bastiao,
    'POST /bastioes/b1/orcamento': [{ instalacao: 'Lagoa', nome: 'Peixes', detalhe: 'Truta', dias: 7, custo_pc: 10_000 }],
    'POST /bastioes/b1/turnos': { ...bastiao, turnos: 1, historico: [{ ...turno, zelar: false, eventos: [] }] },
  });
  renderApp('/bastioes/b1');
  await userEvent.selectOptions(await screen.findByLabelText('Ordem para Lagoa'), 'pesca');
  expect(screen.getByRole<HTMLOptionElement>('option', { name: /gansos \(nível 9\)/ }).disabled).toBe(true);
  await userEvent.selectOptions(screen.getByLabelText('Peixe'), 'Truta');
  await userEvent.click(screen.getByRole('button', { name: 'Conferir as ordens' }));
  expect(await screen.findByText('Total: 100 PO. Broa tem 500 PO.')).toBeTruthy();
  expect(calls.some(({ path }) => path.endsWith('/turnos'))).toBe(false);
  await userEvent.click(screen.getByRole('button', { name: 'Passar o turno' }));
  expect(await screen.findByText('Último turno: 1')).toBeTruthy();
  expect(calls.find(({ path }) => path.endsWith('/turnos'))?.body).toMatchObject({
    modo: 'ordens', dias: 7, ordens: [{ instalacao_id: 'i1', opcao: 'pesca', valores: { peixe: 'Truta' } }],
  });
});

test('evento pendente segura o próximo turno até a resposta', async () => {
  const pendente = { ...bastiao, turnos: 1, evento_pendente: true, historico: [turno] };
  const calls = mockApi({
    'GET /bastioes/b1': pendente,
    'POST /bastioes/b1/turnos/t1/evento': {
      ...pendente, evento_pendente: false,
      historico: [{ ...turno, eventos: [{ nome: 'Boa oferta', valor: 77, textos: ['Recusou.'] }] }],
    },
  });
  renderApp('/bastioes/b1');
  expect(await screen.findByRole('button', { name: 'Pagar 500 PO' })).toBeTruthy();
  expect(screen.queryByText('Turno 2')).toBeNull();
  await userEvent.click(screen.getByRole('button', { name: 'Recusar' }));
  expect(await screen.findByText('Turno 2')).toBeTruthy();
  expect(calls.find(({ method }) => method === 'POST')?.body).toEqual({ resposta: 'nao', descontar: true });
});

const anel: ItemMagicoLista = {
  chave: 'dmg.item_magico.anel-do-pato', nome: 'Anel do Pato', pagina: 230, categoria: 'Anel', subtipo: null,
  raridades: ['Raro'], raridade_texto: 'Raro', sintonizacao: true, sintonizacao_requisito: 'um druida', cargas: false,
  amaldicoado: false, consumivel: false, rejeitado: false,
};

test('filtra os itens do livro pelo nome', async () => {
  mockApi({ 'GET /itens-magicos': [anel, { ...anel, chave: 'x', nome: 'Capa do Ganso', categoria: 'Item maravilhoso' }] });
  renderApp('/itens-magicos');
  expect(await screen.findByText('Capa do Ganso')).toBeTruthy();
  await userEvent.type(screen.getByLabelText('Nome'), 'pato');
  await waitFor(() => expect(screen.queryByText('Capa do Ganso')).toBeNull());
  expect(screen.getByText('Anel do Pato')).toBeTruthy();
});

test('cria uma variante de um item do livro, marcada como homebrew', async () => {
  let criados: ItemProprio[] = [];
  const calls = mockApi({
    'GET /itens-magicos': [anel],
    'GET /personagens?excluidos=false': [],
    'GET /itens-magicos/proprios': () => criados,
    'POST /itens-magicos/proprios': (body: ItemProprio) => {
      criados = [{ ...body, id: 'h1', derivado_de_nome: anel.nome, atualizado_em: turno.criado_em, excluido_em: null }];
      return criados[0];
    },
  });
  renderApp('/itens-magicos');
  await userEvent.click(await screen.findByRole('button', { name: 'Criados pela mesa' }));
  await userEvent.click(await screen.findByRole('button', { name: 'Criar item' }));
  await screen.findByRole('option', { name: 'Anel do Pato' });
  await userEvent.selectOptions(screen.getByLabelText(/Baseado em um item/), anel.chave);
  await userEvent.click(screen.getByRole('button', { name: 'Salvar' }));
  expect(await screen.findByText('Homebrew')).toBeTruthy();
  expect(calls.find(({ method }) => method === 'POST')?.body).toMatchObject({
    nome: 'Anel do Pato (variante)', derivado_de: anel.chave,
    dados: { categoria: 'Anel', raridade: 'Raro', sintonizacao: true, sintonizacao_requisito: 'um druida' },
  });
});
