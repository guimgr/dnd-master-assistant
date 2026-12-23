import { Check, X } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { Link, useParams } from 'react-router-dom';

import { Button, ErrorMessage, Field, Loading, PageHeader, Panel } from '@/components/ui';
import type { RegistroDetalhe } from '@/types';
import { Blocos } from './Blocos';
import { CriarRegra, RegrasDaCasa } from './RegrasDaCasa';
import { BookPage, Breadcrumb, Citation, SituationBadge } from './partes';
import { useCorrigir, useDesfazerCorrecao, useDesfazerRevisao, useRegistro, useRevisar } from './queries';
import { categoryLabel, fieldLabel, formatValue, SITUACOES } from './rotulos';

type Campo = RegistroDetalhe['campos'][number];

export function RegistroPage() {
  const { chave = '' } = useParams();
  const { data, error, isPending, refetch } = useRegistro(chave);
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  const reviewed = data.situacao === 'validado' || data.situacao === 'rejeitado';
  return (
    <>
      <Breadcrumb caminho={data.caminho} />
      <PageHeader title={data.nome}>
        <Citation referencia={data.referencia} />
      </PageHeader>
      <div className="space-y-6">
        <p className="flex flex-wrap items-center gap-2 text-sm text-suave">
          {categoryLabel(data.categoria)} <SituationBadge situacao={data.situacao} /> 
          {data.pendencias.length > 0 && !reviewed
            ? 'A conferência automática encontrou diferenças.'
            : SITUACOES[data.situacao].help}
        </p>
        {data.pendencias.length > 0 && !reviewed && <Differences registro={data} />}
        {data.correcoes.length > 0 && <Corrections registro={data} />}
        <RegrasDaCasa registro={data} />
        <Panel>
          <Blocos blocos={data.blocos} />
        </Panel>
        <CriarRegra registro={data} />
        {data.grupo && (
          <p>
            <Link to={`/regras/secoes/${data.grupo.id}`} className="text-destaque underline">
              Texto do livro sobre {data.grupo.titulo}
            </Link>
          </p>
        )}
        {data.secao_id && data.secao_id !== data.grupo?.id && (
          <p>
            <Link to={`/regras/secoes/${data.secao_id}`} className="text-destaque underline">
              Abrir a seção completa no livro
            </Link>
          </p>
        )}
        <BookPage key={chave} referencia={data.referencia} open={data.pendencias.length > 0 && !reviewed} />
        <Review key={`${chave}:revisao`} registro={data} />
      </div>
    </>
  );
}

function Differences({ registro }: { registro: RegistroDetalhe }) {
  return (
    <Panel title="Divergências encontradas">
      <ul className="space-y-2">
        {registro.pendencias.map((item, index) => (
          <li key={index}>
            <strong>{fieldLabel(item.campo)}:</strong> lido “{item.valor_lido || 'vazio'}”; esperado:{' '}
            {item.valor_esperado}.
          </li>
        ))}
      </ul>
    </Panel>
  );
}

function Corrections({ registro }: { registro: RegistroDetalhe }) {
  const desfazer = useDesfazerCorrecao(registro.chave);
  return (
    <Panel title="Suas correções">
      <p className="mb-3 text-sm text-suave">Valem nos cálculos e filtros. O texto abaixo continua como no livro.</p>
      {desfazer.error && <ErrorMessage error={desfazer.error} />}
      <ul className="divide-y divide-borda">
        {registro.correcoes.map((item) => (
          <li key={item.campo} className="flex flex-wrap items-center justify-between gap-3 py-2">
            <div className="min-w-0">
              <p>
                <strong>{fieldLabel(item.campo)}:</strong> {formatValue(item.valor_original)} →{' '}
                {formatValue(item.valor_corrigido)}
              </p>
              {item.motivo && <p className="text-sm text-suave">{item.motivo}</p>}
              {!item.atual && (
                <p className="text-sm text-perigo">Sem efeito: o livro foi importado de novo e o valor original mudou.</p>
              )}
            </div>
            <Button
              aria-label={`Desfazer correção de ${fieldLabel(item.campo)}`}
              disabled={desfazer.isPending}
              onClick={() => desfazer.mutate(item.campo)}
            >
              Desfazer
            </Button>
          </li>
        ))}
      </ul>
    </Panel>
  );
}

function Review({ registro }: { registro: RegistroDetalhe }) {
  const [note, setNote] = useState(registro.observacao);
  const [correcting, setCorrecting] = useState(false);
  const revisar = useRevisar(registro.chave);
  const desfazer = useDesfazerRevisao(registro.chave);
  const reviewed = registro.situacao === 'validado' || registro.situacao === 'rejeitado';
  const error = revisar.error ?? desfazer.error;

  return (
    <Panel title="Sua conferência">
      <div className="space-y-4">
        {registro.revisao_desatualizada && (
          <p className="text-perigo">Você já tinha conferido, mas o conteúdo mudou na última importação.</p>
        )}
        {error && <ErrorMessage error={error} />}
        {reviewed ? (
          <>
            {registro.observacao && <p>{registro.observacao}</p>}
            <Button disabled={desfazer.isPending} onClick={() => desfazer.mutate()}>
              Desfazer conferência
            </Button>
          </>
        ) : correcting ? (
          <CorrectionForm registro={registro} onClose={() => setCorrecting(false)} />
        ) : (
          <>
            <Field
              label="Observação (opcional)"
              maxLength={2000}
              value={note}
              onChange={(event) => setNote(event.target.value)}
            />
            <div className="flex flex-wrap gap-2">
              <Button
                variant="principal"
                disabled={revisar.isPending}
                onClick={() => revisar.mutate({ decisao: 'validado', observacao: note })}
              >
                <Check aria-hidden className="size-4" /> Conferi, está certo
              </Button>
              {registro.campos.length > 0 && <Button onClick={() => setCorrecting(true)}>Corrigir um valor</Button>}
              <Button
                variant="perigo"
                disabled={revisar.isPending}
                onClick={() => revisar.mutate({ decisao: 'rejeitado', observacao: note })}
              >
                <X aria-hidden className="size-4" /> Está errado
              </Button>
            </div>
          </>
        )}
      </div>
    </Panel>
  );
}

const SELECT = 'min-h-10 w-full rounded-md border border-borda bg-painel px-3 py-2';

function CorrectionForm({ registro, onClose }: { registro: RegistroDetalhe; onClose: () => void }) {
  // Começa pelo campo da primeira divergência, quando ele pode ser corrigido.
  const [first] = [...suspectFields(registro), ...registro.campos];
  const [field, setField] = useState<Campo | undefined>(first);
  const [text, setText] = useState(asText(first));
  const [reason, setReason] = useState('');
  const corrigir = useCorrigir(registro.chave);
  if (!field) return null;

  const select = (campo: string) => {
    const next = registro.campos.find((item) => item.campo === campo);
    setField(next);
    setText(asText(next));
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    corrigir.mutate({ campo: field.campo, valor: parse(field, text), motivo: reason }, { onSuccess: onClose });
  };

  return (
    <form onSubmit={submit} className="space-y-4">
      {corrigir.error && <ErrorMessage error={corrigir.error} />}
      <label className="block space-y-1.5 text-sm font-medium">
        Campo
        <select className={SELECT} value={field.campo} onChange={(event) => select(event.target.value)}>
          {registro.campos.map(({ campo }) => (
            <option key={campo} value={campo}>
              {fieldLabel(campo)}
            </option>
          ))}
        </select>
      </label>
      {typeof field.valor === 'boolean' ? (
        <label className="block space-y-1.5 text-sm font-medium">
          Valor certo
          <select className={SELECT} value={text} onChange={(event) => setText(event.target.value)}>
            <option value="true">sim</option>
            <option value="false">não</option>
          </select>
        </label>
      ) : (
        <Field
          label="Valor certo"
          type={typeof field.valor === 'number' ? 'number' : 'text'}
          required={typeof field.valor === 'number'}
          value={text}
          onChange={(event) => setText(event.target.value)}
        />
      )}
      <Field
        label="Motivo (opcional)"
        maxLength={2000}
        value={reason}
        onChange={(event) => setReason(event.target.value)}
      />
      <div className="flex flex-wrap gap-2">
        <Button type="submit" variant="principal" disabled={corrigir.isPending || text === asText(field)}>
          Salvar correção
        </Button>
        <Button onClick={onClose}>Cancelar</Button>
      </div>
    </form>
  );
}

/** Campos apontados pela divergência. "atributos.Força" cobre valor, modificador e salvaguarda. */
function suspectFields({ campos, pendencias }: RegistroDetalhe) {
  return pendencias.flatMap(({ campo, valor_lido }) => {
    const path = campo.replaceAll('.', '/');
    const inside = campos.filter((item) => item.campo === path || item.campo.startsWith(`${path}/`));
    const same = inside.filter(({ valor }) => typeof valor === 'number' && valor === Number(valor_lido));
    return [...same, ...inside];
  });
}

const asText = (field?: Campo) => (field?.valor == null ? '' : String(field.valor));

/** Um campo vazio volta como nulo. O servidor recusa se o campo for obrigatório. */
function parse(field: Campo, text: string): Campo['valor'] {
  if (typeof field.valor === 'boolean') return text === 'true';
  if (typeof field.valor === 'number') return Number(text);
  return text.trim() === '' ? null : text.trim();
}
