import { Button } from '@/components/ui';
import type { AutosaveStatus } from '@/hooks/useAutosave';

const STATUS: Record<AutosaveStatus, string> = {
  salvo: 'Tudo salvo',
  pendente: 'Alterações não salvas',
  salvando: 'Salvando…',
  erro: 'Não foi possível salvar',
};

export const Salvamento = ({ status, onRetry }: { status: AutosaveStatus; onRetry: () => void }) => (
  <div className="mb-4 flex min-h-10 flex-wrap items-center gap-3 text-sm">
    <p role="status" className={status === 'erro' ? 'text-perigo' : 'text-suave'}>
      {STATUS[status]}
    </p>
    {status === 'erro' && <Button onClick={onRetry}>Tentar de novo</Button>}
  </div>
);
