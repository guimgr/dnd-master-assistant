import { cleanup, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';

import { NAVIGATION } from '@/navegacao';
import { MANUAL } from '@/pages/textoDoManual';
import { campanha, mockApi, renderApp } from './preparo';

const LIST = 'GET /campanhas?excluidas=false';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  localStorage.clear();
  document.documentElement.className = '';
});

test('a barra lateral tem os módulos atuais, na ordem do menu', () => {
  mockApi({ [LIST]: [], 'GET /personagens?excluidos=false': [] });
  renderApp('/');
  const links = within(screen.getByRole('navigation', { name: 'Principal' })).getAllByRole('link');
  expect(links.map((link) => link.textContent)).toEqual([
    'Painel inicial', 'Personagens', 'Campanhas', 'Sessões', 'Aventuras', 'Combate', 'Encontros',
      'Viagens e perseguições', 'Magias',
    'Equipamentos', 'Itens mágicos', 'Bestiário', 'PNJs', 'Bastiões', 'Ferramentas do mestre', 'Biblioteca de regras',
    'Assistente IA', 'Configurações', 'Manual',
  ]);
});

test('cria uma campanha e abre a página dela', async () => {
  const calls = mockApi({ [LIST]: [], 'POST /campanhas': campanha, 'GET /campanhas/c1': campanha });
  renderApp('/campanhas');
  await userEvent.click(screen.getByRole('button', { name: 'Nova campanha' }));
  await userEvent.type(screen.getByLabelText('Nome'), 'Costa da Névoa');
  await userEvent.click(screen.getByRole('button', { name: 'Criar campanha' }));
  expect(await screen.findByLabelText('Notas privadas')).toBeTruthy();
  expect(calls.find(({ method }) => method === 'POST')?.body).toEqual({ nome: 'Costa da Névoa', cenario: '' });
});

test('salva sozinho somente os campos alterados', async () => {
  const calls = mockApi({ [LIST]: [], 'GET /campanhas/c1': campanha, 'PATCH /campanhas/c1': campanha });
  renderApp('/campanhas/c1');
  await userEvent.type(await screen.findByLabelText('Descrição'), 'Abc');
  expect(screen.getByText('Alterações não salvas')).toBeTruthy();
  await waitFor(() => expect(screen.getByText('Tudo salvo')).toBeTruthy(), { timeout: 2000 });
  expect(calls.filter(({ method }) => method === 'PATCH').map(({ body }) => body)).toEqual([{ descricao: 'Abc' }]);
});

test('sair da página antes da pausa não perde o texto', async () => {
  const calls = mockApi({ [LIST]: [campanha], 'GET /campanhas/c1': campanha, 'PATCH /campanhas/c1': campanha });
  renderApp('/campanhas/c1');
  await userEvent.type(await screen.findByLabelText('Descrição'), 'X');
  await userEvent.click(screen.getByRole('link', { name: 'Painel inicial' }));
  await waitFor(() => expect(calls.some(({ body }) => (body as { descricao?: string })?.descricao === 'X')).toBe(true));
});

test('falha ao salvar é mostrada e pode ser repetida', async () => {
  let working = false;
  mockApi({
    [LIST]: [],
    'GET /campanhas/c1': campanha,
    'PATCH /campanhas/c1': () => (working ? campanha : Response.json({ detail: 'x' }, { status: 500 })),
  });
  renderApp('/campanhas/c1');
  await userEvent.type(await screen.findByLabelText('Cenário'), '!');
  const retry = await screen.findByRole('button', { name: 'Tentar de novo' }, { timeout: 2000 });
  working = true;
  await userEvent.click(retry);
  expect(await screen.findByText('Tudo salvo')).toBeTruthy();
});

test('nome vazio não é enviado', async () => {
  const calls = mockApi({ [LIST]: [], 'GET /campanhas/c1': campanha });
  renderApp('/campanhas/c1');
  await userEvent.clear(await screen.findByLabelText('Nome'));
  expect(screen.getByText(/precisa de um nome/)).toBeTruthy();
  await new Promise((resolve) => setTimeout(resolve, 900));
  expect(calls.some(({ method }) => method === 'PATCH')).toBe(false);
});

test('excluir pede confirmação', async () => {
  const calls = mockApi({ [LIST]: [], 'GET /campanhas/c1': campanha, 'DELETE /campanhas/c1': campanha });
  renderApp('/campanhas/c1');
  await userEvent.click(await screen.findByRole('button', { name: 'Excluir' }));
  expect(calls.some(({ method }) => method === 'DELETE')).toBe(false);
  await userEvent.click(screen.getByRole('button', { name: 'Mover para a lixeira' }));
  expect(await screen.findByRole('heading', { level: 1, name: 'Campanhas' })).toBeTruthy();
  expect(calls.some(({ method }) => method === 'DELETE')).toBe(true);
});

test('restaura um backup depois de confirmar', async () => {
  const backup = { nome: 'b.db', motivo: 'manual', criado_em: '2026-12-22T12:00:00Z', tamanho_bytes: 4096 };
  const calls = mockApi({
    'GET /backups': [backup],
    'GET /situacao': { aplicativo: 'dnd-master-assistant', versao: '0.1.0', revisao_banco: '0001', pasta_dados: 'x' },
    'POST /backups/b.db/restaurar': { restaurado: 'b.db', backup_anterior: 'c.db' },
  });
  renderApp('/configuracoes');
  await userEvent.click(await screen.findByRole('button', { name: /Restaurar backup de/ }));
  expect(calls.some(({ method }) => method === 'POST')).toBe(false);
  await userEvent.click(screen.getByRole('button', { name: 'Restaurar' }));
  expect(await screen.findByText(/Backup restaurado/)).toBeTruthy();
});

test('o tema escolhido é aplicado e lembrado', async () => {
  mockApi({ 'GET /backups': [] });
  renderApp('/configuracoes');
  await userEvent.click(screen.getByLabelText('Escuro'));
  expect(document.documentElement.classList.contains('dark')).toBe(true);
  expect(localStorage.getItem('tema')).toBe('escuro');
});

test('avisa quando o servidor não responde', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('falha')));
  renderApp('/campanhas');
  expect((await screen.findByRole('alert')).textContent).toMatch(/não está respondendo/);
});

test('manual: todo assunto leva a uma tela que existe', async () => {
  mockApi({});
  renderApp('/manual');
  expect(await screen.findByRole('heading', { level: 1, name: 'Manual' })).toBeTruthy();
  expect(document.title).toBe('Manual · Master Assistant');
  const menu = NAVIGATION.map(({ path }) => path);
  for (const { id, abrir } of MANUAL) {
    expect(document.getElementById(id)).toBeTruthy();
    if (abrir) expect(menu).toContain(abrir.path);
  }
});
