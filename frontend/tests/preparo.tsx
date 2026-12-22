import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';

import { App } from '@/App';

// O jsdom não implementa estas APIs do navegador.
window.matchMedia = vi.fn(() => ({ matches: false, addEventListener: vi.fn(), removeEventListener: vi.fn() })) as never;
window.scrollTo = vi.fn();
HTMLDialogElement.prototype.showModal ??= function () {
  this.open = true;
};
HTMLDialogElement.prototype.close ??= function () {
  this.open = false;
};

export interface Call {
  method: string;
  path: string;
  body: unknown;
}

/** Servidor falso: associa "MÉTODO /caminho" a uma resposta ou a uma função. */
export function mockApi(routes: Record<string, unknown>) {
  const calls: Call[] = [];
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init: RequestInit = {}) => {
      const method = init.method ?? 'GET';
      const path = url.replace('/api', '');
      const body = init.body ? JSON.parse(String(init.body)) : undefined;
      calls.push({ method, path, body });
      const route = routes[`${method} ${path}`];
      if (route === undefined) return Response.json({ detail: `Sem rota: ${method} ${path}` }, { status: 404 });
      const result = typeof route === 'function' ? await route(body) : route;
      return result instanceof Response ? result : Response.json(result);
    }),
  );
  return calls;
}

export function renderApp(path: string) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

export const campanha = {
  id: 'c1',
  nome: 'Costa da Névoa',
  descricao: '',
  cenario: 'Greyhawk',
  notas_mestre: 'segredo',
  criado_em: '2026-12-22T12:00:00Z',
  atualizado_em: '2026-12-22T12:00:00Z',
  excluido_em: null,
};
