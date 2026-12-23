import { useQuery } from '@tanstack/react-query';
import { useDeferredValue } from 'react';
import { useSearchParams } from 'react-router-dom';

import { Abas } from '@/components/Abas';
import { ErrorMessage, Field, Loading, PageHeader, Select } from '@/components/ui';
import { api } from '@/services/api';
import { normalize, plural } from '@/services/formato';
import { useConsulta } from './Consulta';
import { ItensProprios } from './ItensProprios';
import { Opcoes, unicos, useFiltros } from './MagiasPage';

export const RARIDADES = ['Comum', 'Incomum', 'Raro', 'Muito raro', 'Lendário', 'Artefato'] as const;
const ABAS = [
  { id: 'livro', label: 'Do Livro do Mestre' },
  { id: 'proprios', label: 'Criados pela mesa' },
];

export const useItensMagicos = () => useQuery({ queryKey: ['biblioteca', 'itens-magicos'], queryFn: api.itensMagicos.listar });

export function ItensMagicosPage() {
  const [params, setParams] = useSearchParams();
  const aba = params.get('aba') === 'proprios' ? 'proprios' : 'livro';
  return (
    <>
      <PageHeader title="Itens mágicos" />
      <div className="space-y-6">
        <Abas label="Origem dos itens" abas={ABAS} atual={aba} onChange={(aba) => setParams({ aba }, { replace: true })} />
        {aba === 'livro' ? <DoLivro /> : <ItensProprios />}
      </div>
    </>
  );
}

function DoLivro() {
  const { data, error, isPending, refetch } = useItensMagicos();
  const { abrir } = useConsulta();
  const { bind, valor } = useFiltros();
  const texto = useDeferredValue(normalize(valor('q')));
  const especial = valor('especial');
  const itens = data?.filter(
    (item) =>
      normalize(item.nome).includes(texto) &&
      (!valor('categoria') || item.categoria === valor('categoria')) &&
      (!valor('raridade') || item.raridades.includes(valor('raridade'))) &&
      (!especial ||
        {
          sintonizacao: item.sintonizacao,
          livre: !item.sintonizacao,
          cargas: item.cargas,
          maldicao: item.amaldicoado,
          consumivel: item.consumivel,
        }[especial]),
  );
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  if (!data.length) return <p className="text-suave">Importe o Livro do Mestre para consultar os itens mágicos.</p>;
  return (
    <div>
      <div className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Field label="Nome" type="search" {...bind('q')} />
        <Select label="Categoria" {...bind('categoria')}>
          <Opcoes todas="Todas" valores={unicos(data.map(({ categoria }) => categoria))} />
        </Select>
        <Select label="Raridade" {...bind('raridade')}>
          <Opcoes todas="Todas" valores={[...RARIDADES]} />
        </Select>
        <Select label="Mostrar" {...bind('especial')}>
          <option value="">Todos</option>
          <option value="sintonizacao">Só com sintonização</option>
          <option value="livre">Só sem sintonização</option>
          <option value="cargas">Só com cargas</option>
          <option value="maldicao">Só amaldiçoados</option>
          <option value="consumivel">Só consumíveis</option>
        </Select>
      </div>
      <p role="status" className="mb-3 text-sm text-suave">
        {plural(itens!.length, 'item', 'itens')}
      </p>
      <ul className="divide-y divide-borda rounded-lg border border-borda bg-painel">
        {itens!.map((item) => (
          <li key={item.chave}>
            <button
              type="button"
              onClick={() => abrir(item.chave)}
              className="grid w-full gap-x-4 gap-y-1 px-4 py-3 text-left hover:bg-borda/30 sm:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)_minmax(0,1.2fr)]"
            >
              <span>
                <span className="font-medium">{item.nome}</span>
                <span className="block text-sm text-suave">p. {item.pagina}</span>
              </span>
              <span className="text-sm">
                {item.categoria}
                {item.subtipo && <span className="block text-suave">{item.subtipo}</span>}
              </span>
              <span className="text-sm">
                {item.raridades.join(', ') || item.raridade_texto}
                <span className="block text-suave">
                  {[
                    item.sintonizacao && `Sintonização${item.sintonizacao_requisito ? ` por ${item.sintonizacao_requisito}` : ''}`,
                    item.cargas && 'Cargas',
                    item.amaldicoado && 'Amaldiçoado',
                    item.consumivel && 'Consumível',
                  ]
                    .filter(Boolean)
                    .join(' · ')}
                </span>
              </span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
