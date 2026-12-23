import { cleanup, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';

import { Blocos } from '@/features/biblioteca/Blocos';
import type { RegistroDetalhe } from '@/types';
import { mockApi, renderApp } from './preparo';

const referencia = { livro: 'phb', livro_titulo: 'Livro Fictício', pagina: 5 };
const biblioteca = {
  livros: [
    {
      codigo: 'phb',
      titulo: 'Livro Fictício',
      edicao: '2024',
      origem_traducao: 'de teste',
      importado_em: '2026-12-22T12:00:00Z',
      registros: { magia: 2 },
      problemas: [],
      acao: 'falta o arquivo de correções.',
    },
  ],
  pasta_livros: 'C:\\app\\data\\livros',
  divergencias: 1,
};
const registro: RegistroDetalhe = {
  chave: 'phb:magia:chuva',
  nome: 'Chuva de Queijo',
  categoria: 'magia',
  referencia,
  situacao: 'extraido',
  divergencias: 1,
  caminho: ['Magias'],
  secao_id: 100001,
  grupo: null,
  natureza: 'regra',
  conteudo: {},
  blocos: [{ tipo: 'paragrafo', texto: '**Alcance:** 10 metros' }],
  pendencias: [{ campo: 'escola', valor_lido: 'Ilusão', valor_esperado: 'Evocação (lista)' }],
  correcoes: [],
  campos: [
    { campo: 'circulo', valor: 2 },
    { campo: 'escola', valor: 'Ilusão' },
  ],
  observacao: '',
  revisao_desatualizada: false,
};
const RECORD = '/biblioteca/registros/phb%3Amagia%3Achuva';
const PAGE = '/regras/registros/phb%3Amagia%3Achuva';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('sem livros, explica onde colocar o PDF', async () => {
  mockApi({ 'GET /biblioteca': { ...biblioteca, livros: [], divergencias: 0 } });
  renderApp('/regras');
  expect(await screen.findByText('C:\\app\\data\\livros')).toBeTruthy();
  expect(screen.getByText('importar_livros.bat')).toBeTruthy();
});

test('a busca mostra livro, página e trecho destacado', async () => {
  mockApi({
    'GET /biblioteca': biblioteca,
    'GET /biblioteca/busca?q=queijo+ralado&inicio=0': {
      total: 1,
      aproximada: true,
      resultados: [
        {
          tipo: 'registro',
          referencia_id: registro.chave,
          titulo: registro.nome,
          categoria: 'magia',
          caminho: ['Magias'],
          referencia,
          situacao: 'extraido',
          trecho: [
            { texto: 'Cai ', destaque: false },
            { texto: 'queijo', destaque: true },
          ],
        },
      ],
    },
  });
  renderApp('/regras');
  await userEvent.type(await screen.findByLabelText('Buscar nas regras'), 'queijo ralado{Enter}');
  const link = await screen.findByRole('link', { name: /Chuva de Queijo/ });
  expect(link.getAttribute('href')).toBe(PAGE);
  expect(within(link).getByText('Livro Fictício, p. 5')).toBeTruthy();
  expect(within(link).getByText('queijo').tagName).toBe('MARK');
  expect(screen.getByRole('status').textContent).toContain('Nenhum texto tem todas as palavras');
});

test('a lista de uma categoria mostra só o livro escolhido', async () => {
  const calls = mockApi({
    'GET /biblioteca': biblioteca,
    'GET /biblioteca/registros?livro=phb&categoria=magia&inicio=0': {
      total: 1,
      registros: [registro],
    },
  });
  renderApp('/regras');
  await userEvent.click(await screen.findByRole('link', { name: 'Magias 2' }));
  expect(await screen.findByRole('link', { name: /Chuva de Queijo/ })).toBeTruthy();
  expect(calls.at(-1)?.path).toContain('livro=phb');
});

test('corrige o campo da divergência e depois confirma', async () => {
  const calls = mockApi({
    [`GET ${RECORD}`]: registro,
    [`PUT ${RECORD}/correcoes`]: {
      ...registro,
      correcoes: [
        { campo: 'escola', valor_original: 'Ilusão', valor_corrigido: 'Evocação', motivo: '', atual: true },
      ],
    },
    [`PUT ${RECORD}/revisao`]: { ...registro, situacao: 'validado' },
  });
  renderApp(PAGE);
  await userEvent.click(await screen.findByRole('button', { name: 'Corrigir um valor' }));
  const value = screen.getByLabelText<HTMLInputElement>('Valor certo');
  expect(value.value).toBe('Ilusão');
  await userEvent.clear(value);
  await userEvent.type(value, 'Evocação');
  await userEvent.click(screen.getByRole('button', { name: 'Salvar correção' }));
  expect(await screen.findByText('Suas correções')).toBeTruthy();
  await userEvent.click(screen.getByRole('button', { name: 'Conferi, está certo' }));
  expect(await screen.findByText('Conferido por você')).toBeTruthy();
  expect(calls.filter(({ method }) => method === 'PUT').map(({ body }) => body)).toEqual([
    { campo: 'escola', valor: 'Evocação', motivo: '' },
    { decisao: 'validado', observacao: '' },
  ]);
});

test('o texto do livro nunca vira HTML', () => {
  const { container } = render(
    <Blocos
      blocos={[
        { tipo: 'paragrafo', texto: '***Nota.*** <b>oi</b> 2\\*3 *fim*' },
        { tipo: 'tabela', titulo: 'Pães', colunas: ['Item', 'Custo'], linhas: [['**Broa**', '2 PC']] },
      ]}
    />,
  );
  expect(container.querySelector('p')?.textContent).toBe('Nota. <b>oi</b> 2*3 fim');
  expect(container.querySelector('b')).toBeNull();
  expect(container.querySelectorAll('em')).toHaveLength(2);
  expect(screen.getByRole('columnheader', { name: 'Custo' })).toBeTruthy();
});

test('avisa a regra da casa ligada ao registro e esconde a abandonada', async () => {
  const regra = (id: string, nome: string, situacao: string, chave = registro.chave) => ({
    id, nome, tipo: 'regra', campanha_id: 'c1', campanha: 'Lagoa', resumo: '', notas_mestre: '', visibilidade: 'mestre',
    dados: { registro: chave, situacao, texto: `Texto de ${nome}` }, criado_em: '', atualizado_em: '', excluido_em: null,
  });
  mockApi({
    [`GET ${RECORD}`]: registro,
    'GET /entidades?tipo=regra': [
      regra('a', 'Chuva de patos', 'Valendo'), regra('b', 'Chuva seca', 'Abandonada'), regra('c', 'Outra', 'Valendo', 'phb:x'),
    ],
  });
  renderApp(PAGE);
  expect(await screen.findByText('Texto de Chuva de patos')).toBeTruthy();
  expect(screen.getByText('Regra da casa · Lagoa · valendo')).toBeTruthy();
  expect(screen.queryByText('Chuva seca')).toBeNull();
  expect(screen.queryByText('Outra')).toBeNull();
});
