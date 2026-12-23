import { Download, ExternalLink } from 'lucide-react';

import { Button, ErrorMessage, Loading, Select } from '@/components/ui';
import { api } from '@/services/api';
import type { EstadoIA, PerfilIA } from '@/types';
import { useBaixar, useEstadoIA, useMudarIA } from './queries';

const gb = (valor: number) => `${valor.toLocaleString('pt-BR')} GB`;

/** Escolha do modelo, da instalação do Ollama ao download. */
export function ConfiguracaoIA() {
  const { data, error, isPending, refetch, isFetching } = useEstadoIA();
  const configurar = useMudarIA(api.assistente.configurar);
  const liberar = useMudarIA(api.assistente.liberar);
  const { andamento, erro, baixar, parar } = useBaixar();
  if (isPending) return <Loading />;
  if (error) return <ErrorMessage error={error} onRetry={refetch} />;
  const atual = data.perfis.find((perfil) => perfil.id === data.perfil)!;
  const problema = configurar.error ?? liberar.error ?? erro;

  return (
    <div className="space-y-5">
      <p className="text-suave">
        A IA roda neste computador, pelo Ollama. As perguntas e os textos dos livros não saem daqui. <Computador estado={data} />
      </p>
      {problema && <ErrorMessage error={problema} />}
      {!data.ollama && data.perfil !== 'livros' && (
        <div className="space-y-3 rounded-md border border-borda p-4">
          <p>O Ollama não está aberto. Instale o programa, abra e verifique de novo.</p>
          <div className="flex flex-wrap items-center gap-3">
            <a
              href="https://ollama.com/download"
              target="_blank"
              rel="noreferrer"
              className="inline-flex min-h-10 items-center gap-2 text-destaque underline"
            >
              Baixar o Ollama <ExternalLink aria-hidden className="size-4" />
            </a>
            <Button disabled={isFetching} onClick={() => refetch()}>
              Verificar de novo
            </Button>
          </div>
        </div>
      )}
      <fieldset className="space-y-2">
        <legend className="mb-2 text-sm font-medium">Quanto exigir do computador</legend>
        {data.perfis.map((perfil) => (
          <Perfil
            key={perfil.id}
            perfil={perfil}
            marcado={perfil.id === data.perfil}
            recomendado={perfil.id === data.recomendado}
            ocupado={configurar.isPending || andamento !== null}
            onEscolher={() => configurar.mutate({ perfil: perfil.id })}
          />
        ))}
      </fieldset>
      {andamento && <Andamento {...andamento} onParar={parar} />}
      {!andamento && data.ollama && data.modelo && !data.pronto && (
        <Button variant="principal" onClick={() => baixar(data.modelo!)}>
          <Download aria-hidden className="size-4" /> Baixar o modelo ({gb(atual.download_gb)})
        </Button>
      )}
      {data.ollama && data.perfil !== 'livros' && data.modelos_instalados.length > 0 && (
        <Select
          label="Modelo"
          hint="Para quem já tem outro modelo no Ollama e quer usar no lugar do sugerido."
          value={data.configuracao.modelo ?? ''}
          disabled={configurar.isPending}
          onChange={(event) => configurar.mutate({ perfil: data.perfil, modelo: event.target.value || null })}
        >
          <option value="">O do perfil ({atual.modelo})</option>
          {data.modelos_instalados
            .filter((nome) => nome !== atual.modelo)
            .map((nome) => (
              <option key={nome}>{nome}</option>
            ))}
        </Select>
      )}
      {data.ollama && data.modelo && data.pronto && (
        <div className="flex flex-wrap items-center gap-3">
          <Button disabled={liberar.isPending} onClick={() => liberar.mutate()}>
            Liberar a memória agora
          </Button>
          <p className="text-sm text-suave">
            {liberar.isSuccess ? 'Memória liberada.' : 'O modelo sai da memória sozinho depois de 5 minutos sem uso.'}
          </p>
        </div>
      )}
    </div>
  );
}

function Computador({ estado: { computador } }: { estado: EstadoIA }) {
  const video = computador.video_gb > 0 ? ` e ${computador.placa || 'placa de vídeo'} de ${gb(computador.video_gb)}` : '';
  return (
    <>
      Encontrei {gb(computador.memoria_gb)} de memória{video}.
    </>
  );
}

function Perfil({
  perfil,
  marcado,
  recomendado,
  ocupado,
  onEscolher,
}: {
  perfil: PerfilIA;
  marcado: boolean;
  recomendado: boolean;
  ocupado: boolean;
  onEscolher: () => void;
}) {
  return (
    <label className={`flex gap-3 rounded-md border p-3 ${marcado ? 'border-destaque' : 'border-borda'}`}>
      <input
        type="radio"
        name="perfil-ia"
        className="mt-1 size-4 shrink-0 accent-destaque"
        checked={marcado}
        disabled={ocupado}
        onChange={onEscolher}
      />
      <span className="min-w-0">
        <span className="font-medium">{perfil.nome}</span>
        {recomendado && <span className="text-sm text-destaque"> · sugerido para este computador</span>}
        <span className="block text-sm text-suave">
          {perfil.descricao}
          {perfil.modelo && ` ${perfil.instalado ? 'Já baixado' : `Baixa ${gb(perfil.download_gb)}`}.`}
        </span>
      </span>
    </label>
  );
}

function Andamento({ baixado, total, onParar }: { baixado: number; total: number; onParar: () => void }) {
  const parte = total ? Math.floor((100 * baixado) / total) : 0;
  return (
    <div className="flex flex-wrap items-center gap-3">
      <progress aria-label="Download do modelo" className="h-3 min-w-40 flex-1 accent-destaque" max={100} value={parte} />
      <p className="text-sm">{total ? `${parte}%` : 'Começando…'}</p>
      <Button onClick={onParar}>Pausar</Button>
      <p className="w-full text-sm text-suave">Fique nesta página até terminar. Se sair, o download continua de onde parou.</p>
    </div>
  );
}
