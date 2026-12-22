import { useState } from 'react';

import { Button, Field, Panel, Select } from '@/components/ui';
import { useCampanhas } from '@/features/campanhas/queries';
import { useAutosave } from '@/hooks/useAutosave';
import { useFicha } from './contexto';

const TEXTOS = [
  ['aparencia', 'Aparência', 3],
  ['personalidade', 'Personalidade', 3],
  ['historia', 'História', 6],
  ['notas', 'Anotações', 6],
] as const;

interface Formulario {
  nome: string;
  jogador: string;
  alinhamento: string;
  aparencia: string;
  personalidade: string;
  historia: string;
  notas: string;
}

/** Identidade e textos livres, com gravação automática. */
export function Detalhes() {
  const { personagem, alterarEEsperar, alterar } = useFicha();
  const { ficha } = personagem;
  const [form, setForm] = useState<Formulario>({
    nome: personagem.nome,
    jogador: personagem.jogador,
    alinhamento: ficha.alinhamento ?? '',
    aparencia: ficha.aparencia ?? '',
    personalidade: ficha.personalidade ?? '',
    historia: ficha.historia ?? '',
    notas: ficha.notas ?? '',
  });
  const { status, change, discard, flush } = useAutosave<Formulario>(({ nome, jogador, ...textos }) =>
    alterarEEsperar({
      acao: 'editar',
      ...(nome !== undefined && { nome }),
      ...(jogador !== undefined && { jogador }),
      ...(Object.keys(textos).length > 0 && { ficha: textos }),
    }),
  );
  const bind = (field: keyof Formulario) => ({
    value: form[field],
    onChange: (event: { target: { value: string } }) => {
      const { value } = event.target;
      setForm((atual) => ({ ...atual, [field]: value }));
      if (field === 'nome' && !value.trim()) discard('nome');
      else change({ [field]: value });
    },
  });
  const campanhas = useCampanhas();
  return (
    <Panel>
      <div className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <Field
            label="Nome"
            maxLength={120}
            error={form.nome.trim() ? undefined : 'O personagem precisa de um nome. O anterior foi mantido.'}
            {...bind('nome')}
          />
          <Field label="Jogador" maxLength={120} {...bind('jogador')} />
          <Field label="Alinhamento" maxLength={120} {...bind('alinhamento')} />
          <Select
            label="Campanha"
            value={personagem.campanha_id ?? ''}
            onChange={(event) => alterar({ acao: 'editar', campanha_id: event.target.value || null })}
          >
            <option value="">Nenhuma</option>
            {campanhas.data?.map((campanha) => (
              <option key={campanha.id} value={campanha.id}>
                {campanha.nome}
              </option>
            ))}
          </Select>
        </div>
        {TEXTOS.map(([field, label, linhas]) => (
          <Field key={field} label={label} multiline={linhas} maxLength={100_000} {...bind(field)} />
        ))}
        <div className="flex items-center gap-3 text-sm">
          <p role="status" className={status === 'erro' ? 'text-perigo' : 'text-suave'}>
            {status === 'salvo' ? 'Tudo salvo' : status === 'erro' ? 'Não foi possível salvar' : 'Salvando…'}
          </p>
          {status === 'erro' && <Button onClick={flush}>Tentar de novo</Button>}
        </div>
      </div>
    </Panel>
  );
}
