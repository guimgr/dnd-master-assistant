import { BookOpenText, Menu, X } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';

import { useConsulta } from '@/features/biblioteca/Consulta';
import { NAVIGATION } from '@/navegacao';

export function Layout() {
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();
  const { buscar } = useConsulta();

  const conteudo = useRef<HTMLElement>(null);
  const anterior = useRef(pathname);

  useEffect(() => {
    if (anterior.current === pathname) return;
    anterior.current = pathname;
    setOpen(false);
    window.scrollTo(0, 0);
    // Quem usa leitor de tela ou teclado continua da página nova, e não do menu.
    if (!conteudo.current?.contains(document.activeElement)) conteudo.current?.focus({ preventScroll: true });
  }, [pathname]);

  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[16rem_minmax(0,1fr)] print:block">
      <a
        href="#conteudo"
        className="sr-only z-10 rounded bg-destaque p-2 text-sobre-destaque focus:not-sr-only focus:absolute"
      >
        Ir para o conteúdo
      </a>
      <header className="border-b border-borda bg-painel print:hidden lg:sticky lg:top-0 lg:flex lg:h-dvh lg:flex-col lg:border-r lg:border-b-0">
        <div className="flex items-center justify-between px-4 py-3">
          <p className="font-titulo text-lg leading-tight text-destaque">Master Assistant</p>
          <button
            type="button"
            className="rounded p-2 lg:hidden"
            aria-expanded={open}
            aria-controls="menu"
            aria-label={open ? 'Fechar menu' : 'Abrir menu'}
            onClick={() => setOpen(!open)}
          >
            {open ? <X aria-hidden /> : <Menu aria-hidden />}
          </button>
        </div>
        <div className="px-2 pb-3">
          <button
            type="button"
            onClick={buscar}
            className="flex w-full items-center gap-3 rounded-md border border-borda px-3 py-2 text-sm hover:border-destaque"
          >
            <BookOpenText aria-hidden className="size-4 shrink-0" />
            Consultar regras
            <kbd className="ml-auto hidden text-xs text-suave lg:inline">Ctrl K</kbd>
          </button>
        </div>
        <nav
          id="menu"
          aria-label="Principal"
          className={`${open ? 'block' : 'hidden'} px-2 pb-4 lg:block lg:flex-1 lg:overflow-y-auto`}
        >
          <ul className="space-y-0.5">
            {NAVIGATION.map(({ path, label, icon: Icon }) => (
              <li key={path}>
                <NavLink
                  to={path}
                  end={path === '/'}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-md px-3 py-2 text-sm ${
                      isActive ? 'bg-destaque text-sobre-destaque' : 'hover:bg-borda/40'
                    }`
                  }
                >
                  <Icon aria-hidden className="size-4 shrink-0" />
                  {label}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
      </header>
      <main ref={conteudo} id="conteudo" tabIndex={-1} className="mx-auto w-full max-w-5xl p-4 outline-none sm:p-8 print:max-w-none print:p-0">
        <Outlet />
      </main>
    </div>
  );
}
