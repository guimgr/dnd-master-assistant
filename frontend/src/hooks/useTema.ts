import { useEffect, useState } from 'react';

export type Tema = 'claro' | 'escuro' | 'sistema';

function readTema(): Tema {
  const saved = localStorage.getItem('tema');
  return saved === 'claro' || saved === 'escuro' ? saved : 'sistema';
}

/** O script em index.html aplica o mesmo critério antes da primeira pintura. */
export function useTema() {
  const [tema, setTema] = useState(readTema);

  useEffect(() => {
    localStorage.setItem('tema', tema);
    const media = window.matchMedia('(prefers-color-scheme: dark)');
    const apply = () =>
      document.documentElement.classList.toggle('dark', tema === 'escuro' || (tema === 'sistema' && media.matches));
    apply();
    media.addEventListener('change', apply);
    return () => media.removeEventListener('change', apply);
  }, [tema]);

  return [tema, setTema] as const;
}
