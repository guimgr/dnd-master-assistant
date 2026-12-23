import { ChevronDown, ChevronUp, Plus, X } from 'lucide-react';
import { Link } from 'react-router-dom';

import { Button, Field, Select } from '@/components/ui';
import { useCombates } from '@/features/combate/queries';
import type { Cena, ItemMarcavel } from '@/types';

const novoId = () => crypto.randomUUID();
const icone = 'grid size-10 shrink-0 place-items-center rounded-md hover:bg-borda/40 disabled:opacity-30';

const trocar = <T,>(lista: T[], de: number, para: number) => {
  const nova = [...lista];
  [nova[de], nova[para]] = [nova[para]!, nova[de]!];
  return nova;
};

/** Pistas e recompensas: um texto e uma marca. */
export function ItensMarcaveis({
  itens,
  nome,
  marca,
  placeholder,
  onChange,
}: {
  itens: ItemMarcavel[];
  nome: string;
  marca: string;
  placeholder: string;
  onChange: (itens: ItemMarcavel[]) => void;
}) {
  const mudar = (id: string, campos: Partial<ItemMarcavel>) =>
    onChange(itens.map((item) => (item.id === id ? { ...item, ...campos } : item)));
  return (
    <div className="space-y-2">
      <ul className="space-y-2">
        {itens.map((item, index) => (
          <li key={item.id} className="flex items-start gap-2">
            <input
              type="checkbox"
              className="mt-3 size-4 shrink-0 accent-destaque"
              aria-label={`${marca}: ${nome} ${index + 1}`}
              title={marca}
              checked={item.feito}
              onChange={(event) => mudar(item.id, { feito: event.target.checked })}
            />
            <textarea
              rows={1}
              aria-label={`${nome} ${index + 1}`}
              placeholder={placeholder}
              maxLength={10_000}
              value={item.texto}
              onChange={(event) => mudar(item.id, { texto: event.target.value })}
              className={`field-sizing-content min-h-10 w-full rounded-md border border-borda bg-painel px-3 py-2 ${item.feito ? 'text-suave line-through' : ''}`}
            />
            <button
              type="button"
              aria-label={`Tirar ${nome.toLowerCase()} ${index + 1}`}
              className={icone}
              onClick={() => onChange(itens.filter(({ id }) => id !== item.id))}
            >
              <X className="size-4" />
            </button>
          </li>
        ))}
      </ul>
      <Button onClick={() => onChange([...itens, { id: novoId(), texto: '', feito: false }])}>
        <Plus aria-hidden className="size-4" /> {nome}
      </Button>
    </div>
  );
}

const CHANCES = { certo: 'Certa', possivel: 'Possível', improvavel: 'Improvável' };
const TIPOS = { '': 'Sem tipo', combate: 'Combate', social: 'Interação social', exploracao: 'Exploração' };

export function Cenas({ cenas, campanhaId, onChange }: { cenas: Cena[]; campanhaId: string; onChange: (cenas: Cena[]) => void }) {
  const { data } = useCombates();
  const combates = data?.filter((item) => item.campanha_id === campanhaId) ?? [];
  const mudar = (id: string, campos: Partial<Cena>) =>
    onChange(cenas.map((cena) => (cena.id === id ? { ...cena, ...campos } : cena)));
  const opcoes = (rotulos: Record<string, string>) =>
    Object.entries(rotulos).map(([value, label]) => (
      <option key={value} value={value}>
        {label}
      </option>
    ));
  return (
    <div className="space-y-3">
      <ol className="space-y-3">
        {cenas.map((cena, index) => (
          <li key={cena.id} className={`rounded-md border border-borda p-3 ${cena.feita ? 'border-dashed bg-fundo' : ''}`}>
            <div className="flex flex-wrap items-center gap-2">
              <input
                type="checkbox"
                className="size-4 shrink-0 accent-destaque"
                aria-label={`Já jogada: cena ${index + 1}`}
                title="Já jogada"
                checked={cena.feita}
                onChange={(event) => mudar(cena.id, { feita: event.target.checked })}
              />
              <input
                aria-label={`Título da cena ${index + 1}`}
                placeholder="Título da cena"
                maxLength={120}
                value={cena.titulo}
                onChange={(event) => mudar(cena.id, { titulo: event.target.value })}
                className="min-h-10 min-w-0 flex-1 basis-44 rounded-md border border-borda bg-painel px-3 font-medium"
              />
              <div className="ml-auto flex">
                <button type="button" aria-label={`Subir cena ${index + 1}`} disabled={index === 0} className={icone} onClick={() => onChange(trocar(cenas, index, index - 1))}>
                  <ChevronUp className="size-4" />
                </button>
                <button type="button" aria-label={`Descer cena ${index + 1}`} disabled={index === cenas.length - 1} className={icone} onClick={() => onChange(trocar(cenas, index, index + 1))}>
                  <ChevronDown className="size-4" />
                </button>
                <button type="button" aria-label={`Tirar cena ${index + 1}`} className={icone} onClick={() => onChange(cenas.filter(({ id }) => id !== cena.id))}>
                  <X className="size-4" />
                </button>
              </div>
            </div>
            <div className="mt-3 space-y-3">
              <div className="grid gap-3 sm:grid-cols-3">
                <Select label="Tipo" value={cena.tipo} onChange={(event) => mudar(cena.id, { tipo: event.target.value as Cena['tipo'] })}>
                  {opcoes(TIPOS)}
                </Select>
                <Select label="Chance" value={cena.chance} onChange={(event) => mudar(cena.id, { chance: event.target.value as Cena['chance'] })}>
                  {opcoes(CHANCES)}
                </Select>
                {(combates.length > 0 || cena.combate_id) && (
                  <Select label="Combate" value={cena.combate_id ?? ''} onChange={(event) => mudar(cena.id, { combate_id: event.target.value || null })}>
                    <option value="">Nenhum</option>
                    {combates.map(({ id, nome }) => (
                      <option key={id} value={id}>
                        {nome}
                      </option>
                    ))}
                  </Select>
                )}
              </div>
              {cena.combate_id && combates.some(({ id }) => id === cena.combate_id) && (
                <Link to={`/combate/${cena.combate_id}`} className="inline-block text-sm text-destaque underline">
                  Abrir o combate
                </Link>
              )}
              <Field label="Anotações da cena" multiline={3} maxLength={10_000} value={cena.texto} onChange={(event) => mudar(cena.id, { texto: event.target.value })} />
            </div>
          </li>
        ))}
      </ol>
      <Button
        onClick={() =>
          onChange([...cenas, { id: novoId(), titulo: '', tipo: '', chance: 'certo', texto: '', combate_id: null, feita: false }])
        }
      >
        <Plus aria-hidden className="size-4" /> Cena
      </Button>
    </div>
  );
}
