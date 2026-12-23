import { useDeferredValue, useEffect, useRef } from 'react';
import { useSearchParams } from 'react-router-dom';

import { ErrorMessage, Field, Loading, PageHeader, Select } from '@/components/ui';
import { normalize, plural } from '@/services/formato';
import { useConsulta } from './Consulta';
import { useMagias } from './queries';

export function useFiltros() {
  const [params, setParams] = useSearchParams();
  // O endereço só muda na próxima renderização. Sem isto, duas mudanças seguidas perderiam a primeira.
  const recentes = useRef(params);
  useEffect(() => {
    recentes.current = params;
  }, [params]);

  const mudar = (filtros: Record<string, string>) => {
    const novos = new URLSearchParams(recentes.current);
    for (const [nome, valor] of Object.entries(filtros)) {
      if (valor) novos.set(nome, valor);
      else novos.delete(nome);
    }
    recentes.current = novos;
    setParams(novos, { replace: true });
  };
  return {
    mudar,
    valor: (nome: string) => params.get(nome) ?? '',
    bind: (nome: string) => ({
      value: params.get(nome) ?? '',
      onChange: (event: { target: { value: string } }) => mudar({ [nome]: event.target.value }),
    }),
  };
}

export const unicos = (valores: string[]) => [...new Set(valores)].sort((a, b) => a.localeCompare(b, 'pt-BR'));

export const Opcoes = ({ todas, valores }: { todas: string; valores: string[] }) => (
  <>
    <option value="">{todas}</option>
    {valores.map((valor) => (
      <option key={valor}>{valor}</option>
    ))}
  </>
);

export function MagiasPage() {
  const { data, error, isPending, refetch } = useMagias();
  const { abrir } = useConsulta();
  const { bind, valor } = useFiltros();
  const texto = useDeferredValue(normalize(valor('q')));
  const circulo = valor('circulo');
  const especial = valor('especial');
  const magias = data?.filter(
    (magia) =>
      normalize(magia.nome).includes(texto) &&
      (!circulo || magia.circulo === Number(circulo)) &&
      (!valor('classe') || magia.classes.includes(valor('classe'))) &&
      (!valor('escola') || magia.escola === valor('escola')) &&
      (!especial || (especial === 'ritual' ? magia.ritual : magia.concentracao)),
  );
  return (
    <>
      <PageHeader title="Magias" />
      {isPending && <Loading />}
      {error && <ErrorMessage error={error} onRetry={refetch} />}
      {data && magias && (
        <>
          <div className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            <Field label="Nome" type="search" {...bind('q')} />
            <Select label="Classe" {...bind('classe')}>
              <Opcoes todas="Todas" valores={unicos(data.flatMap((magia) => magia.classes))} />
            </Select>
            <Select label="Círculo" {...bind('circulo')}>
              <option value="">Todos</option>
              {Array.from({ length: 10 }, (_, item) => (
                <option key={item} value={item}>
                  {item === 0 ? 'Truques' : `${item}º círculo`}
                </option>
              ))}
            </Select>
            <Select label="Escola" {...bind('escola')}>
              <Opcoes todas="Todas" valores={unicos(data.map((magia) => magia.escola))} />
            </Select>
            <Select label="Mostrar" {...bind('especial')}>
              <option value="">Todas</option>
              <option value="ritual">Só rituais</option>
              <option value="concentracao">Só com Concentração</option>
            </Select>
          </div>
          <p role="status" className="mb-3 text-sm text-suave">
            {plural(magias.length, 'magia', 'magias')}
          </p>
          <ul className="divide-y divide-borda rounded-lg border border-borda bg-painel">
            {magias.map((magia) => (
              <li key={magia.chave}>
                <button
                  type="button"
                  onClick={() => abrir(magia.chave)}
                  className="grid w-full gap-x-4 gap-y-1 px-4 py-3 text-left hover:bg-borda/30 sm:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)_minmax(0,1.2fr)]"
                >
                  <span>
                    <span className="font-medium">{magia.nome}</span>
                    <span className="block text-sm text-suave">
                      {magia.circulo === 0 ? 'Truque' : `${magia.circulo}º círculo`} · {magia.escola}
                    </span>
                  </span>
                  <span className="text-sm">
                    {magia.tempo_conjuracao}
                    <span className="block text-suave">{magia.alcance}</span>
                  </span>
                  <span className="text-sm">
                    {magia.classes.join(', ')}
                    <span className="block text-suave">{magia.duracao}</span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </>
  );
}
