import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { Button, ErrorMessage, Field, Panel, Select } from '@/components/ui';
import { useEstadoIA } from '@/features/assistente/queries';
import { EscolherCampanha } from '@/features/mundo/ListaEntidades';
import { useCriarEntidade, useEditarQualquer } from '@/features/mundo/queries';
import { api } from '@/services/api';
import type { PedidoCriacao, Proposta } from '@/types';

const TIPOS: Record<PedidoCriacao['tipo'], string> = {
  pnj: 'PNJ', localizacao: 'Lugar', faccao: 'Facção', missao: 'Missão', aventura: 'Aventura', evento: 'Evento',
};

export function CriarComIA() {
  const { data: estado } = useEstadoIA();
  const [tipo, setTipo] = useState<PedidoCriacao['tipo']>('pnj');
  const [pedido, setPedido] = useState('');
  const [campanha, setCampanha] = useState('');
  const criar = useMutation({ mutationFn: api.assistente.criar });
  const pronta = estado?.pronto === true && estado.modelo !== null;
  return (
    <Panel title="Criar com IA">
      <div className="space-y-4">
        {estado && !pronta && (
          <p>
            Falta preparar um modelo de IA neste computador.{' '}
            <Link to="/configuracoes" className="text-destaque underline">
              Abrir Configurações
            </Link>
          </p>
        )}
        <div className="grid gap-3 sm:grid-cols-2">
          <Select label="O que criar" value={tipo} onChange={(event) => setTipo(event.target.value as PedidoCriacao['tipo'])}>
            {Object.entries(TIPOS).map(([id, nome]) => (
              <option key={id} value={id}>
                {nome}
              </option>
            ))}
          </Select>
          <EscolherCampanha value={campanha} onChange={setCampanha} />
        </div>
        <Field
          label="Sua ideia"
          hint="Pode ficar em branco. O que já existe na campanha também é levado em conta."
          multiline={3}
          maxLength={1000}
          placeholder="Exemplo: uma ferreira que esconde de quem fugiu"
          value={pedido}
          onChange={(event) => setPedido(event.target.value)}
        />
        <Button
          variant="principal"
          disabled={!pronta || criar.isPending}
          onClick={() => criar.mutate({ tipo, pedido, campanha_id: campanha || null })}
        >
          {criar.data ? 'Criar outra versão' : 'Criar'}
        </Button>
        {criar.isPending && (
          <p role="status" className="text-suave">
            Escrevendo… Sem placa de vídeo, pode levar um ou dois minutos.
          </p>
        )}
        {criar.error && <ErrorMessage error={criar.error} />}
        {criar.data && !criar.isPending && <Revisar key={criar.submittedAt} proposta={criar.data} campanha={campanha} />}
      </div>
    </Panel>
  );
}

function Revisar({ proposta, campanha }: { proposta: Proposta; campanha: string }) {
  const [nome, setNome] = useState(proposta.nome);
  const [dados, setDados] = useState(Object.fromEntries(proposta.campos.map(({ chave, texto }) => [chave, texto])));
  const criar = useCriarEntidade();
  const editar = useEditarQualquer();
  const navigate = useNavigate();
  const gravar = useMutation({
    mutationFn: async () => {
      const tipo = proposta.tipo as PedidoCriacao['tipo'];
      const { id } = await criar.mutateAsync({ campanha_id: campanha, tipo, nome: nome.trim() });
      await editar(id, { dados });
      return id;
    },
    onSuccess: (id) => navigate(`/mundo/${id}`),
  });
  return (
    <section aria-label="Sugestão" className="space-y-4 rounded-md border border-borda p-4">
      <p>
        <span className="rounded border border-dashed border-suave px-1.5 py-0.5 text-xs text-suave">
          Sugestão da IA ({proposta.modelo})
        </span>{' '}
        <span className="text-sm text-suave">Mude o que quiser. Só é gravado quando você guardar.</span>
      </p>
      <Field label="Nome" maxLength={120} value={nome} onChange={(event) => setNome(event.target.value)} />
      {proposta.campos.map(({ chave, rotulo, linhas }) => (
        <Field
          key={chave}
          label={rotulo}
          multiline={linhas > 1 ? linhas : undefined}
          value={dados[chave]}
          onChange={(event) => setDados({ ...dados, [chave]: event.target.value })}
        />
      ))}
      <Button variant="principal" disabled={!campanha || !nome.trim() || gravar.isPending} onClick={() => gravar.mutate()}>
        Guardar na campanha
      </Button>
      {!campanha && <p className="text-sm text-suave">Escolha a campanha acima para guardar.</p>}
      {gravar.error && <ErrorMessage error={gravar.error} />}
    </section>
  );
}
