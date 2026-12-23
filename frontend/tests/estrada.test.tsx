import { cleanup, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';

import type { ArmadilhaPropria, Corredor, CorredorAgora, PerseguicaoDetalhe, ViagemDetalhe } from '@/types';
import { mockApi, renderApp } from './preparo';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const ref = { livro: 'dmg', pagina: 38 };
const comum = { campanha_id: null, campanha: null, atualizado_em: '2026-12-23T12:00:00Z', excluido_em: null };
const pato = { id: 'v1', nome: 'Pato', personagem_id: null, quantidade: 1, tamanho: 'Médio', sobrevivencia: 3, percepcao: 1, sabedoria: 1 };
const viagem: ViagemDetalhe = {
  ...comum, id: 'j1', nome: 'Até a lagoa', situacao: '0 de 1 estágios concluídos',
  estado: {
    contar_suprimentos: true, comida_kg: 4, agua_l: 32, notas: '', viajantes: [pato],
    estagios: [{
      id: 'e1', inicio: 'Vila', fim: 'Lagoa', distancia_km: 36, terreno: 'Floresta', movimento: 'ritmo', ritmo: 'Normal',
      estrada_boa: false, viajante_lento: false, equipamento_artico: false, deslocamento: 18, ignora_terreno: true, km_h: 3,
      horas_por_dia: 8, altitude_elevada: false, clima: null, atraso_pct: 0, atraso_horas: 0, forragearam: [], notas: '',
      concluido: false, registro: [],
    }],
  },
  viajantes: [pato],
  andamentos: [{
    ritmo: 'Normal', km_por_dia: 36, horas: 8, dias: 1, cds_prolongada: [], encontro: '2d8 × 3 metros', avisos: [],
    cds: { orientar: 15, forragear: 10, procurar: 15, rastrear: 15 },
  }],
  comida_por_dia: 0.5, agua_por_dia: 4, ref_terreno: ref,
  terrenos: [
    { nome: 'Floresta', ritmo: 'Normal', encontro: '2d8 × 3', forragear: 10, orientar: 15, procurar: 15 },
    { nome: 'Montanha', ritmo: 'Lento', encontro: '4d10 × 3', forragear: 20, orientar: 15, procurar: 20 },
  ],
};

test('muda o terreno de um estágio e faz um teste jogado na mesa', async () => {
  const calls = mockApi({
    'GET /viagens/j1': viagem,
    'PATCH /viagens/j1/estagios/e1': viagem,
    'POST /viagens/j1/estagios/e1/testes': {
      ...viagem, estado: { ...viagem.estado, estagios: [{ ...viagem.estado.estagios![0]!, registro: ['O grupo se perde.'] }] },
    },
  });
  renderApp('/viagens/j1');
  expect(await screen.findByText(/há comida para 8 e água para 8 dias/)).toBeTruthy();
  await userEvent.selectOptions(screen.getByLabelText('Terreno'), 'Montanha');
  await userEvent.type(screen.getByLabelText('Total de quem jogou na mesa'), '7');
  await userEvent.click(screen.getByRole('button', { name: 'Fazer o teste' }));
  expect(await screen.findByText('O grupo se perde.')).toBeTruthy();
  expect(calls.filter(({ method }) => method !== 'GET').map(({ body }) => body)).toEqual([
    { terreno: 'Montanha' },
    { desafio: 'orientar', viajante_id: 'v1', vantagem: 0, total: 7 },
  ]);
});

const corredor = (id: string, nome: string, lado: string, posicao: number): Corredor => ({
  id, nome, lado, posicao, iniciativa: 10, deslocamento: 9, salvaguardas: {}, furtividade: 3, percepcao_passiva: 12,
  constituicao: 0, personagem_id: null, exaustao_inicial: 0, exaustao: 0, corridas: 0, agiu: false, situacao: 'ativo', complicacao: null,
});
const agora = (id: string, alvo: string): CorredorAgora => ({
  id, metros: 9, corridas_livres: 1, alvo, distancia: 20, complicacao: null,
});
const perseguicao: PerseguicaoDetalhe = {
  ...comum, id: 'c1', nome: 'O ladrão', situacao: 'Em andamento',
  estado: {
    ambiente: 'urbana', rodada: 1, fase: 'turnos', registro: ['Ganso entra.'],
    corredores: [corredor('a', 'Ganso', 'perseguidor', 0), corredor('b', 'Raposa', 'presa', 20)],
  },
  ordem: [
    {
      ...agora('a', 'Raposa'),
      complicacao: {
        nome: 'Multidão', cd: 10, atributos: ['Força', 'Carisma'], custo: 3, dano: '', tipo_dano: '', caido: false, cego: false,
        evitar: 0, lembrete: '',
      },
    },
    agora('b', 'Ganso'),
  ],
  da_vez: 'a', lider: 'a', percepcao_do_grupo: 12, pode_desfazer: false,
};

test('o turno só termina depois de escolher como enfrentar a complicação', async () => {
  const calls = mockApi({
    'GET /perseguicoes/c1': perseguicao,
    'POST /perseguicoes/c1/turno': { ...perseguicao, da_vez: null, estado: { ...perseguicao.estado, fase: 'fuga' } },
    'POST /perseguicoes/c1/fuga': { ...perseguicao, estado: { ...perseguicao.estado, fase: 'encerrada' } },
  });
  renderApp('/perseguicoes/c1');
  const terminar = await screen.findByRole<HTMLButtonElement>('button', { name: 'Terminar o turno' });
  expect(terminar.disabled).toBe(true);
  await userEvent.selectOptions(screen.getByLabelText('Como enfrenta'), 'Carisma');
  await userEvent.click(screen.getByRole('button', { name: '2' }));
  expect(screen.getByText(/Passa do limite/)).toBeTruthy();
  await userEvent.click(terminar);
  await userEvent.click(await screen.findByLabelText(/Nunca saiu da vista de Ganso/));
  await userEvent.click(screen.getByRole('button', { name: /Testar e começar/ }));
  expect(await screen.findByText('A perseguição terminou')).toBeTruthy();
  expect(calls.filter(({ method }) => method === 'POST').map(({ body }) => body)).toEqual([
    { corridas: 2, metros: null, resposta: 'Carisma', total: null },
    { fugas: [{ corredor_id: 'b', a_vista: true }] },
  ]);
});

test('a gravidade e o nível trazem os números da tabela para a armadilha', async () => {
  const medida = (gravidade: string, nivel_minimo: number, cd: number, dano: string) => ({
    gravidade, nivel_minimo, nivel_maximo: nivel_minimo + 3, ataque: 4, cd_minima: cd, cd_maxima: cd + 2, dano, media: 1,
  });
  let criadas: ArmadilhaPropria[] = [];
  const calls = mockApi({
    'GET /armadilhas': {
      itens: [
        { chave: 'x', nome: 'Pato de Pedra', tipo: 'armadilha', ref, gravidades: [{ gravidade: 'mortal', nivel_minimo: 1, nivel_maximo: 4 }], detalhe: 'Alguém ri.' },
      ],
      construir: [medida('incômoda', 1, 10, '1d10'), medida('mortal', 1, 13, '2d10'), medida('mortal', 5, 15, '4d10')],
      ref_construir: ref,
    },
    'GET /armadilhas/proprias': () => criadas,
    'POST /armadilhas/proprias': (body: ArmadilhaPropria) => {
      criadas = [{ ...body, id: 'h1', derivado_de_nome: null, atualizado_em: comum.atualizado_em, excluido_em: null }];
      return criadas[0];
    },
  });
  renderApp('/ferramentas?aba=armadilhas');
  expect(await screen.findByText('Pato de Pedra')).toBeTruthy();
  await userEvent.selectOptions(screen.getByLabelText('Nível do grupo'), '9');
  expect(screen.queryByText('Pato de Pedra')).toBeNull();
  await userEvent.click(screen.getByRole('button', { name: 'Criar armadilha' }));
  const dialog = within(screen.getByRole('dialog'));
  await userEvent.type(dialog.getByLabelText('Nome'), 'Vitral');
  await userEvent.selectOptions(dialog.getByLabelText('Gravidade'), 'mortal');
  await userEvent.selectOptions(dialog.getByLabelText('Níveis'), '5');
  await userEvent.click(dialog.getByRole('button', { name: 'Salvar' }));
  await waitFor(() => expect(screen.getByText('Homebrew')).toBeTruthy());
  expect(calls.find(({ method }) => method === 'POST')?.body).toMatchObject({
    nome: 'Vitral', dados: { gravidade: 'mortal', nivel_minimo: 5, nivel_maximo: 8, cd: 16, dano: '4d10' },
  });
});
