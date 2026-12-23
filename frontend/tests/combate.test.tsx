import { cleanup, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';

import { lerAcoes } from '@/features/combate/CriaturaForm';
import { jogar, TRECHO_COM_DADOS } from '@/features/combate/dados-jogadas';
import type { CombateDetalhe, Combatente } from '@/types';
import { mockApi, renderApp } from './preparo';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const combatente = (id: string, nome: string, mais: Partial<Combatente> = {}): Combatente => ({
  id, nome, lado: 'inimigos', pv_maximo: 20, pv_atual: 20, classe_armadura: 12, iniciativa: 10, especie: 'pato',
  bonus_iniciativa: 2, personagem_id: null, chave: null, nivel: null, xp: 0, nivel_desafio: '', pv_temporarios: 0,
  cai_inconsciente: false, sucessos_morte: 0, falhas_morte: 0, morto: false, exaustao: 0, concentracao: null,
  efeitos: [], resistencias: [], vulnerabilidades: [], imunidades: [], contadores: [], acoes: [], deslocamento: '',
  detalhes: '', notas: '', acao_usada: false, acao_bonus_usada: false, reacao_usada: false, ...mais,
});
const heroi = combatente('h', 'Broa', { lado: 'grupo', personagem_id: 'p1', especie: 'p1', iniciativa: 15 });
const pato = combatente('a', 'Pato 1', {
  acoes: [{ nome: 'Bicada', texto: '*Ataque:* +4 para acertar. 5 (1d4 + 3) Perfurante.', secao: 'Ações' }],
});
const outro = combatente('b', 'Pato 2');

const luta = (batalha: Partial<CombateDetalhe['batalha']> = {}, mais: Partial<CombateDetalhe> = {}): CombateDetalhe => ({
  id: 'c1', nome: 'Lagoa', campanha_id: null, campanha: null, situacao: 'andamento', rodada: 1,
  criado_em: '2026-01-01T00:00:00Z', atualizado_em: '2026-01-01T00:00:00Z', excluido_em: null,
  batalha: {
    situacao: 'andamento', rodada: 1, vez: 'h', combatentes: [heroi, pato, outro], ordem: ['h', 'a', 'b'], ...batalha,
  },
  dificuldade: {
    baixa: 50, moderada: 75, alta: 100, xp: 100, classificacao: 'Alta', alertas: [], ref: { livro: 'dmg', pagina: 115 },
  },
  historico: [{ sequencia: 1, tipo: 'comecar', linhas: ['O combate começou. Rodada 1.'], criado_em: '2026-01-01T00:00:00Z' }],
  avisos: [], lembretes: {}, pode_desfazer: true, pode_refazer: false,
  ...mais,
});
const ROTAS = {
  'GET /combates/c1': luta(),
  'GET /combates?excluidos=false': [],
  'GET /personagens?excluidos=false': [],
  'GET /biblioteca/registros?livro=phb&categoria=condicao': { registros: [], total: 0 },
};
const evento = (calls: { method: string; body: unknown }[]) => calls.find(({ method }) => method === 'POST')?.body;

test('jogadas de dados', () => {
  const sempre = (valor: number) => () => valor;
  expect(jogar('2d6 + 3', sempre(4))?.total).toBe(11);
  expect(jogar('d20 −1', sempre(7))).toEqual({ expressao: 'd20 −1', total: 6, dados: [7] });
  expect(jogar('1d4 - 1', sempre(1))?.total).toBe(0);
  expect(jogar('doze')).toBeNull();
  expect(jogar('12')).toBeNull();
});

test('o ataque e o dano viram botões nos dois jeitos de escrever dos livros', () => {
  const trechos = (texto: string) => [...texto.matchAll(TRECHO_COM_DADOS)].map(([trecho, bonus]) => [trecho, Boolean(bonus)]);
  expect(trechos('+4 para acertar. 5 (1d4 + 3) Perfurante.')).toEqual([['+4', true], ['1d4 + 3', false]]);
  expect(trechos('Ataque corpo a corpo ou à distância: +12, alcance 1,5 m. Acerto: 31 (4d12 + 5).')).toEqual([
    ['+12', true],
    ['4d12 + 5', false],
  ]);
  expect(trechos('Ganha +2 na CA.')).toEqual([]);
});

test('ações digitadas, uma por linha', () => {
  expect(lerAcoes('Bicada: +4 para acertar\n\nFoge sempre')).toEqual([
    { nome: 'Bicada', texto: '+4 para acertar', secao: 'Ações' },
    { nome: 'Ação', texto: 'Foge sempre', secao: 'Ações' },
  ]);
});

test('dano em vários alvos, com metade para um', async () => {
  const calls = mockApi({ ...ROTAS, 'POST /combates/c1/eventos': luta() });
  renderApp('/combate/c1');
  await userEvent.click(await screen.findByLabelText('Marcar Pato 1'));
  await userEvent.click(screen.getByLabelText('Marcar Pato 2'));
  await userEvent.type(screen.getByLabelText('Quantidade de pontos'), '9');
  await userEvent.selectOptions(screen.getByLabelText('Tipo de dano'), 'Ígneo');
  const metade = within(screen.getByRole('group', { name: /sofre metade/ }));
  await userEvent.click(metade.getByLabelText('Pato 2'));
  await userEvent.click(screen.getByRole('button', { name: 'Dano' }));
  await waitFor(() =>
    expect(evento(calls)).toEqual({
      tipo: 'dano', valor: 9, tipo_dano: 'Ígneo', critico: false,
      alvos: [{ id: 'a', metade: false }, { id: 'b', metade: true }],
    }),
  );
  await waitFor(() => expect(screen.getByLabelText<HTMLInputElement>('Marcar Pato 1').checked).toBe(false));
});

test('o dado de dano da ação preenche a quantidade', async () => {
  mockApi(ROTAS);
  renderApp('/combate/c1');
  await userEvent.click(await screen.findByRole('button', { name: /^Pato 1 ?Inimigo/ }));
  await userEvent.click(screen.getByRole('button', { name: '1d4 + 3' }));
  const valor = Number(screen.getByLabelText<HTMLInputElement>('Quantidade de pontos').value);
  expect(valor).toBeGreaterThanOrEqual(4);
  expect(valor).toBeLessThanOrEqual(7);
});

test('criaturas iguais recebem a mesma Iniciativa', async () => {
  const semValor = [heroi, pato, outro].map((item) => ({ ...item, iniciativa: null }));
  const preparo = luta({ situacao: 'preparacao', rodada: 0, vez: null, combatentes: semValor, ordem: [] });
  const calls = mockApi({ ...ROTAS, 'GET /combates/c1': preparo, 'POST /combates/c1/eventos': preparo });
  renderApp('/combate/c1');
  expect((await screen.findByRole<HTMLButtonElement>('button', { name: 'Começar' })).disabled).toBe(true);
  await userEvent.click(screen.getByRole('button', { name: 'Iniciativa' }));
  await userEvent.type(screen.getByLabelText('Iniciativa de Broa'), '18');
  await userEvent.click(screen.getByRole('button', { name: 'Jogar os que faltam' }));
  await userEvent.click(screen.getByRole('button', { name: 'Gravar' }));
  await waitFor(() => expect(evento(calls)).toBeTruthy());
  const { valores } = evento(calls) as { valores: Record<string, number> };
  expect(valores.h).toBe(18);
  expect(valores.a).toBe(valores.b);
});

test('desfazer e aviso do último evento', async () => {
  const calls = mockApi({
    ...ROTAS,
    'GET /combates/c1': luta({}, { avisos: ['Broa: salvaguarda de Constituição CD 10 para manter Bolha.'] }),
    'POST /combates/c1/desfazer': luta({ vez: 'a' }),
  });
  renderApp('/combate/c1');
  expect((await screen.findByRole('alert')).textContent).toContain('CD 10');
  await userEvent.click(screen.getByRole('button', { name: 'Desfazer' }));
  await waitFor(() => expect(screen.queryByRole('alert')).toBeNull());
  expect(calls.some(({ path }) => path === '/combates/c1/desfazer')).toBe(true);
});

test('mostra o que lembrar no turno, com a página', async () => {
  const lembretes = { h: [{ texto: 'Pato 1 sofre o dobro do dano Ígneo.', ref: { livro: 'phb', pagina: 377 } }] };
  mockApi({ ...ROTAS, 'GET /combates/c1': luta({}, { lembretes }) });
  renderApp('/combate/c1');
  const lista = await screen.findByRole('region', { name: 'O que lembrar' });
  expect(lista.textContent).toContain('Ígneo. p. 377');
});
