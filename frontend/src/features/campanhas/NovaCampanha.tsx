import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';

import { Button, Dialog, ErrorMessage, Field } from '@/components/ui';
import { useCriarCampanha } from './queries';

export function NovaCampanha({ open, onClose }: { open: boolean; onClose: () => void }) {
  return (
    <Dialog title="Nova campanha" open={open} onClose={onClose}>
      <Form onClose={onClose} />
    </Dialog>
  );
}

function Form({ onClose }: { onClose: () => void }) {
  const [nome, setNome] = useState('');
  const [cenario, setCenario] = useState('');
  const criar = useCriarCampanha();
  const navigate = useNavigate();

  const submit = (event: FormEvent) => {
    event.preventDefault();
    criar.mutate({ nome, cenario }, { onSuccess: ({ id }) => navigate(`/campanhas/${id}`) });
  };

  return (
    <form onSubmit={submit} className="space-y-4">
      <Field label="Nome" autoFocus required maxLength={120} value={nome} onChange={(e) => setNome(e.target.value)} />
      <Field
        label="Cenário"
        hint="Opcional. Exemplo: Greyhawk ou um mundo seu."
        maxLength={120}
        value={cenario}
        onChange={(e) => setCenario(e.target.value)}
      />
      {criar.error && <ErrorMessage error={criar.error} />}
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancelar</Button>
        <Button type="submit" variant="principal" disabled={criar.isPending || !nome.trim()}>
          Criar campanha
        </Button>
      </div>
    </form>
  );
}
