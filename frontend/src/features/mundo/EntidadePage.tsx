import { BookOpen, Eye } from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';

import { Salvamento } from '@/components/Salvamento';
import { Button, ConfirmDialog, ErrorMessage, Field, Loading, PageHeader, Panel, Select } from '@/components/ui';
import { useConsulta } from '@/features/biblioteca/Consulta';
import { useAutosave } from '@/hooks/useAutosave';
import type { Campo, EntidadeDetalhe, EntidadeEditar } from '@/types';
import { useCampos, useEditarEntidade, useEntidade, useExcluirEntidade, useRestaurarEntidade } from './queries';
import { Conversar } from './Conversar';
import { Lealdade } from './Lealdade';
import { Relacoes } from './Relacoes';
import { Renome } from './Renome';
import { TIPOS } from './rotulos';

export function EntidadePage() {
  const { id = '' } = useParams();
  const { data, error, isPending, refetch } = useEntidade(id);
  const campos = useCampos();
  if (isPending || campos.isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  if (campos.error) return <ErrorMessage error={campos.error} onRetry={campos.refetch} />;
  if (data.excluido_em) return <NaLixeira entidade={data} />;
  return <Editor key={id} entidade={data} campos={campos.data[data.tipo]} />;
}

function NaLixeira({ entidade }: { entidade: EntidadeDetalhe }) {
  const restaurar = useRestaurarEntidade();
  return (
    <>
      <PageHeader title={entidade.nome} />
      <Panel>
        <p className="mb-4">Isto está na lixeira.</p>
        {restaurar.error && <ErrorMessage error={restaurar.error} />}
        <Button disabled={restaurar.isPending} onClick={() => restaurar.mutate(entidade.id)}>
          Restaurar
        </Button>
      </Panel>
    </>
  );
}

// Na fila de gravação, cada campo do tipo entra como "dados.<chave>", para um não apagar o outro.
type Mudancas = Record<string, string>;
const PREFIXO = 'dados.';

export function separar(mudancas: Mudancas): EntidadeEditar {
  const campos = Object.entries(mudancas);
  const dados = campos.filter(([key]) => key.startsWith(PREFIXO)).map(([key, value]) => [key.slice(PREFIXO.length), value]);
  const base = campos.filter(([key]) => !key.startsWith(PREFIXO));
  return { ...Object.fromEntries(base), ...(dados.length ? { dados: Object.fromEntries(dados) } : {}) };
}

function Editor({ entidade, campos }: { entidade: EntidadeDetalhe; campos: Campo[] }) {
  const [form, setForm] = useState<Mudancas>(() => ({
    nome: entidade.nome,
    resumo: entidade.resumo,
    notas_mestre: entidade.notas_mestre,
    visibilidade: entidade.visibilidade,
    ...Object.fromEntries(campos.map(({ chave }) => [PREFIXO + chave, entidade.dados[chave] ?? ''])),
  }));
  const [excluindo, setExcluindo] = useState(false);
  const editar = useEditarEntidade(entidade.id);
  const { status, change, discard, flush } = useAutosave<Mudancas>((mudancas) => editar(separar(mudancas as Mudancas)));
  const excluir = useExcluirEntidade();
  const navigate = useNavigate();
  const { abrir } = useConsulta();
  const nome = form.nome!.trim();

  const mudar = (field: string, value: string) => {
    setForm((current) => ({ ...current, [field]: value }));
    if (field === 'nome' && !value.trim()) discard('nome');
    else change({ [field]: value });
  };
  const bind = (field: string) => ({
    value: form[field] ?? '',
    onChange: (event: { target: { value: string } }) => mudar(field, event.target.value),
  });
  const campo = ({ chave, rotulo, linhas, opcoes }: Campo) =>
    opcoes.length ? (
      <Select key={chave} label={rotulo} {...bind(PREFIXO + chave)}>
        <option value="">Não definida</option>
        {opcoes.map((opcao) => (
          <option key={opcao}>{opcao}</option>
        ))}
      </Select>
    ) : (
      <Field key={chave} label={rotulo} multiline={linhas > 1 ? linhas : undefined} maxLength={100_000} {...bind(PREFIXO + chave)} />
    );
  const grade = (lista: Campo[]) => (
    <>
      <div className="grid gap-4 sm:grid-cols-2 empty:hidden">{lista.filter(({ linhas }) => linhas === 1).map(campo)}</div>
      {lista.filter(({ linhas }) => linhas > 1).map(campo)}
    </>
  );
  const formulario = campos.filter(({ oculto }) => !oculto);
  const visivel = form.visibilidade === 'grupo';

  const remover = async () => {
    await flush();
    excluir.mutate(entidade.id, { onSuccess: () => navigate(`/campanhas/${entidade.campanha_id}?aba=mundo`) });
  };

  return (
    <>
      <p className="mb-2 text-sm text-suave">
        <Link to={`/campanhas/${entidade.campanha_id}?aba=mundo`} className="underline">
          {entidade.campanha}
        </Link>{' '}
        · {TIPOS[entidade.tipo].um}
      </p>
      <PageHeader title={nome || entidade.nome}>
        <Button variant="perigo" onClick={() => setExcluindo(true)}>
          Excluir
        </Button>
      </PageHeader>
      <Salvamento status={status} onRetry={flush} />
      {entidade.dados.registro && (
        <Button className="mb-4" onClick={() => abrir(entidade.dados.registro!)}>
          <BookOpen aria-hidden className="size-4" /> Ler o que o livro diz
        </Button>
      )}
      <div className="space-y-6">
        <Panel title="O que os jogadores podem saber">
          <div className="space-y-4">
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                className="size-4 accent-destaque"
                checked={visivel}
                onChange={(event) => mudar('visibilidade', event.target.checked ? 'grupo' : 'mestre')}
              />
              <Eye aria-hidden className="size-4" /> Mostrar aos jogadores
            </label>
            <p className="text-sm text-suave">
              {visivel
                ? 'O nome e os campos deste quadro aparecem na visão dos jogadores.'
                : 'Nada daqui aparece para os jogadores por enquanto.'}
            </p>
            <Field
              label="Nome"
              maxLength={120}
              error={nome ? undefined : 'O nome não pode ficar vazio. O anterior foi mantido.'}
              {...bind('nome')}
            />
            <Field label="Resumo" multiline={3} maxLength={100_000} {...bind('resumo')} />
            {grade(formulario.filter(({ publico }) => publico))}
          </div>
        </Panel>
        <Panel title="Só para o mestre">
          <div className="space-y-4">
            {grade(formulario.filter(({ publico }) => !publico))}
            <Field label="Notas do mestre" multiline={4} maxLength={100_000} {...bind('notas_mestre')} />
          </div>
        </Panel>
        {entidade.tipo === 'pnj' && (
          <Conversar
            id={entidade.id}
            nome={nome || entidade.nome}
            antes={flush}
            onGuardar={(conversa) =>
              mudar(PREFIXO + 'historico', [form[PREFIXO + 'historico']?.trim(), conversa].filter(Boolean).join('\n\n'))
            }
          />
        )}
        {entidade.tipo === 'pnj' && <Lealdade entidade={entidade} />}
        {entidade.tipo === 'faccao' && <Renome entidade={entidade} />}
        <Relacoes entidade={entidade} />
      </div>
      <ConfirmDialog
        title="Mover para a lixeira?"
        confirmLabel="Mover para a lixeira"
        open={excluindo}
        pending={excluir.isPending}
        error={excluir.error}
        onConfirm={remover}
        onClose={() => setExcluindo(false)}
      >
        <p>Você poderá restaurar “{entidade.nome}” depois, com as relações.</p>
      </ConfirmDialog>
    </>
  );
}
