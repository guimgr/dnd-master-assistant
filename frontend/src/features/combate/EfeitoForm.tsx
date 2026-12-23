import { useState, type FormEvent } from 'react';

import { Button, ErrorMessage, Field, Select } from '@/components/ui';
import { useRegistros } from '@/features/biblioteca/queries';
import type { Combatente } from '@/types';
import { naOrdem, useCombateAberto } from './contexto';

const EXAUSTAO = 'phb:condicao:exaustao';

export function EfeitoForm({ alvos, onClose, onDone }: { alvos: Combatente[]; onClose: () => void; onDone: () => void }) {
  const { combate, agirEEsperar, gravando } = useCombateAberto();
  const { data } = useRegistros({ livro: 'phb', categoria: 'condicao' });
  const [chave, setChave] = useState('');
  const [nome, setNome] = useState('');
  const [prazo, setPrazo] = useState<'' | 'inicio' | 'fim'>('');
  const [rodadas, setRodadas] = useState('1');
  const [de, setDe] = useState(combate.batalha.vez ?? alvos[0]?.id ?? '');
  const [erro, setErro] = useState<Error | null>(null);
  const condicoes = data?.registros.filter((item) => item.chave !== EXAUSTAO) ?? [];
  const escolhida = condicoes.find((item) => item.chave === chave);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    agirEEsperar({
      tipo: 'efeito',
      ids: alvos.map(({ id }) => id),
      efeito: {
        nome: escolhida?.nome ?? nome,
        chave: escolhida?.chave ?? null,
        ...(prazo && { momento: prazo, rodadas: Number(rodadas), de }),
      },
    }).then(onDone, (error: Error) => setErro(error));
  };
  return (
    <form onSubmit={submit} className="space-y-4">
      <p className="text-sm text-suave">Em {alvos.map((item) => item.nome).join(', ')}</p>
      <Select label="Condição" autoFocus value={chave} onChange={(event) => setChave(event.target.value)}>
        <option value="">Outro efeito</option>
        {condicoes.map((item) => (
          <option key={item.chave} value={item.chave}>
            {item.nome}
          </option>
        ))}
      </Select>
      {!escolhida && (
        <Field
          label="Nome do efeito"
          required
          maxLength={120}
          placeholder="Marca do Caçador"
          value={nome}
          onChange={(event) => setNome(event.target.value)}
        />
      )}
      <Select label="Até quando" value={prazo} onChange={(event) => setPrazo(event.target.value as typeof prazo)}>
        <option value="">Até alguém tirar</option>
        <option value="inicio">Até o início de um turno</option>
        <option value="fim">Até o fim de um turno</option>
      </Select>
      {prazo && (
        <div className="grid grid-cols-[1fr_7rem] gap-3">
          <Select label="Turno de quem" value={de} onChange={(event) => setDe(event.target.value)}>
            {naOrdem(combate).map((item) => (
              <option key={item.id} value={item.id}>
                {item.nome}
              </option>
            ))}
          </Select>
          <Field
            label="Quantas vezes"
            type="number"
            required
            min={1}
            max={999}
            value={rodadas}
            onChange={(event) => setRodadas(event.target.value)}
          />
          <p className="col-span-2 text-sm text-suave">
            Um minuto são 10 vezes. Conta a partir da próxima vez que esse momento chegar.
          </p>
        </div>
      )}
      {erro && <ErrorMessage error={erro} />}
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancelar</Button>
        <Button type="submit" variant="principal" disabled={gravando}>
          Aplicar
        </Button>
      </div>
    </form>
  );
}
