import { cleanup, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';

import { separar } from '@/features/mundo/EntidadePage';
import { rascunhoDoResumo } from '@/features/sessoes/SessaoPage';
import type { EntidadeDetalhe, SessaoDetalhe } from '@/types';
import { campanha, mockApi, renderApp } from './preparo';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const campo = (chave: string, rotulo: string, publico = false, opcoes: string[] = []) => ({ chave, rotulo, publico, opcoes, linhas: 1 });
const CAMPOS = {
  pnj: [campo('ocupacao', 'Ocupação', true), campo('segredo', 'Segredo'), campo('atitude', 'Atitude', false, ['Hostil'])],
  faccao: [], localizacao: [], missao: [campo('situacao', 'Situação', true)], evento: [], aventura: [],
};
const datas = { criado_em: '2026-12-22T12:00:00Z', atualizado_em: '2026-12-22T12:00:00Z', excluido_em: null };
const mira: EntidadeDetalhe = {
  id: 'm', campanha_id: 'c1', campanha: 'Costa da Névoa', tipo: 'pnj', nome: 'Mira', resumo: '', notas_mestre: '',
  dados: { segredo: 'Teme gansos' }, visibilidade: 'mestre', relacoes: [], renome: [], lealdade: null, ...datas,
};
const missao = { ...mira, id: 'q', tipo: 'missao', nome: 'Achar o sino', dados: { situacao: 'Em andamento' } };
const sessao: SessaoDetalhe = {
  id: 's', campanha_id: 'c1', campanha: 'Costa da Névoa', numero: 2, titulo: '', data: '2026-12-23', situacao: 'planejada',
  visibilidade: 'mestre', resumo: '', notas_mestre: '', anterior: 'Cruzaram a ponte.', ...datas,
  dados: {
    objetivos: '', registro: [], recompensas: [],
    cenas: [{ id: 'a', titulo: 'Torre', tipo: 'combate', chance: 'certo', texto: '', combate_id: null, feita: false }],
    pistas: [{ id: 'p', texto: 'O mapa.', feito: false }],
  },
};
const ROTAS = {
  'GET /entidades/campos': CAMPOS,
  'GET /entidades/m': mira,
  'GET /sessoes/s': sessao,
  'GET /entidades?campanha_id=c1': [mira, missao],
  'GET /campanhas/c1': campanha,
  'GET /campanhas?excluidas=false': [campanha],
  'GET /personagens?excluidos=false': [],
  'GET /combates?excluidos=false': [],
};
type Calls = ReturnType<typeof mockApi>;
const enviado = (calls: Calls, method: string) => calls.findLast((call) => call.method === method)?.body;

test('campos do tipo vão juntos, sem um apagar o outro', async () => {
  expect(separar({ nome: 'A', 'dados.x': '1', 'dados.y': '2' })).toEqual({ nome: 'A', dados: { x: '1', y: '2' } });
  const calls = mockApi({ ...ROTAS, 'PATCH /entidades/m': mira });
  renderApp('/mundo/m');
  await userEvent.type(await screen.findByLabelText('Ocupação'), 'Barqueira');
  await userEvent.selectOptions(screen.getByLabelText('Atitude'), 'Hostil');
  await waitFor(() => expect(enviado(calls, 'PATCH')).toEqual({ dados: { ocupacao: 'Barqueira', atitude: 'Hostil' } }), {
    timeout: 2000,
  });
});

test('separa o que os jogadores podem saber', async () => {
  mockApi(ROTAS);
  renderApp('/mundo/m');
  const privado = (await screen.findByRole('heading', { name: 'Só para o mestre' })).closest('section')!;
  expect(within(privado).getByLabelText('Segredo')).toHaveProperty('value', 'Teme gansos');
  expect(within(privado).queryByLabelText('Ocupação')).toBeNull();
  expect((screen.getByLabelText('Mostrar aos jogadores') as HTMLInputElement).checked).toBe(false);
});

test('cria uma relação', async () => {
  const calls = mockApi({ ...ROTAS, 'POST /relacoes': mira });
  renderApp('/mundo/m');
  await userEvent.type(await screen.findByLabelText('Mira…'), 'ofereceu');
  await userEvent.selectOptions(screen.getByLabelText('Com quem ou o quê'), 'Achar o sino');
  await userEvent.click(screen.getByRole('button', { name: 'Criar relação' }));
  expect(enviado(calls, 'POST')).toEqual({ origem_id: 'm', destino_id: 'q', tipo: 'ofereceu', descricao: '' });
});

test('na página de PNJs, a única campanha já vem escolhida', async () => {
  const calls = mockApi({ ...ROTAS, 'GET /entidades?tipo=pnj': [], 'POST /entidades': mira });
  renderApp('/pnjs');
  await userEvent.click(await screen.findByRole('button', { name: 'Novo PNJ' }));
  await userEvent.type(screen.getByLabelText('Nome'), 'Mira');
  await waitFor(() => expect(screen.getByLabelText('Campanha')).toHaveProperty('value', 'c1'));
  await userEvent.click(screen.getByRole('button', { name: 'Criar' }));
  expect(enviado(calls, 'POST')).toEqual({ campanha_id: 'c1', tipo: 'pnj', nome: 'Mira' });
  expect(await screen.findByLabelText('Segredo')).toBeTruthy();
});

test('sessão: anota, marca e consulta sem sair da tela', async () => {
  const calls = mockApi({ ...ROTAS, 'PATCH /sessoes/s': sessao });
  renderApp('/sessoes/s');
  expect(await screen.findByText('Cruzaram a ponte.')).toBeTruthy();
  await userEvent.click(screen.getByLabelText('Revelada: Pista 1'));
  await userEvent.type(screen.getByLabelText('Anotar'), 'Broa caiu{Enter}');
  await userEvent.click(screen.getByRole('button', { name: 'Juntar o que foi anotado' }));
  expect(screen.getByLabelText('Resumo')).toHaveProperty('value', 'Broa caiu\nDescobertas: O mapa.');
  expect(await screen.findByText('Achar o sino')).toBeTruthy();
  await userEvent.type(screen.getByLabelText('PNJ, lugar, facção…'), 'mira');
  expect(await screen.findByText('Teme gansos')).toBeTruthy();
  await waitFor(
    () =>
      expect(enviado(calls, 'PATCH')).toMatchObject({
        pistas: [{ id: 'p', feito: true }], registro: [{ texto: 'Broa caiu' }],
      }),
    { timeout: 2000 },
  );
});

test('o rascunho do resumo traz só o que aconteceu', () => {
  expect(rascunhoDoResumo(sessao.dados)).toBe('');
});

test('visão dos jogadores', async () => {
  mockApi({
    ...ROTAS,
    'GET /campanhas/c1/jogadores': {
      nome: 'Costa da Névoa', cenario: 'Greyhawk', descricao: '',
      entidades: [{ id: 'm', tipo: 'pnj', nome: 'Mira', resumo: '', campos: [{ rotulo: 'Ocupação', texto: 'Barqueira' }], renome: [] }],
      relacoes: [], sessoes: [{ numero: 1, titulo: '', data: '2026-12-01', resumo: 'Chegaram.' }],
    },
  });
  renderApp('/campanhas/c1?aba=jogadores');
  expect(await screen.findByText('Barqueira')).toBeTruthy();
  expect(screen.getByText('01/12/2026')).toBeTruthy();
});
