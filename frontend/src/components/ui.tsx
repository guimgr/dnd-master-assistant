import { useEffect, useId, useRef, useState, type ComponentProps, type ReactNode } from 'react';

const VARIANTS = {
  principal: 'bg-destaque text-sobre-destaque hover:opacity-90',
  secundario: 'border border-borda bg-painel hover:border-destaque',
  perigo: 'border border-perigo text-perigo hover:bg-perigo/10',
};

export function Button({
  variant = 'secundario',
  className = '',
  ...props
}: ComponentProps<'button'> & { variant?: keyof typeof VARIANTS }) {
  return (
    <button
      type="button"
      className={`inline-flex min-h-10 items-center justify-center gap-2 rounded-md px-4 py-2 text-sm font-medium transition disabled:opacity-50 ${VARIANTS[variant]} ${className}`}
      {...props}
    />
  );
}

const CONTROL = 'w-full rounded-md border border-borda bg-painel px-3 py-2 text-base';

export function Field({
  label,
  hint,
  error,
  multiline,
  ...props
}: { label: string; hint?: string; error?: string; multiline?: number } & Omit<ComponentProps<'input'>, 'id'>) {
  const id = useId();
  const shared = {
    id,
    className: CONTROL,
    'aria-invalid': error ? true : undefined,
    'aria-describedby': hint || error ? `${id}-nota` : undefined,
  };
  return (
    <div className="space-y-1.5">
      <label htmlFor={id} className="block text-sm font-medium">
        {label}
      </label>
      {multiline ? (
        <textarea {...shared} rows={multiline} {...(props as ComponentProps<'textarea'>)} />
      ) : (
        <input {...shared} {...props} />
      )}
      {(hint || error) && (
        <p id={`${id}-nota`} className={`text-sm ${error ? 'text-perigo' : 'text-suave'}`}>
          {error ?? hint}
        </p>
      )}
    </div>
  );
}

/** `NumberInput` com o nome em cima. */
export const Numero = ({
  label,
  onChange,
  ...props
}: { label: string; value: number; min?: number; max?: number; decimais?: number; disabled?: boolean; onChange: (valor: number) => void }) => (
  <label className="space-y-1.5 text-sm font-medium">
    <span className="block">{label}</span>
    <NumberInput className="w-24 font-normal" onCommit={onChange} {...props} />
  </label>
);

/** Texto gravado ao sair do campo. */
export function CampoSalvo({
  valor,
  onSalvar,
  ...props
}: { label: string; hint?: string; multiline?: number; valor: string; onSalvar: (texto: string) => void }) {
  const [texto, setTexto] = useState(valor);
  return (
    <Field
      {...props}
      value={texto}
      onChange={(event) => setTexto(event.target.value)}
      onBlur={() => texto !== valor && onSalvar(texto)}
    />
  );
}

/** Caixa de marcar com o texto ao lado. */
export const Marca = ({ children, checked, onChange }: { children: ReactNode; checked: boolean; onChange: (marcada: boolean) => void }) => (
  <label className="flex min-h-9 items-center gap-2 text-sm">
    <input type="checkbox" className="size-4 shrink-0 accent-destaque" checked={checked} onChange={(event) => onChange(event.target.checked)} />
    {children}
  </label>
);

export function Select({
  label,
  hint,
  children,
  ...props
}: { label: string; hint?: string } & Omit<ComponentProps<'select'>, 'id'>) {
  const id = useId();
  return (
    <div className="space-y-1.5">
      <label htmlFor={id} className="block text-sm font-medium">
        {label}
      </label>
      <select id={id} className={`${CONTROL} min-h-10`} aria-describedby={hint ? `${id}-nota` : undefined} {...props}>
        {children}
      </select>
      {hint && (
        <p id={`${id}-nota`} className="text-sm text-suave">
          {hint}
        </p>
      )}
    </div>
  );
}

/** Número que só é gravado ao sair do campo ou apertar Enter. */
export function NumberInput({
  value,
  min = 0,
  max = 9999,
  decimais = 0,
  onCommit,
  className = '',
  ...props
}: {
  value: number;
  min?: number;
  max?: number;
  decimais?: number;
  onCommit: (value: number) => void;
} & Omit<ComponentProps<'input'>, 'value' | 'min' | 'max' | 'type' | 'onChange'>) {
  const [draft, setDraft] = useState<string | null>(null);
  const commit = () => {
    const parsed = Number(draft?.replace(',', '.'));
    if (draft !== null && draft.trim() !== '' && Number.isFinite(parsed)) {
      const next = Math.min(max, Math.max(min, Number(parsed.toFixed(decimais))));
      if (next !== value) onCommit(next);
    }
    setDraft(null);
  };
  return (
    <input
      inputMode={decimais ? 'decimal' : 'numeric'}
      className={`min-h-10 rounded-md border border-borda bg-painel px-2 py-1 text-center ${className}`}
      value={draft ?? String(value).replace('.', ',')}
      onFocus={(event) => event.target.select()}
      onChange={(event) => setDraft(event.target.value)}
      onBlur={commit}
      onKeyDown={(event) => {
        if (event.key !== 'Enter' || draft === null) return;
        // Dentro de um formulário, o primeiro Enter confirma o número antes de enviar.
        event.preventDefault();
        commit();
      }}
      {...props}
    />
  );
}

export function PageHeader({ title, children }: { title: string; children?: ReactNode }) {
  useEffect(() => {
    document.title = `${title} · Master Assistant`;
  }, [title]);
  return (
    <header className="mb-6 flex flex-wrap items-center justify-between gap-3 border-b border-borda pb-4">
      <h1 className="min-w-0 text-2xl break-words sm:text-3xl">{title}</h1>
      {children && <div className="flex flex-wrap gap-2">{children}</div>}
    </header>
  );
}

export function Panel({ title, children }: { title?: string; children: ReactNode }) {
  return (
    <section className="rounded-lg border border-borda bg-painel p-5">
      {title && <h2 className="mb-3 text-lg">{title}</h2>}
      {children}
    </section>
  );
}

export function ErrorMessage({ error, onRetry }: { error: Error; onRetry?: () => void }) {
  return (
    <div role="alert" className="flex flex-wrap items-center gap-3 rounded-md border border-perigo p-4 text-perigo">
      <p className="flex-1">{error.message}</p>
      {onRetry && <Button onClick={onRetry}>Tentar de novo</Button>}
    </div>
  );
}

export function Loading() {
  return (
    <p role="status" className="py-8 text-suave">
      Carregando…
    </p>
  );
}

export function Dialog({
  title,
  open,
  onClose,
  wide = false,
  children,
}: {
  title: string;
  open: boolean;
  onClose: () => void;
  wide?: boolean;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();

  useEffect(() => {
    if (open) ref.current?.showModal();
    else ref.current?.close();
  }, [open]);

  return (
    <dialog
      ref={ref}
      aria-labelledby={titleId}
      onClose={onClose}
      className={`m-auto ${wide ? 'w-[min(56rem,calc(100vw-2rem))]' : 'w-[min(32rem,calc(100vw-2rem))]'} rounded-lg border border-borda bg-painel p-6 text-texto backdrop:bg-black/60`}
    >
      <h2 id={titleId} className="mb-4 text-xl">
        {title}
      </h2>
      {open && children}
    </dialog>
  );
}

export function ConfirmDialog({
  title,
  confirmLabel,
  open,
  pending,
  error,
  onConfirm,
  onClose,
  children,
}: {
  title: string;
  confirmLabel: string;
  open: boolean;
  pending: boolean;
  error: Error | null;
  onConfirm: () => void;
  onClose: () => void;
  children: ReactNode;
}) {
  return (
    <Dialog title={title} open={open} onClose={onClose}>
      <div className="space-y-4">
        <div>{children}</div>
        {error && <ErrorMessage error={error} />}
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Cancelar</Button>
          <Button variant="perigo" disabled={pending} onClick={onConfirm}>
            {confirmLabel}
          </Button>
        </div>
      </div>
    </Dialog>
  );
}
