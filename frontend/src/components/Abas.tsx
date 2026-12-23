export function Abas({
  label,
  abas,
  atual,
  onChange,
}: {
  label: string;
  abas: { id: string; label: string }[];
  atual: string;
  onChange: (id: string) => void;
}) {
  return (
    <nav aria-label={label} className="flex flex-wrap gap-1 border-b border-borda">
      {abas.map(({ id, label }) => (
        <button
          key={id}
          type="button"
          aria-current={id === atual ? 'true' : undefined}
          onClick={() => onChange(id)}
          className={`min-h-10 border-b-2 px-3 text-sm ${id === atual ? 'border-destaque font-semibold text-destaque' : 'border-transparent hover:border-borda'}`}
        >
          {label}
        </button>
      ))}
    </nav>
  );
}
