import { cleanup, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';

import { comPaginas } from '@/features/assistente/AssistentePage';
import type { EstadoIA, EventoFim, EventoIA, Fonte } from '@/types';
import { campanha, mockApi, renderApp } from './preparo';

afterEach(() => {
  cleanup();
  sessionStorage.clear();
  vi.unstubAllGlobals();
});

const perfil = (id: EstadoIA['perfil'], modelo: string | null, instalado: boolean) => ({
  id, nome: id, descricao: `Perfil ${id}.`, modelo, download_gb: modelo ? 3.3 : 0, instalado,
});
const estado: EstadoIA = {
  ollama: true, versao: '1', computador: { memoria_gb: 15.9, video_gb: 8, placa: 'Placa Pato' },
  perfis: [perfil('livros', null, true), perfil('medio', 'pato:4b', true)],
  recomendado: 'medio', configuracao: { perfil: null, modelo: null }, perfil: 'medio', modelo: 'pato:4b',
  pronto: true, modelos_instalados: ['pato:4b', 'ganso:9b'],
};
const fonte: Fonte = {
  numero: 1, tipo: 'secao', referencia_id: '7', titulo: 'Cozinha', caminho: '', texto: 'A broa assa em 40 minutos.',
  referencia: { livro: 'phb', livro_titulo: 'Livro Fictício', pagina: 7 },
};
const regra: Fonte = { ...fonte, numero: 2, tipo: 'regra', titulo: 'Forno novo', caminho: 'Costa', texto: 'Assa em 20.', referencia: null };
const linhas = (...eventos: EventoIA[]) => new Response(eventos.map((evento) => `${JSON.stringify(evento)}\n`).join(''));
const fim: EventoFim = { tipo: 'fim', situacao: 'respondida', texto: '', citadas: [], avisos: [], modelo: 'pato:4b' };

async function perguntar(texto: string) {
  await userEvent.type(await screen.findByLabelText('Sua pergunta'), texto);
  await userEvent.click(screen.getByRole('button', { name: 'Perguntar' }));
}

test('responde com o trecho citado e manda a pergunta anterior', async () => {
  const calls = mockApi({
    'GET /assistente': estado,
    'GET /campanhas?excluidas=false': [campanha],
    'POST /assistente/perguntar': () =>
      linhas(
        { tipo: 'fontes', fontes: [fonte, regra] },
        { tipo: 'texto', texto: 'São 40 ' },
        { tipo: 'texto', texto: 'minutos [1][9].' },
        { ...fim, texto: 'São 40 minutos [1].', citadas: [1], avisos: ['Confira 40.'] },
      ),
  });
  renderApp('/assistente');
  await userEvent.selectOptions(await screen.findByLabelText('Regras da casa'), await screen.findByRole('option', { name: 'Costa da Névoa' }));
  await perguntar('Quanto assa a broa?');
  const resposta = await screen.findByRole('article');
  expect(await within(resposta).findByText(/Escrito por IA \(pato:4b\)/)).toBeTruthy();
  expect(resposta.textContent).toContain('São 40 minutos 1.');
  expect(within(resposta).getByRole('note').textContent).toBe('Confira 40.');
  expect(within(resposta).getByText('Livro Fictício, p. 7')).toBeTruthy();
  expect(within(resposta).getByText('Outros trechos consultados (1)')).toBeTruthy();
  await userEvent.click(within(resposta).getByRole('button', { name: 'Ver o trecho 1' }));
  expect(within(resposta).getByText('A broa assa em 40 minutos.').closest('details')?.open).toBe(true);
  expect(within(resposta).getByRole('link', { name: 'Ler a seção completa' }).getAttribute('href')).toBe('/regras/secoes/7');

  await perguntar('e o pão?');
  await waitFor(() => expect(screen.getAllByText(/Escrito por IA/)).toHaveLength(2));
  expect(calls.findLast((call) => call.method === 'POST')?.body).toEqual({
    pergunta: 'e o pão?', anterior: 'Quanto assa a broa?', livro: null, campanha_id: 'c1',
  });
  // Trocar de tela não perde a conversa.
  cleanup();
  renderApp('/assistente');
  expect(await screen.findAllByText(/Escrito por IA/)).toHaveLength(2);
  await userEvent.click(screen.getByRole('button', { name: 'Limpar conversa' }));
  expect(screen.queryByRole('article')).toBeNull();
});

test('sem o modelo, mostra os trechos e explica', async () => {
  mockApi({
    'GET /assistente': { ...estado, ollama: false, pronto: false },
    'GET /campanhas?excluidas=false': [],
    'POST /assistente/perguntar': () =>
      linhas({ tipo: 'fontes', fontes: [fonte] }, { ...fim, situacao: 'trechos', avisos: ['O Ollama não está aberto.'] }),
  });
  renderApp('/assistente');
  expect(await screen.findByRole('button', { name: 'Preparar a IA' })).toBeTruthy();
  await perguntar('broa');
  expect((await screen.findByText('A broa assa em 40 minutos.')).closest('details')?.open).toBe(true);
  expect(screen.getByRole('note').textContent).toBe('O Ollama não está aberto.');
  expect(screen.queryByText(/Escrito por IA/)).toBeNull();
});

test('diz que não encontrou e mostra falhas', async () => {
  let vez = 0;
  mockApi({
    'GET /assistente': estado,
    'GET /campanhas?excluidas=false': [],
    'POST /assistente/perguntar': () =>
      vez++
        ? linhas({ tipo: 'fontes', fontes: [fonte] }, { tipo: 'erro', detalhe: 'Faltou memória.' })
        : linhas({ tipo: 'fontes', fontes: [] }, { ...fim, situacao: 'nao_encontrada' }),
  });
  renderApp('/assistente');
  await perguntar('celular');
  expect(await screen.findByText(/Não encontrei a resposta nos livros/)).toBeTruthy();
  await perguntar('broa');
  expect((await screen.findByRole('alert')).textContent).toBe('Faltou memória.');
});

test('baixa o modelo e troca de perfil', async () => {
  let pronto = false;
  const calls = mockApi({
    'GET /assistente': () => ({ ...estado, pronto }),
    'GET /campanhas?excluidas=false': [],
    'POST /assistente/baixar': () => {
      pronto = true;
      return linhas({ tipo: 'progresso', baixado: 1, total: 2 }, fim);
    },
    'PUT /assistente/configuracao': { ...estado, perfil: 'livros', modelo: null, configuracao: { perfil: 'livros', modelo: null } },
  });
  renderApp('/assistente');
  await userEvent.click(await screen.findByRole('button', { name: 'Preparar a IA' }));
  const janela = screen.getByRole('dialog', { name: 'Modelo de IA' });
  expect(janela.textContent).toContain('15,9 GB de memória e Placa Pato de 8 GB');
  expect(within(janela).getByLabelText(/medio.*sugerido para este computador/)).toBeTruthy();
  await userEvent.click(within(janela).getByRole('button', { name: 'Baixar o modelo (3,3 GB)' }));
  expect(await within(janela).findByRole('button', { name: 'Liberar a memória agora' })).toBeTruthy();
  expect(calls.find((call) => call.path === '/assistente/baixar')?.body).toEqual({ modelo: 'pato:4b' });
  await userEvent.click(within(janela).getByLabelText(/livros/));
  await waitFor(() => expect(within(janela).queryByRole('button', { name: 'Liberar a memória agora' })).toBeNull());
  expect(calls.findLast((call) => call.method === 'PUT')?.body).toEqual({ perfil: 'livros' });
});

test('a cópia leva livro e página no lugar do número', () => {
  expect(comPaginas({ texto: 'São **40** [1], aqui 20 [2] [3].', fontes: [fonte, regra] })).toBe(
    'São 40 (Livro Fictício, p. 7), aqui 20 (regra da casa: Forno novo) [3].',
  );
});

test('a sugestão só é gravada depois de revisada', async () => {
  const criado = {
    id: 'novo', campanha_id: 'c1', campanha: 'Costa da Névoa', tipo: 'pnj', nome: 'Broa', resumo: '', dados: {},
    notas_mestre: '', visibilidade: 'mestre', relacoes: [], renome: [], lealdade: null, excluido_em: null,
  };
  const calls = mockApi({
    'GET /assistente': estado,
    'GET /campanhas?excluidas=false': [campanha],
    'POST /assistente/criar': {
      tipo: 'pnj', nome: 'Broa', modelo: 'pato:4b',
      campos: [{ chave: 'segredo', rotulo: 'Segredo', linhas: 2, texto: 'Teme gansos.' }],
    },
    'POST /entidades': criado,
    'PATCH /entidades/novo': criado,
  });
  renderApp('/ferramentas?aba=ia');
  await userEvent.type(await screen.findByLabelText('Sua ideia'), 'uma padeira');
  await waitFor(() => expect((screen.getByLabelText('Campanha') as HTMLSelectElement).value).toBe('c1'));
  await userEvent.click(await screen.findByRole('button', { name: 'Criar' }));
  const segredo = await screen.findByLabelText('Segredo');
  expect(calls.filter(({ path }) => path.startsWith('/entidades'))).toEqual([]);
  expect(calls.find(({ path }) => path === '/assistente/criar')?.body).toEqual({ tipo: 'pnj', pedido: 'uma padeira', campanha_id: 'c1' });
  await userEvent.type(segredo, ' E patos.');
  await userEvent.click(screen.getByRole('button', { name: 'Guardar na campanha' }));
  await waitFor(() => expect(calls.find(({ method }) => method === 'PATCH')?.body).toEqual({ dados: { segredo: 'Teme gansos. E patos.' } }));
  expect(calls.find(({ path }) => path === '/entidades')?.body).toEqual({ campanha_id: 'c1', tipo: 'pnj', nome: 'Broa' });
});

const datas = { criado_em: '2026-12-22T12:00:00Z', atualizado_em: '2026-12-22T12:00:00Z', excluido_em: null };

test('conversa com o PNJ e guarda no histórico só quando a pessoa quer', async () => {
  const broa = {
    id: 'm', campanha_id: 'c1', campanha: 'Costa', tipo: 'pnj', nome: 'Broa', resumo: '', notas_mestre: '',
    dados: { historico: 'Vendeu pão.' }, visibilidade: 'mestre', relacoes: [], renome: [], lealdade: null, ...datas,
  };
  const calls = mockApi({
    'GET /assistente': estado,
    'GET /entidades/m': broa,
    'GET /entidades/campos': { pnj: [{ chave: 'historico', rotulo: 'Histórico de interações', publico: false, linhas: 4, opcoes: [], oculto: false }] },
    'PATCH /entidades/m': broa,
    'POST /assistente/pnj': () => linhas({ tipo: 'texto', texto: 'Broa: Ent' }, { ...fim, texto: 'Entrem.' }),
  });
  renderApp('/mundo/m');
  await userEvent.type(await screen.findByLabelText('O que o grupo diz'), 'Olá!{Enter}');
  expect((await screen.findByRole('list', { name: 'Conversa' })).textContent).toContain('Grupo: Olá!');
  await userEvent.click(await screen.findByRole('button', { name: 'Guardar no histórico' }));
  expect(screen.getByLabelText('Histórico de interações')).toHaveProperty('value', 'Vendeu pão.\n\nGrupo: Olá!\nBroa: Entrem.');
  expect(screen.queryByRole('list', { name: 'Conversa' })).toBeNull();
  expect(calls.find(({ path }) => path === '/assistente/pnj')?.body).toEqual({ pnj_id: 'm', fala: 'Olá!', conversa: [], segredos: false });
});

test('resumo da sessão: a sugestão só entra quando é aceita', async () => {
  const sessao = {
    id: 's', campanha_id: 'c1', campanha: 'Costa', numero: 1, titulo: '', data: '', situacao: 'planejada', visibilidade: 'mestre',
    resumo: 'Antes.', notas_mestre: '', anterior: '', ...datas,
    dados: { objetivos: '', cenas: [], pistas: [], recompensas: [], registro: [{ id: 'r', texto: 'Acharam o pão', em: datas.criado_em }] },
  };
  const calls = mockApi({
    'GET /assistente': estado,
    'GET /sessoes/s': sessao,
    'PATCH /sessoes/s': sessao,
    'POST /assistente/resumo': () => linhas({ ...fim, texto: 'O grupo achou o pão.', avisos: ['Confira: Ana.'] }),
  });
  renderApp('/sessoes/s');
  await userEvent.click(await screen.findByRole('button', { name: 'Escrever com IA' }));
  const sugestao = await screen.findByRole('region', { name: 'Sugestão de resumo' });
  expect((await within(sugestao).findByRole('note')).textContent).toBe('Confira: Ana.');
  expect(screen.getByLabelText('Resumo')).toHaveProperty('value', 'Antes.');
  await userEvent.click(within(sugestao).getByRole('button', { name: 'Pôr no resumo' }));
  expect(screen.getByLabelText('Resumo')).toHaveProperty('value', 'Antes.\n\nO grupo achou o pão.');
  expect(calls.find(({ path }) => path === '/assistente/resumo')?.body).toEqual({ texto: 'Acharam o pão' });
});
