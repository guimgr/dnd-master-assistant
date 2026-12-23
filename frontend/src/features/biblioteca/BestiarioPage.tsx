import { useDeferredValue } from 'react';

import { ErrorMessage, Field, Loading, PageHeader, Select } from '@/components/ui';
import { NIVEIS_DE_DESAFIO, valorDoDesafio } from '@/features/combate/desafio';
import { Pagina } from '@/features/personagens/partes';
import { normalize, plural } from '@/services/formato';
import { useConsulta } from './Consulta';
import { Opcoes, unicos, useFiltros } from './MagiasPage';
import { useBestiario } from './queries';

const TAMANHOS = ['Minúsculo', 'Pequeno', 'Médio', 'Grande', 'Enorme', 'Colossal'];

export function BestiarioPage() {
  const { data, error, isPending, refetch } = useBestiario();
  const { abrir } = useConsulta();
  const { bind, valor } = useFiltros();
  const texto = useDeferredValue(normalize(valor('q')));
  const [de, ate] = [valor('de'), valor('ate')].map((nivel) => (nivel ? valorDoDesafio(nivel) : null));
  const criaturas = (data ?? []).filter((item) => {
    const desafio = valorDoDesafio(item.nivel_desafio);
    return (
      normalize(item.nome).includes(texto) &&
      (!valor('tipo') || item.tipo === valor('tipo')) &&
      (!valor('tamanho') || item.tamanhos.includes(valor('tamanho'))) &&
      (!valor('habitat') || item.habitats.includes(valor('habitat'))) &&
      (de == null || (desafio !== null && desafio >= de)) &&
      (ate == null || (desafio !== null && desafio <= ate)) &&
      (!valor('especial') || item.lendaria)
    );
  });
  if (valor('ordem') === 'nd') {
    criaturas.sort((a, b) => (valorDoDesafio(a.nivel_desafio) ?? -1) - (valorDoDesafio(b.nivel_desafio) ?? -1));
  }
  return (
    <>
      <PageHeader title="Bestiário" />
      {isPending && <Loading />}
      {error && <ErrorMessage error={error} onRetry={refetch} />}
      {data && !data.some(({ ref }) => ref.livro === 'mm') && (
        <p className="mb-4 text-suave">
          Importe o Livro dos Monstros para ver todas as criaturas.
          {data.length > 0 && ' Por enquanto, estão aqui as dos outros livros.'}
        </p>
      )}
      {data && data.length > 0 && (
        <>
          <div className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Field label="Nome" type="search" {...bind('q')} />
            <Select label="Tipo" {...bind('tipo')}>
              <Opcoes todas="Todos" valores={unicos(data.map(({ tipo }) => tipo).filter(Boolean))} />
            </Select>
            <Select label="ND, de" {...bind('de')}>
              <Opcoes todas="Qualquer" valores={NIVEIS_DE_DESAFIO} />
            </Select>
            <Select label="ND, até" {...bind('ate')}>
              <Opcoes todas="Qualquer" valores={NIVEIS_DE_DESAFIO} />
            </Select>
            <Select label="Habitat" {...bind('habitat')}>
              <Opcoes todas="Todos" valores={unicos(data.flatMap(({ habitats }) => habitats))} />
            </Select>
            <Select label="Tamanho" {...bind('tamanho')}>
              <Opcoes todas="Todos" valores={TAMANHOS} />
            </Select>
            <Select label="Mostrar" {...bind('especial')}>
              <option value="">Todas</option>
              <option value="lendaria">Só com ações lendárias</option>
            </Select>
            <Select label="Ordem" {...bind('ordem')}>
              <option value="">Por nome</option>
              <option value="nd">Por Nível de Desafio</option>
            </Select>
          </div>
          <p role="status" className="mb-3 text-sm text-suave">
            {plural(criaturas.length, 'criatura', 'criaturas')}
          </p>
          <ul className="divide-y divide-borda rounded-lg border border-borda bg-painel">
            {criaturas.map((item) => (
              <li key={item.chave}>
                <button
                  type="button"
                  onClick={() => abrir(item.chave)}
                  className="grid w-full gap-x-4 gap-y-1 px-4 py-3 text-left hover:bg-borda/30 sm:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)_minmax(0,1.2fr)]"
                >
                  <span>
                    <span className="font-medium">{item.nome}</span> <Pagina referencia={item.ref} />
                    <span className="block text-sm text-suave">{item.descricao}</span>
                  </span>
                  <span className="text-sm">
                    {item.nivel_desafio === null ? 'Sem ND' : `ND ${item.nivel_desafio}`}
                    {item.xp !== null && ` · ${item.xp.toLocaleString('pt-BR')} XP`}
                    <span className="block text-suave">
                      CA {item.classe_armadura} · PV {item.pontos_vida}
                    </span>
                  </span>
                  <span className="text-sm">
                    {item.habitats.join(', ')}
                    {item.lendaria && <span className="block text-suave">Ações lendárias</span>}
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
