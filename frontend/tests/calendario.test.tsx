import { cleanup, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';

import type { CalendarioDetalhe, Gerado } from '@/types';
import { campanha, mockApi, renderApp, type Call } from './preparo';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const enviado = (calls: Call[], method: string) => calls.filter((call) => call.method === method).map(({ body }) => body);
const data = { ano: 3, periodo: 0, numero: 2 };
const calendario: CalendarioDetalhe = {
  campanha_id: 'c1',
  calendario: {
    nome: 'Roda da Lagoa', origem: 'proprio', semana: ['Pato', 'Ganso'], hoje: 13, visivel: false, marcos: [], registro: [],
    periodos: [{ nome: 'Junco', dias: 4, festival: false }, { nome: 'Lodo', dias: 1, festival: true }],
    estacoes: [], luas: [{ nome: 'Ovo', ciclo: 5, cheia: null }],
  },
  hoje: { dia: 16, data, texto: '2 de Junco, ano 3', semana: 'Ganso', estacao: null, luas: [{ nome: 'Ovo', fase: null }] },
  mes: {
    ano: 3, periodo: 0, nome: 'Junco', festival: false, comeca_em: 0,
    dias: [1, 2, 3, 4].map((numero) => ({ dia: 14 + numero, numero, marcos: numero === 3 ? ['Feira'] : [], luas: [] })),
  },
  marcos: [], proximos: [], aconteceu: [], registro: [], luas_cheias: [null], ref: { livro: 'dmg', pagina: 142 },
};
const ROTAS = { 'GET /campanhas/c1': campanha, 'GET /entidades?campanha_id=c1&excluidas=false': [] };

test('marca um dia clicando nele e passa o tempo', async () => {
  const calls = mockApi({
    ...ROTAS,
    'GET /campanhas/c1/calendario': calendario,
    'POST /campanhas/c1/calendario/marcos': calendario,
    'POST /campanhas/c1/calendario/avancar': {
      ...calendario, aconteceu: [{ marco_id: 'f', titulo: 'Feira', dia: 17, texto: '3 de Junco, ano 3', faltam: -6 }],
    },
  });
  renderApp('/campanhas/c1?aba=calendario');
  expect(await screen.findByRole('button', { name: 'Marcar algo em 3 de Junco, Feira' })).toBeTruthy();
  await userEvent.click(screen.getByRole('button', { name: 'Marcar algo em 4 de Junco' }));
  const dialog = within(screen.getByRole('dialog'));
  await userEvent.type(dialog.getByLabelText('O que acontece'), 'Corrida de patos');
  await userEvent.selectOptions(dialog.getByLabelText('Repete'), 'ano');
  await userEvent.click(dialog.getByRole('button', { name: 'Salvar' }));
  await userEvent.click(screen.getByRole('button', { name: '7 dias' }));
  expect(await screen.findByText('Feira, em 3 de Junco, ano 3')).toBeTruthy();
  expect(enviado(calls, 'POST')).toEqual([
    {
      titulo: 'Corrida de patos', data: { ...data, numero: 4 }, duracao: 1, repete: 'ano', a_cada: 30, notas: '', visivel: false,
      entidade_id: null,
    },
    { dias: 7, motivo: '' },
  ]);
});

test('retirar um mês leva as estações e as luas para a posição nova', async () => {
  const comEstacao: CalendarioDetalhe = {
    ...calendario,
    calendario: { ...calendario.calendario, estacoes: [{ nome: 'Cheia', periodo: 1, dia: 1 }] },
    luas_cheias: [{ ano: 0, periodo: 1, numero: 1 }],
  };
  const calls = mockApi({
    ...ROTAS, 'GET /campanhas/c1/calendario': comEstacao, 'PUT /campanhas/c1/calendario/estrutura': comEstacao,
  });
  renderApp('/campanhas/c1?aba=calendario');
  await userEvent.click(await screen.findByRole('button', { name: 'Meses, semana e luas' }));
  await userEvent.click(screen.getByRole('button', { name: 'Retirar Junco' }));
  await userEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Salvar' }));
  expect(enviado(calls, 'PUT')).toEqual([
    {
      nome: 'Roda da Lagoa', semana: ['Pato', 'Ganso'], periodos: [{ nome: 'Lodo', dias: 1, festival: true }],
      estacoes: [{ nome: 'Cheia', periodo: 0, dia: 1 }],
      luas: [{ nome: 'Ovo', ciclo: 5, cheia: { ano: 0, periodo: 0, numero: 1 } }],
    },
  ]);
});

test('uma campanha sem calendário oferece os modelos', async () => {
  const calls = mockApi({
    ...ROTAS, 'GET /campanhas/c1/calendario': () => Response.json(null), 'POST /campanhas/c1/calendario': calendario,
  });
  renderApp('/campanhas/c1?aba=calendario');
  await userEvent.click((await screen.findAllByRole('button', { name: 'Usar este' }))[1]!);
  expect(enviado(calls, 'POST')).toEqual([{ modelo: 'comum', ano: 1 }]);
});

test('gera uma aventura, joga um item de novo e guarda como missão', async () => {
  const ref = { livro: 'dmg', pagina: 107 };
  const gerado: Gerado = {
    tipo: 'aventura',
    sugestoes: [
      { campo: 'situacao', rotulo: 'Situação, níveis 5 a 10', texto: 'Os patos sumiram.', ref, nota: '' },
      { campo: 'gancho', rotulo: 'Gancho do Acaso', texto: 'Uma pena cai.', ref, nota: '' },
    ],
  };
  const missao = {
    id: 'm1', campanha_id: 'c1', campanha: 'Costa da Névoa', tipo: 'missao', nome: 'Penas', resumo: '', dados: {}, notas_mestre: '',
    visibilidade: 'mestre', criado_em: '', atualizado_em: '', excluido_em: null, relacoes: [], renome: [], lealdade: null,
  };
  const calls = mockApi({
    'GET /campanhas?excluidas=false': [campanha],
    'POST /sorteios/gerar': (body: { campos?: string[] }) =>
      body.campos ? { ...gerado, sugestoes: [{ ...gerado.sugestoes[1]!, texto: 'Um ganso fala.' }] } : gerado,
    'POST /entidades': missao,
    'PATCH /entidades/m1': missao,
  });
  renderApp('/ferramentas?aba=ideias');
  await userEvent.click(await screen.findByRole('button', { name: 'Gerar' }));
  await userEvent.click(await screen.findByRole('button', { name: 'Jogar de novo: Gancho do Acaso' }));
  expect(await screen.findByText('Um ganso fala.')).toBeTruthy();
  expect(screen.getByText('Os patos sumiram.')).toBeTruthy();
  await userEvent.type(screen.getByLabelText('Nome'), 'Penas');
  await userEvent.selectOptions(screen.getByLabelText('Guardar como'), 'missao');
  await userEvent.click(screen.getByRole('button', { name: 'Guardar na campanha' }));
  await vi.waitFor(() => expect(enviado(calls, 'PATCH')).toHaveLength(1));
  expect(enviado(calls, 'PATCH')).toEqual([
    { notas_mestre: 'Situação, níveis 5 a 10: Os patos sumiram.\nGancho do Acaso: Um ganso fala.' },
  ]);
});
