import { cleanup, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';

import { magiaPermitida } from '@/features/personagens/Escolhas';
import { classeDoNivel, darNivel } from '@/features/personagens/niveis';
import type { FiltroMagias } from '@/types';
import { escolha, magia, personagem, ROTAS } from './ficha';
import { mockApi, renderApp } from './preparo';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('criar um personagem leva à primeira etapa', async () => {
  const calls = mockApi({
    ...ROTAS,
    'POST /personagens': personagem,
    'GET /personagens/opcoes': { classes: [], subclasses: [], especies: [], antecedentes: [] },
  });
  renderApp('/personagens');
  await userEvent.click(await screen.findByRole('button', { name: 'Novo personagem' }));
  await userEvent.type(screen.getByLabelText('Nome'), 'Broa');
  await userEvent.click(screen.getByRole('button', { name: 'Começar a criação' }));
  expect(await screen.findByRole('heading', { name: 'Classe' })).toBeTruthy();
  expect(calls.find(({ method }) => method === 'POST')?.body).toEqual({ nome: 'Broa', jogador: '' });
});

test('marcar opções grava só aquela escolha e respeita o limite', async () => {
  const gravado: string[][] = [];
  mockApi({
    ...ROTAS,
    'PATCH /personagens/p1': (body: { ficha: { escolhas: Record<string, string[]> } }) => {
      gravado.push(body.ficha.escolhas['classe.pericias']!);
      return { ...personagem, ficha: { ...personagem.ficha, escolhas: body.ficha.escolhas } };
    },
  });
  renderApp('/personagens/p1/criar?etapa=proficiencias');
  await userEvent.click(await screen.findByRole('checkbox', { name: 'Assar' }));
  await userEvent.click(screen.getByRole('checkbox', { name: 'Provar' }));
  await waitFor(() => expect(gravado).toEqual([['Assar'], ['Assar', 'Provar']]));
  await waitFor(() => expect(screen.getByRole<HTMLInputElement>('checkbox', { name: 'Amassar' }).disabled).toBe(true));
});

test('uma opção indisponível mostra o motivo', async () => {
  const opcoes = [
    { valor: 'a', nome: 'Forno', disponivel: false, motivo: 'Exige Força 13', detalhe: '', repetivel: false },
  ];
  const calculo = { ...personagem.calculo, escolhas: [escolha({ opcoes, quantidade: 1 })] };
  mockApi({ ...ROTAS, 'GET /personagens/p1': { ...personagem, calculo } });
  renderApp('/personagens/p1/criar?etapa=proficiencias');
  const opcao = await screen.findByRole<HTMLInputElement>('radio', { name: /Forno/ });
  expect(opcao.disabled).toBe(true);
  expect(screen.getByText('Exige Força 13')).toBeTruthy();
});

test('o conjunto padrão não oferece um valor já usado', async () => {
  mockApi(ROTAS);
  renderApp('/personagens/p1/criar?etapa=atributos');
  const opcoes = within(await screen.findByRole('combobox', { name: 'Destreza' })).getAllByRole('option');
  expect(opcoes.map(({ textContent }) => textContent)).toEqual(['—', '14', '13', '12', '10', '8']);
});

test('dano é enviado ao servidor e a ficha mostra o resultado', async () => {
  const calls = mockApi({
    ...ROTAS,
    'POST /personagens/p1/pv': { ...personagem, estado: { ...personagem.estado, pv_atual: 4 } },
  });
  renderApp('/personagens/p1');
  await userEvent.type(await screen.findByLabelText('Quantidade de pontos'), '5{Enter}');
  expect(await screen.findByLabelText('Pontos de Vida atuais: 4')).toBeTruthy();
  expect(calls.find(({ method }) => method === 'POST')?.body).toEqual({ tipo: 'dano', valor: 5, critico: false });
});

test('conjurar gasta o espaço e marca a Concentração', async () => {
  const calls = mockApi({ ...ROTAS, 'PATCH /personagens/p1': personagem });
  renderApp('/personagens/p1?aba=magias');
  await userEvent.click(await screen.findByRole('button', { name: 'Conjurar Fermento' }));
  await userEvent.click(screen.getByRole('button', { name: '1º círculo (restam 2)' }));
  await waitFor(() =>
    expect(calls.find(({ method }) => method === 'PATCH')?.body).toEqual({
      estado: { espacos_gastos: { 1: 1 }, concentracao: 'Fermento' },
    }),
  );
});

test('usar um recurso não apaga os outros', async () => {
  const calls = mockApi({ ...ROTAS, 'PATCH /personagens/p1': personagem });
  renderApp('/personagens/p1');
  await userEvent.click(await screen.findByRole('button', { name: 'Fornada, uso 1: disponível' }));
  await waitFor(() =>
    expect(calls.find(({ method }) => method === 'PATCH')?.body).toEqual({
      estado: { recursos_gastos: { Fornada: 1 } },
    }),
  );
});

test('subir de nível leva à etapa com escolha nova', async () => {
  const pendencias = [...personagem.calculo.pendencias, { etapa: 'magias', texto: 'Escolha uma magia nova.' }];
  const calculo = { ...personagem.calculo, pendencias, escolhas: [escolha({ etapa: 'magias', titulo: 'Nova magia' })] };
  const calls = mockApi({
    ...ROTAS,
    'PATCH /personagens/p1': { ...personagem, ficha: { ...personagem.ficha, nivel: 2 }, calculo },
  });
  renderApp('/personagens/p1');
  await userEvent.click(await screen.findByRole('button', { name: 'Subir de nível' }));
  await userEvent.click(screen.getByRole('button', { name: 'Subir para o nível 2' }));
  expect(await screen.findByRole('heading', { name: 'Magias' })).toBeTruthy();
  expect(calls.find(({ method }) => method === 'PATCH')?.body).toEqual({ ficha: { nivel: 2, outras_classes: [], pv_rolados: {} } });
});

test('a conta de um número mostra as parcelas', async () => {
  mockApi(ROTAS);
  renderApp('/personagens/p1');
  await userEvent.click(await screen.findByRole('button', { name: 'Classe de Armadura: 12. Ver a conta' }));
  expect(screen.getAllByText('Base').length).toBeGreaterThan(0);
});

test('a ficha abre a regra do livro sem sair da página', async () => {
  mockApi({
    ...ROTAS,
    'GET /biblioteca/registros/phb%3Amagia%3Afermento': {
      chave: magia.chave, nome: 'Fermento', categoria: 'magia', situacao: 'consistente', dados: {}, extraido: {},
      divergencias: [], correcoes: [], secao_id: null, revisao: null,
      referencia: { livro: 'phb', livro_titulo: 'Livro do Jogador', pagina: 1, pagina_pdf: 7 },
      blocos: [{ tipo: 'paragrafo', texto: 'A massa cresce.' }],
    },
  });
  renderApp('/personagens/p1?aba=magias');
  await userEvent.click(await screen.findByRole('button', { name: 'Fermento' }));
  expect(await screen.findByText('A massa cresce.')).toBeTruthy();
  expect(screen.getByRole('heading', { name: 'Broa', hidden: true })).toBeTruthy();
});

test('filtra a lista de magias', async () => {
  mockApi({ ...ROTAS, 'GET /biblioteca/magias': [magia, { ...magia, chave: 'x', nome: 'Forno', circulo: 2 }] });
  renderApp('/magias?circulo=2');
  expect(await screen.findByText('1 magia')).toBeTruthy();
  expect(screen.queryByText('Fermento')).toBeNull();
});

test('o filtro de magias segue a regra do motor', () => {
  const filtro: FiltroMagias = {
    circulo_minimo: 1, circulo_maximo: 1, classes: [], escolas: [], chaves: null, excluidas: [], ritual: false, acao: false,
  };
  expect(magiaPermitida(magia, filtro)).toBe(true);
  expect(magiaPermitida({ ...magia, circulo: 2 }, filtro)).toBe(false);
  expect(magiaPermitida(magia, { ...filtro, classes: ['Ferreiro'] })).toBe(false);
  expect(magiaPermitida(magia, { ...filtro, excluidas: [magia.chave] })).toBe(false);
  expect(magiaPermitida(magia, { ...filtro, chaves: [] })).toBe(false);
  expect(magiaPermitida(magia, { ...filtro, ritual: true })).toBe(false);
  expect(magiaPermitida({ ...magia, tempo_conjuracao: 'Ação Bônus' }, { ...filtro, acao: true })).toBe(false);
});

test('subir de nível em outra classe usa o dado dela', async () => {
  const calls = mockApi({ ...ROTAS, 'PATCH /personagens/p1': personagem });
  renderApp('/personagens/p1');
  await userEvent.click(await screen.findByRole('button', { name: 'Subir de nível' }));
  expect(screen.queryByRole('option', { name: 'Poeta 1' })).toBeNull();
  expect(screen.getByText('Poeta pede Carisma 13 (você tem Carisma 10).')).toBeTruthy();
  await userEvent.selectOptions(screen.getByLabelText('Classe que ganha o nível'), 'Ferreiro 1');
  expect(screen.getByRole('button', { name: 'Valor fixo: 7' })).toBeTruthy();
  await userEvent.click(screen.getByRole('button', { name: 'Subir para o nível 2' }));
  await waitFor(() =>
    expect(calls.find(({ method }) => method === 'PATCH')?.body).toEqual({
      ficha: {
        nivel: 2,
        outras_classes: [{ classe: 'phb:classe:ferreiro', subclasse: null, niveis: [2] }],
        pv_rolados: {},
      },
    }),
  );
});

test('o descanso curto gasta dados de cada classe', async () => {
  const calculo = { ...personagem.calculo, dados_vida: [{ lados: 8, total: 2 }, { lados: 12, total: 1 }] };
  const calls = mockApi({
    ...ROTAS,
    'GET /personagens/p1': { ...personagem, calculo },
    'POST /personagens/p1/descanso': personagem,
  });
  renderApp('/personagens/p1');
  await userEvent.click(await screen.findByRole('button', { name: 'Descanso Curto' }));
  await userEvent.click(screen.getByRole('button', { name: 'Gastar um d12 (1 resta)' }));
  const gasto = screen.getByRole<HTMLButtonElement>('button', { name: 'Gastar um d12 (0 restam)' });
  expect(gasto.disabled).toBe(true);
  await userEvent.click(screen.getByRole('button', { name: 'Terminar o descanso' }));
  await waitFor(() =>
    expect(calls.find(({ method }) => method === 'POST')?.body).toEqual({
      tipo: 'curto',
      dados: [{ lados: 12, resultado: expect.any(Number) }],
    }),
  );
});

test('passar níveis entre as classes', () => {
  const ficha = {
    ...personagem.ficha,
    nivel: 4,
    outras_classes: [{ classe: 'b', subclasse: 'x', niveis: [2, 4] }],
  };
  expect(classeDoNivel(ficha, 4)).toBe('b');
  expect(classeDoNivel(ficha, 3)).toBe('phb:classe:padeiro');
  expect(darNivel(ficha, 3, 'b')).toEqual([{ classe: 'b', subclasse: 'x', niveis: [2, 3, 4] }]);
  expect(darNivel(ficha, 4, 'c')).toEqual([
    { classe: 'b', subclasse: 'x', niveis: [2] },
    { classe: 'c', subclasse: null, niveis: [4] },
  ]);
  const quase = { ...ficha, outras_classes: [{ classe: 'b', subclasse: null, niveis: [4] }] };
  expect(darNivel(quase, 4, 'phb:classe:padeiro')).toEqual([]);
});
