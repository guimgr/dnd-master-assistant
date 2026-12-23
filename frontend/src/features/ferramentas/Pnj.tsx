import { useMutation } from '@tanstack/react-query';
import { Dices } from 'lucide-react';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { Button, ErrorMessage, Panel, Select } from '@/components/ui';
import { EscolherCampanha } from '@/features/mundo/ListaEntidades';
import { useCriarEntidade, useEditarQualquer } from '@/features/mundo/queries';
import { api } from '@/services/api';
import type { GerarPnj, PnjGerado } from '@/types';
import { Oficial, SemTabela } from './Oficial';

type Alinhamento = PnjGerado['alinhamento'];
const ALINHAMENTOS: Alinhamento[] = [
  'Ordeiro e Bom', 'Neutro e Bom', 'Caótico e Bom', 'Ordeiro e Neutro', 'Neutro', 'Caótico e Neutro', 'Ordeiro e Mau',
  'Neutro e Mau', 'Caótico e Mau',
];

export function Pnj() {
  const [alinhamento, setAlinhamento] = useState<Alinhamento | ''>('');
  const [pnj, setPnj] = useState<PnjGerado | null>(null);
  const gerar = useMutation({
    mutationFn: (data: GerarPnj) => api.sorteios.pnj(data),
    onSuccess: (novo, { campos }) =>
      setPnj((antes) =>
        campos && antes
          ? { ...antes, sugestoes: antes.sugestoes.map((item) => novo.sugestoes.find(({ campo }) => campo === item.campo) ?? item) }
          : novo,
      ),
  });
  return (
    <Panel title="Gerar PNJ">
      <div className="space-y-4">
        <div className="flex flex-wrap items-end gap-3">
          <Select label="Alinhamento" value={alinhamento} onChange={(event) => setAlinhamento(event.target.value as Alinhamento | '')}>
            <option value="">Qualquer um</option>
            {ALINHAMENTOS.map((item) => (
              <option key={item}>{item}</option>
            ))}
          </Select>
          <Button variant="principal" disabled={gerar.isPending} onClick={() => gerar.mutate({ alinhamento: alinhamento || null })}>
            {pnj ? 'Gerar outro' : 'Gerar'}
          </Button>
        </div>
        {gerar.error && <ErrorMessage error={gerar.error} />}
        {pnj && (
          <>
            <dl className="divide-y divide-borda">
              {pnj.sugestoes.map(({ campo, rotulo, texto, fontes }) => (
                <div key={campo} className="flex items-start justify-between gap-3 py-3">
                  <div className="min-w-0">
                    <dt className="text-sm text-suave">{rotulo}</dt>
                    <dd className={`break-words ${campo === 'nome' ? 'text-xl' : ''}`}>{texto}</dd>
                    <dd className="mt-1">
                      <Oficial referencia={fontes[0]!.ref} />
                    </dd>
                  </div>
                  <Button
                    className="shrink-0 px-3"
                    aria-label={`Jogar de novo: ${rotulo}`}
                    disabled={gerar.isPending}
                    onClick={() => gerar.mutate({ alinhamento: pnj.alinhamento, campos: [campo] })}
                  >
                    <Dices aria-hidden className="size-4" />
                  </Button>
                </div>
              ))}
              <div className="py-3">
                <dt className="text-sm text-suave">Alinhamento</dt>
                <dd>{pnj.alinhamento}</dd>
                <dd className="mt-1">
                  <SemTabela>{pnj.alinhamento_sorteado ? 'Sorteado sem tabela do livro' : 'Escolhido por você'}</SemTabela>
                </dd>
              </div>
            </dl>
            <Guardar pnj={pnj} />
          </>
        )}
      </div>
    </Panel>
  );
}

function Guardar({ pnj }: { pnj: PnjGerado }) {
  const [campanha, setCampanha] = useState('');
  const criar = useCriarEntidade();
  const editar = useEditarQualquer();
  const navigate = useNavigate();
  const gravar = useMutation({
    mutationFn: async () => {
      const { nome, ...dados } = Object.fromEntries(pnj.sugestoes.map(({ campo, texto }) => [campo, texto]));
      const { id } = await criar.mutateAsync({ campanha_id: campanha, tipo: 'pnj', nome: nome! });
      await editar(id, { dados: { ...dados, alinhamento: pnj.alinhamento } });
      return id;
    },
    onSuccess: (id) => navigate(`/mundo/${id}`),
  });
  return (
    <div className="space-y-3 rounded-md border border-borda p-3">
      <div className="flex flex-wrap items-end gap-3">
        <EscolherCampanha value={campanha} onChange={setCampanha} />
        <Button disabled={!campanha || gravar.isPending} onClick={() => gravar.mutate()}>
          Guardar como PNJ
        </Button>
      </div>
      {gravar.error && <ErrorMessage error={gravar.error} />}
    </div>
  );
}
