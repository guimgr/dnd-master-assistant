import { Menu, X } from 'lucide-react';
import { useEffect, useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';

import { NAVIGATION } from '@/navegacao';

export function Layout() {
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();

  useEffect(() => {
    setOpen(false);
    window.scrollTo(0, 0);
  }, [pathname]);

  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[16rem_minmax(0,1fr)]">
      <a
        href="#conteudo"
        className="sr-only z-10 rounded bg-destaque p-2 text-sobre-destaque focus:not-sr-only focus:absolute"
      >
        Ir para o conteúdo
      </a>
      <div className="border-b border-borda bg-painel lg:sticky lg:top-0 lg:flex lg:h-dvh lg:flex-col lg:border-r lg:border-b-0">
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
        <nav
          id="menu"
          aria-label="Principal"
          className={`${open ? 'block' : 'hidden'} px-2 pb-4 lg:block lg:flex-1 lg:overflow-y-auto`}
        >
          <ul className="space-y-0.5">
            {NAVIGATION.map(({ path, label, icon: Icon, planned }) => (
              <li key={path}>
                <NavLink
                  to={path}
                  end={path === '/'}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-md px-3 py-2 text-sm ${
                      isActive
                        ? 'bg-destaque text-sobre-destaque'
                        : `hover:bg-borda/40 ${planned ? 'text-suave' : ''}`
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
      </div>
      <main id="conteudo" tabIndex={-1} className="mx-auto w-full max-w-5xl p-4 outline-none sm:p-8">
        <Outlet />
      </main>
    </div>
  );
}
