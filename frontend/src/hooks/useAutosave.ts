import { useCallback, useEffect, useRef, useState } from 'react';

export type AutosaveStatus = 'salvo' | 'pendente' | 'salvando' | 'erro';

const DELAY_MS = 700;

/**
 * Junta alterações e grava após uma pausa. As gravações nunca se sobrepõem,
 * e as alterações de uma gravação que falhou voltam para a fila.
 */
export function useAutosave<T extends object>(save: (changes: Partial<T>) => Promise<unknown>) {
  const [status, setStatus] = useState<AutosaveStatus>('salvo');
  const saveRef = useRef(save);
  const pending = useRef<Partial<T>>({});
  const saving = useRef(false);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);

  useEffect(() => {
    saveRef.current = save;
  });

  const flush = useCallback(async () => {
    clearTimeout(timer.current);
    if (saving.current) return;
    saving.current = true;
    try {
      while (Object.keys(pending.current).length > 0) {
        const changes = pending.current;
        pending.current = {};
        setStatus('salvando');
        try {
          await saveRef.current(changes);
        } catch {
          pending.current = { ...changes, ...pending.current };
          setStatus('erro');
          return;
        }
      }
      setStatus('salvo');
    } finally {
      saving.current = false;
    }
  }, []);

  const change = useCallback(
    (changes: Partial<T>) => {
      pending.current = { ...pending.current, ...changes };
      setStatus('pendente');
      clearTimeout(timer.current);
      timer.current = setTimeout(flush, DELAY_MS);
    },
    [flush],
  );

  /** Retira da fila um campo que ficou inválido antes de ser gravado. */
  const discard = useCallback((field: keyof T) => {
    delete pending.current[field];
  }, []);

  useEffect(() => {
    const warn = (event: BeforeUnloadEvent) => {
      if (saving.current || Object.keys(pending.current).length > 0) event.preventDefault();
    };
    window.addEventListener('beforeunload', warn);
    return () => {
      window.removeEventListener('beforeunload', warn);
      void flush();
    };
  }, [flush]);

  return { status, change, discard, flush };
}
