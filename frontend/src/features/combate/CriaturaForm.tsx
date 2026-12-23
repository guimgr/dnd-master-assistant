import { Plus, Trash2 } from 'lucide-react';
import { useState, type FormEvent, type ReactNode } from 'react';

import { Button, ErrorMessage, Field } from '@/components/ui';
import type { CriaturaDados } from '@/types';

type Contador = NonNullable<CriaturaDados['contadores']>[number];

const separar = (texto: string) =>
  texto
    .split(/[,;\n]/)
    .map((parte) => parte.trim())
    .filter(Boolean)
    // "gélido" vira "Gélido", como o tipo de dano se chama no livro.
    .map((parte) => parte[0]!.toLocaleUpperCase('pt-BR') + parte.slice(1));

/** Uma ação por linha: "Mordida: +4 para acertar, 7 (2d4 + 2) Perfurante". */
export const lerAcoes = (texto: string) =>
  texto
    .split('\n')
    .map((linha) => linha.trim())
    .filter(Boolean)
    .map((linha) => {
      const corte = linha.indexOf(':');
      const nome = corte > 0 && corte <= 120 ? linha.slice(0, corte).trim() : 'Ação';
      return { nome, texto: corte > 0 && corte <= 120 ? linha.slice(corte + 1).trim() : linha, secao: 'Ações' };
    });

const VAZIA = {
  nome: '',
  classe_armadura: '10',
  pv_maximo: '',
  bonus_iniciativa: '0',
  nivel_desafio: '',
  xp: '',
  deslocamento: '',
};

export function CriaturaForm({
  inicial,
  submitLabel,
  pending,
  error,
  onSubmit,
  onCancel,
  children,
}: {
  inicial?: CriaturaDados;
  submitLabel: string;
  pending: boolean;
  error: Error | null;
  onSubmit: (dados: CriaturaDados) => void;
  onCancel: () => void;
  children?: ReactNode;
}) {
  const [campos, setCampos] = useState(() =>
    Object.fromEntries(
      Object.entries(VAZIA).map(([nome, vazio]) => [nome, String(inicial?.[nome as keyof typeof VAZIA] ?? vazio)]),
    ) as typeof VAZIA,
  );
  const [defesas, setDefesas] = useState({
    resistencias: inicial?.resistencias?.join(', ') ?? '',
    vulnerabilidades: inicial?.vulnerabilidades?.join(', ') ?? '',
    imunidades: inicial?.imunidades?.join(', ') ?? '',
  });
  const [acoes, setAcoes] = useState(
    () => inicial?.acoes?.map(({ nome, texto }) => `${nome}: ${(texto ?? '').replace(/\s*\n\s*/g, ' ')}`).join('\n') ?? '',
  );
  const [contadores, setContadores] = useState<Contador[]>(inicial?.contadores ?? []);
  const [detalhes, setDetalhes] = useState(inicial?.detalhes ?? '');

  const bind = (nome: keyof typeof VAZIA) => ({
    value: campos[nome],
    onChange: (event: { target: { value: string } }) => setCampos({ ...campos, [nome]: event.target.value }),
  });
  const bindDefesa = (nome: keyof typeof defesas) => ({
    value: defesas[nome],
    onChange: (event: { target: { value: string } }) => setDefesas({ ...defesas, [nome]: event.target.value }),
  });
  const numero = { type: 'number', inputMode: 'numeric' } as const;
  const mudarContador = (index: number, mudancas: Partial<Contador>) =>
    setContadores(contadores.with(index, { ...contadores[index]!, ...mudancas }));

  const submit = (event: FormEvent) => {
    event.preventDefault();
    // O diálogo pode estar dentro de outro formulário na árvore do React.
    event.stopPropagation();
    onSubmit({
      nome: campos.nome,
      classe_armadura: Number(campos.classe_armadura),
      pv_maximo: Number(campos.pv_maximo),
      bonus_iniciativa: Number(campos.bonus_iniciativa),
      nivel_desafio: campos.nivel_desafio.trim(),
      xp: Number(campos.xp),
      deslocamento: campos.deslocamento,
      resistencias: separar(defesas.resistencias),
      vulnerabilidades: separar(defesas.vulnerabilidades),
      imunidades: separar(defesas.imunidades),
      acoes: lerAcoes(acoes),
      contadores: contadores.filter(({ nome }) => nome.trim()),
      detalhes,
    });
  };

  return (
    <form onSubmit={submit} className="space-y-4">
      <Field label="Nome" required maxLength={110} {...bind('nome')} />
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <Field label="PV" required min={1} max={9999} {...numero} {...bind('pv_maximo')} />
        <Field label="CA" required min={1} max={50} {...numero} {...bind('classe_armadura')} />
        <Field label="Bônus de Iniciativa" required min={-10} max={40} {...numero} {...bind('bonus_iniciativa')} />
        <Field label="ND" placeholder="1/4" pattern="\d{1,2}|1/[248]" {...bind('nivel_desafio')} />
        <Field label="XP" min={0} max={1_000_000} {...numero} {...bind('xp')} />
        <Field label="Deslocamento" maxLength={120} placeholder="9 m" {...bind('deslocamento')} />
      </div>
      <Field
        label="Ações e traços"
        multiline={4}
        hint="Um por linha, com o nome antes dos dois-pontos. Os dados viram botões no combate."
        placeholder="Mordida: +4 para acertar, alcance 1,5 m. 7 (2d4 + 2) Perfurante"
        value={acoes}
        onChange={(event) => setAcoes(event.target.value)}
      />
      <details open={Boolean(inicial)}>
        <summary className="cursor-pointer text-sm font-medium">Defesas, usos limitados e anotações</summary>
        <div className="mt-3 space-y-4">
          <Field label="Resistências" placeholder="Gélido, Ígneo" {...bindDefesa('resistencias')} />
          <Field label="Vulnerabilidades" {...bindDefesa('vulnerabilidades')} />
          <Field label="Imunidades" hint="Tipos de dano e condições." {...bindDefesa('imunidades')} />
          <fieldset className="space-y-2">
            <legend className="text-sm font-medium">Usos limitados</legend>
            <p className="text-sm text-suave">Por exemplo: sopro com 1 uso, ou ações lendárias que voltam a cada turno.</p>
            {contadores.map((contador, index) => (
              <div key={index} className="flex flex-wrap items-center gap-2">
                <input
                  aria-label={`Nome do uso ${index + 1}`}
                  maxLength={120}
                  value={contador.nome}
                  onChange={(event) => mudarContador(index, { nome: event.target.value })}
                  className="min-h-10 min-w-32 flex-1 rounded-md border border-borda bg-painel px-3"
                />
                <input
                  type="number"
                  aria-label={`Quantidade do uso ${index + 1}`}
                  min={1}
                  max={99}
                  required
                  value={contador.total}
                  onChange={(event) => mudarContador(index, { total: Number(event.target.value) })}
                  className="min-h-10 w-16 rounded-md border border-borda bg-painel px-2 text-center"
                />
                <select
                  aria-label={`Quando volta o uso ${index + 1}`}
                  value={contador.volta}
                  onChange={(event) => mudarContador(index, { volta: event.target.value as Contador['volta'] })}
                  className="min-h-10 rounded-md border border-borda bg-painel px-2 text-sm"
                >
                  <option value="manual">Você devolve</option>
                  <option value="turno">Volta a cada turno</option>
                </select>
                <Button
                  aria-label={`Tirar o uso ${index + 1}`}
                  className="px-3"
                  onClick={() => setContadores(contadores.filter((_, outro) => outro !== index))}
                >
                  <Trash2 aria-hidden className="size-4" />
                </Button>
              </div>
            ))}
            <Button onClick={() => setContadores([...contadores, { nome: '', total: 1, gasto: 0, volta: 'manual' }])}>
              <Plus aria-hidden className="size-4" /> Adicionar uso
            </Button>
          </fieldset>
          <Field
            label="Anotações"
            multiline={3}
            maxLength={4000}
            placeholder="Atributos, sentidos, táticas"
            value={detalhes}
            onChange={(event) => setDetalhes(event.target.value)}
          />
        </div>
      </details>
      {children}
      {error && <ErrorMessage error={error} />}
      <div className="flex justify-end gap-2">
        <Button onClick={onCancel}>Cancelar</Button>
        <Button type="submit" variant="principal" disabled={pending}>
          {submitLabel}
        </Button>
      </div>
    </form>
  );
}
