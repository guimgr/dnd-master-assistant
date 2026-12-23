import { useMutation } from '@tanstack/react-query';
import { Scale } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { Button, Dialog, ErrorMessage, Field } from '@/components/ui';
import { EscolherCampanha } from '@/features/mundo/ListaEntidades';
import { useCriarEntidade, useEditarQualquer, useEntidades } from '@/features/mundo/queries';
import type { RegistroDetalhe } from '@/types';

/** Avisa que alguma campanha mudou esta regra. O texto do livro continua igual. */
export function RegrasDaCasa({ registro, onAbrir }: { registro: RegistroDetalhe; onAbrir?: () => void }) {
  const { data } = useEntidades({ tipo: 'regra', excluidas: false });
  const daqui = data?.filter(({ dados }) => dados.registro === registro.chave && dados.situacao !== 'Abandonada') ?? [];
  if (!daqui.length) return null;
  return (
    <aside aria-label="Regras da casa" className="space-y-3 rounded-lg border border-dashed border-destaque p-4">
      {daqui.map(({ id, nome, campanha, dados }) => (
        <div key={id}>
          <p className="flex flex-wrap items-center gap-2 text-sm text-suave">
            <Scale aria-hidden className="size-4" />
            {['Regra da casa', campanha, dados.situacao?.toLowerCase()].filter(Boolean).join(' · ')}
          </p>
          <p>
            <Link to={`/mundo/${id}`} onClick={onAbrir} className="text-destaque underline">
              {nome}
            </Link>
          </p>
          {dados.texto && <p className="break-words whitespace-pre-line">{dados.texto}</p>}
        </div>
      ))}
    </aside>
  );
}

export function CriarRegra({ registro }: { registro: RegistroDetalhe }) {
  const [aberto, setAberto] = useState(false);
  return (
    <>
      <Button onClick={() => setAberto(true)}>
        <Scale aria-hidden className="size-4" /> Criar regra da casa sobre isto
      </Button>
      <Dialog title="Nova regra da casa" open={aberto} onClose={() => setAberto(false)}>
        {aberto && <Formulario registro={registro} onClose={() => setAberto(false)} />}
      </Dialog>
    </>
  );
}

function Formulario({ registro, onClose }: { registro: RegistroDetalhe; onClose: () => void }) {
  const [nome, setNome] = useState(registro.nome);
  const [texto, setTexto] = useState('');
  const [campanha, setCampanha] = useState('');
  const criar = useCriarEntidade();
  const editar = useEditarQualquer();
  const navigate = useNavigate();
  const { livro_titulo, pagina } = registro.referencia;
  const gravar = useMutation({
    mutationFn: async () => {
      const { id } = await criar.mutateAsync({ campanha_id: campanha, tipo: 'regra', nome });
      await editar(id, {
        dados: {
          situacao: 'Em teste',
          natureza: 'Mudança de uma regra',
          texto,
          referencia: `${registro.nome}, ${livro_titulo}, p. ${pagina}`,
          registro: registro.chave,
        },
      });
      return id;
    },
    onSuccess: (id) => navigate(`/mundo/${id}`),
  });
  const enviar = (event: FormEvent) => {
    event.preventDefault();
    gravar.mutate();
  };
  return (
    <form onSubmit={enviar} className="space-y-4">
      <p className="text-sm text-suave">
        Começa em teste, como o Livro do Mestre sugere (p. 13). É um lembrete para a mesa: os cálculos da ficha continuam seguindo o livro.
      </p>
      <Field label="Nome" required maxLength={120} value={nome} onChange={(event) => setNome(event.target.value)} />
      <Field label="Como funciona" multiline={4} maxLength={100_000} value={texto} onChange={(event) => setTexto(event.target.value)} />
      <EscolherCampanha value={campanha} onChange={setCampanha} />
      {gravar.error && <ErrorMessage error={gravar.error} />}
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancelar</Button>
        <Button type="submit" variant="principal" disabled={!nome.trim() || !campanha || gravar.isPending}>
          Criar
        </Button>
      </div>
    </form>
  );
}
