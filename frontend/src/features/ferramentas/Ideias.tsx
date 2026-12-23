import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { Button, ErrorMessage, Field, Numero, Panel, Select } from '@/components/ui';
import { EscolherCampanha } from '@/features/mundo/ListaEntidades';
import { useCriarEntidade, useEditarQualquer } from '@/features/mundo/queries';
import { api } from '@/services/api';
import type { EntidadeEditar, Gerado, Gerar, TipoEntidade } from '@/types';
import { LinhaSorteada, Oficial, SemTabela } from './Oficial';

type Tipo = Gerar['tipo'];
type Tamanho = NonNullable<Gerar['tamanho']>;
const TIPOS: Record<Tipo, string> = {
  aventura: 'Aventura ou missão', assentamento: 'Assentamento', taverna: 'Taverna', masmorra: 'Masmorra',
};
const TAMANHOS: Tamanho[] = ['Aldeia', 'Vila', 'Cidade'];

export function Ideias() {
  const [pedido, setPedido] = useState<Gerar>({ tipo: 'aventura', nivel: 1, tamanho: null, quantos: 4 });
  // Guarda o pedido junto: mudar o formulário não muda o que jogar de novo.
  const [gerado, setGerado] = useState<{ pedido: Gerar; resultado: Gerado } | null>(null);
  const gerar = useMutation({
    mutationFn: (data: Gerar) => api.sorteios.gerar(data),
    onSuccess: (novo, data) =>
      setGerado((antes) =>
        data.campos && antes
          ? {
              ...antes,
              resultado: {
                ...antes.resultado,
                sugestoes: antes.resultado.sugestoes.map((item) => novo.sugestoes.find(({ campo }) => campo === item.campo) ?? item),
              },
            }
          : { pedido: data, resultado: novo },
      ),
  });
  const { tipo } = pedido;
  return (
    <Panel title="Gerar aventura ou lugar">
      <div className="space-y-4">
        <div className="flex flex-wrap items-end gap-3">
          <Select label="O que gerar" value={tipo} onChange={(event) => setPedido({ ...pedido, tipo: event.target.value as Tipo })}>
            {Object.entries(TIPOS).map(([id, nome]) => (
              <option key={id} value={id}>
                {nome}
              </option>
            ))}
          </Select>
          {tipo === 'aventura' && (
            <Numero label="Nível do grupo" min={1} max={20} value={pedido.nivel!} onChange={(nivel) => setPedido({ ...pedido, nivel })} />
          )}
          {tipo === 'assentamento' && (
            <Select
              label="Tamanho"
              value={pedido.tamanho ?? ''}
              onChange={(event) => setPedido({ ...pedido, tamanho: (event.target.value || null) as Tamanho | null })}
            >
              <option value="">Qualquer um</option>
              {TAMANHOS.map((item) => (
                <option key={item}>{item}</option>
              ))}
            </Select>
          )}
          {(tipo === 'assentamento' || tipo === 'masmorra') && (
            <Numero
              label={tipo === 'masmorra' ? 'Áreas' : 'Lojas'}
              min={1}
              max={12}
              value={pedido.quantos!}
              onChange={(quantos) => setPedido({ ...pedido, quantos })}
            />
          )}
          <Button variant="principal" disabled={gerar.isPending} onClick={() => gerar.mutate(pedido)}>
            {gerado ? 'Gerar outro' : 'Gerar'}
          </Button>
        </div>
        {gerar.error && <ErrorMessage error={gerar.error} />}
        {gerado && (
          <>
            <dl className="divide-y divide-borda">
              {gerado.resultado.sugestoes.map(({ campo, rotulo, texto, ref, nota }) => (
                <LinhaSorteada
                  key={campo}
                  rotulo={rotulo}
                  texto={texto}
                  grande={campo === 'taverna' && gerado.pedido.tipo === 'taverna'}
                  ocupado={gerar.isPending}
                  onJogar={() => gerar.mutate({ ...gerado.pedido, campos: [campo] })}
                >
                  <Oficial referencia={ref} />
                  {nota && <SemTabela>{nota}</SemTabela>}
                </LinhaSorteada>
              ))}
            </dl>
            <Guardar key={gerado.pedido.tipo} gerado={gerado.resultado} />
          </>
        )}
      </div>
    </Panel>
  );
}

/** Onde cada resultado entra na página da aventura, da missão ou do lugar. */
function montar({ tipo, sugestoes }: Gerado, comoMissao: boolean): { tipo: TipoEntidade; mudancas: EntidadeEditar } {
  const texto = (campo: string) => sugestoes.find((item) => item.campo === campo)?.texto ?? '';
  const linhas = (...prefixos: string[]) =>
    sugestoes
      .filter(({ campo }) => prefixos.some((prefixo) => campo.startsWith(prefixo)))
      .map(({ rotulo, texto: valor }) => `${rotulo}: ${valor}`)
      .join('\n');
  if (tipo === 'aventura') {
    if (comoMissao) return { tipo: 'missao', mudancas: { notas_mestre: linhas('') } };
    const dados = {
      niveis: sugestoes.find(({ campo }) => campo === 'situacao')!.rotulo.replace('Situação, níveis ', ''),
      premissa: texto('situacao'),
      ganchos: texto('gancho'),
      desfechos: texto('climax'),
    };
    return { tipo: 'aventura', mudancas: { dados } };
  }
  const lugares: Record<Exclude<Tipo, 'aventura'>, EntidadeEditar> = {
    assentamento: {
      dados: {
        tipo_lugar: texto('tamanho').split('.')[0]!,
        caracteristicas: linhas('traco', 'fama', 'taverna', 'loja'),
        perigos: texto('calamidade'),
      },
      notas_mestre: linhas('tamanho', 'lider'),
    },
    taverna: { dados: { tipo_lugar: 'Taverna', segredo: texto('segredo') }, notas_mestre: linhas('nome', 'aparencia', 'personalidade') },
    masmorra: {
      dados: { tipo_lugar: 'Masmorra', caracteristicas: texto('peculiaridade'), perigos: linhas('relacao') },
      notas_mestre: linhas('area'),
    },
  };
  return { tipo: 'localizacao', mudancas: lugares[tipo as Exclude<Tipo, 'aventura'>] };
}

function Guardar({ gerado }: { gerado: Gerado }) {
  const [campanha, setCampanha] = useState('');
  const [nome, setNome] = useState('');
  const [comoMissao, setComoMissao] = useState(false);
  const criar = useCriarEntidade();
  const editar = useEditarQualquer();
  const navigate = useNavigate();
  const nomeFinal = nome.trim() || (gerado.tipo === 'taverna' ? gerado.sugestoes.find(({ campo }) => campo === 'taverna')!.texto : '');
  const gravar = useMutation({
    mutationFn: async () => {
      const { tipo, mudancas } = montar(gerado, comoMissao);
      const { id } = await criar.mutateAsync({ campanha_id: campanha, tipo, nome: nomeFinal });
      await editar(id, mudancas);
      return id;
    },
    onSuccess: (id) => navigate(`/mundo/${id}`),
  });
  return (
    <div className="space-y-3 rounded-md border border-borda p-3">
      <div className="flex flex-wrap items-end gap-3">
        <div className="min-w-48 flex-1">
          <Field
            label="Nome"
            maxLength={120}
            placeholder={gerado.tipo === 'taverna' ? nomeFinal : undefined}
            value={nome}
            onChange={(event) => setNome(event.target.value)}
          />
        </div>
        {gerado.tipo === 'aventura' && (
          <Select label="Guardar como" value={comoMissao ? 'missao' : 'aventura'} onChange={(event) => setComoMissao(event.target.value === 'missao')}>
            <option value="aventura">Aventura</option>
            <option value="missao">Missão</option>
          </Select>
        )}
        <EscolherCampanha value={campanha} onChange={setCampanha} />
        <Button disabled={!campanha || !nomeFinal || gravar.isPending} onClick={() => gravar.mutate()}>
          Guardar na campanha
        </Button>
      </div>
      {gravar.error && <ErrorMessage error={gravar.error} />}
    </div>
  );
}
