import { Copy, Send, Settings, Square, Trash2 } from 'lucide-react';
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react';
import { Link } from 'react-router-dom';

import { Button, Dialog, PageHeader, Panel, Select } from '@/components/ui';
import { Citation } from '@/features/biblioteca/partes';
import { useConsulta } from '@/features/biblioteca/Consulta';
import { useCampanhas } from '@/features/campanhas/queries';
import type { Fonte } from '@/types';
import { ConfiguracaoIA } from './ConfiguracaoIA';
import { useConversa, type Troca } from './conversa';
import { useEstadoIA } from './queries';

const EXEMPLOS = [
  'Como agarrar um inimigo?',
  'Meia cobertura dá quanto de CA?',
  'Quantas horas dura um descanso longo?',
];

export function AssistentePage() {
  const { trocas, respondendo, perguntar, parar, limpar } = useConversa();
  const { data: estado } = useEstadoIA();
  const campanhas = useCampanhas();
  const [texto, setTexto] = useState('');
  const [livro, setLivro] = useState('');
  const [campanha, setCampanha] = useState('');
  const [configurando, setConfigurando] = useState(false);
  const fim = useRef<HTMLDivElement>(null);
  const quantas = trocas.length;
  useEffect(() => {
    if (quantas) fim.current?.scrollIntoView?.({ block: 'end' });
  }, [quantas]);

  const enviar = (pergunta: string) => {
    if (pergunta.trim().length < 2 || respondendo) return;
    setTexto('');
    void perguntar({
      pergunta: pergunta.trim(),
      livro: livro === 'phb' || livro === 'dmg' || livro === 'mm' ? livro : null,
      campanha_id: campanha || null,
    });
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    enviar(texto);
  };

  return (
    <>
      <PageHeader title="Assistente de regras">
        {trocas.length > 0 && (
          <Button disabled={respondendo} onClick={limpar}>
            <Trash2 aria-hidden className="size-4" /> Limpar conversa
          </Button>
        )}
        <Button onClick={() => setConfigurando(true)}>
          <Settings aria-hidden className="size-4" /> Modelo
        </Button>
      </PageHeader>
      <div className="space-y-6">
        {estado && !estado.pronto && (
          <Panel>
            <p>
              A IA ainda não está pronta neste computador. Você já pode perguntar: os trechos dos livros aparecem do mesmo
              jeito.
            </p>
            <Button className="mt-3" variant="principal" onClick={() => setConfigurando(true)}>
              Preparar a IA
            </Button>
          </Panel>
        )}
        {trocas.length === 0 && (
          <section className="space-y-3">
            <p className="text-suave">Pergunte como você falaria na mesa. A resposta mostra o livro e a página.</p>
            <div className="flex flex-wrap gap-2">
              {EXEMPLOS.map((exemplo) => (
                <Button key={exemplo} onClick={() => enviar(exemplo)}>
                  {exemplo}
                </Button>
              ))}
            </div>
          </section>
        )}
        <ol className="space-y-6">
          {trocas.map((troca, index) => (
            <li key={troca.id}>
              <Resposta troca={troca} escrevendo={respondendo && index === trocas.length - 1} />
            </li>
          ))}
        </ol>
        <form onSubmit={submit} className="space-y-3 rounded-lg border border-borda bg-painel p-4">
          <div className="flex gap-2">
            <input
              aria-label="Sua pergunta"
              placeholder="Exemplo: quem está caído ataca com desvantagem?"
              maxLength={500}
              value={texto}
              onChange={(event) => setTexto(event.target.value)}
              className="min-h-10 min-w-0 flex-1 rounded-md border border-borda bg-painel px-3 py-2"
            />
            {respondendo ? (
              <Button onClick={parar}>
                <Square aria-hidden className="size-4" /> Parar
              </Button>
            ) : (
              <Button type="submit" variant="principal">
                <Send aria-hidden className="size-4" /> Perguntar
              </Button>
            )}
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <Select label="Livro" value={livro} onChange={(event) => setLivro(event.target.value)}>
              <option value="">Todos</option>
              <option value="phb">Livro do Jogador</option>
              <option value="dmg">Livro do Mestre</option>
              <option value="mm">Livro dos Monstros</option>
            </Select>
            <Select label="Regras da casa" value={campanha} onChange={(event) => setCampanha(event.target.value)}>
              <option value="">Não usar</option>
              {campanhas.data?.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.nome}
                </option>
              ))}
            </Select>
          </div>
        </form>
        <div ref={fim} />
      </div>
      <Dialog title="Modelo de IA" open={configurando} onClose={() => setConfigurando(false)}>
        <ConfiguracaoIA />
        <div className="mt-5 flex justify-end">
          <Button onClick={() => setConfigurando(false)}>Fechar</Button>
        </div>
      </Dialog>
    </>
  );
}

function Resposta({ troca, escrevendo }: { troca: Troca; escrevendo: boolean }) {
  const { fim, fontes, erro } = troca;
  const citadas = fim?.situacao === 'respondida' ? (fim.citadas ?? []) : [];
  const usadas = fontes.filter((fonte) => citadas.includes(fonte.numero));
  // Sem citação, ou sem IA, todos os trechos ficam à vista.
  const principais = usadas.length ? usadas : fontes;
  const outras = usadas.length ? fontes.filter((fonte) => !citadas.includes(fonte.numero)) : [];
  return (
    <article className="space-y-3">
      <h2 className="text-lg break-words">{troca.pergunta}</h2>
      {escrevendo && !troca.texto && !fim && (
        <p role="status" className="text-suave">
          {fontes.length ? 'Lendo os trechos dos livros…' : 'Procurando nos livros…'}
        </p>
      )}
      {troca.texto && (
        <div className="rounded-lg border border-borda bg-painel p-4">
          <p className="whitespace-pre-wrap break-words" aria-live={escrevendo ? 'off' : 'polite'}>
            <ComCitacoes texto={troca.texto} troca={troca.id} />
          </p>
          {fim?.situacao === 'respondida' && (
            <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
              <span className="rounded border border-dashed border-suave px-1.5 py-0.5 text-xs text-suave">
                Escrito por IA ({fim.modelo}). O texto do livro está abaixo.
              </span>
              <Button className="px-3" onClick={() => void navigator.clipboard.writeText(comPaginas(troca))}>
                <Copy aria-hidden className="size-4" /> Copiar
              </Button>
            </div>
          )}
        </div>
      )}
      {fim?.avisos?.map((aviso) => (
        <p key={aviso} role="note" className="rounded-md border border-perigo p-3 text-sm">
          {aviso}
        </p>
      ))}
      {fim?.situacao === 'nao_encontrada' && (
        <p className="rounded-lg border border-borda bg-painel p-4">
          Não encontrei a resposta nos livros importados.{fontes.length > 0 && ' O mais próximo está abaixo.'}
        </p>
      )}
      {erro && (
        <p role="alert" className="rounded-md border border-perigo p-3 text-perigo">
          {erro}
        </p>
      )}
      {fontes.length > 0 && !escrevendo && (
        <div className="space-y-2">
          <ul className="space-y-2">
            {principais.map((fonte, index) => (
              <Trecho key={fonte.numero} fonte={fonte} troca={troca.id} aberto={!usadas.length && index === 0} />
            ))}
          </ul>
          {outras.length > 0 && (
            <details>
              <summary className="cursor-pointer py-1 text-sm text-suave">Outros trechos consultados ({outras.length})</summary>
              <ul className="mt-2 space-y-2">
                {outras.map((fonte) => (
                  <Trecho key={fonte.numero} fonte={fonte} troca={troca.id} aberto={false} />
                ))}
              </ul>
            </details>
          )}
        </div>
      )}
    </article>
  );
}

const CITACAO = /(\[\d+\])/;
const idDoTrecho = (troca: string, numero: number | string) => `trecho-${troca}-${numero}`;

/** Troca "[1]" por um botão que abre o trecho citado. */
function ComCitacoes({ texto, troca }: { texto: string; troca: string }): ReactNode {
  return texto.replaceAll('**', '').split(CITACAO).map((parte, index) => {
    if (index % 2 === 0) return parte;
    const numero = parte.slice(1, -1);
    return (
      <button
        key={index}
        type="button"
        aria-label={`Ver o trecho ${numero}`}
        className="mx-0.5 rounded border border-destaque px-1 text-xs text-destaque"
        onClick={() => {
          const trecho = document.getElementById(idDoTrecho(troca, numero));
          if (trecho instanceof HTMLDetailsElement) {
            trecho.open = true;
            trecho.scrollIntoView?.({ block: 'nearest' });
          }
        }}
      >
        {numero}
      </button>
    );
  });
}

function Trecho({ fonte, troca, aberto }: { fonte: Fonte; troca: string; aberto: boolean }) {
  const { abrir } = useConsulta();
  const link = 'text-sm text-destaque underline';
  return (
    <li>
      <details id={idDoTrecho(troca, fonte.numero)} open={aberto} className="rounded-md border border-borda bg-painel p-3">
        <summary className="cursor-pointer">
          <span className="mr-2 text-sm text-destaque">{fonte.numero}</span>
          <strong className="mr-2 break-words">{fonte.titulo}</strong>
          {fonte.referencia ? (
            <Citation referencia={fonte.referencia} />
          ) : (
            <span className="text-sm text-suave">Regra da casa · {fonte.caminho}</span>
          )}
        </summary>
        <p className="mt-3 text-sm break-words whitespace-pre-wrap">{fonte.texto}</p>
        <p className="mt-3">
          {fonte.tipo === 'registro' && (
            <button type="button" className={link} onClick={() => abrir(fonte.referencia_id)}>
              Ler o texto completo
            </button>
          )}
          {fonte.tipo === 'secao' && (
            <Link className={link} to={`/regras/secoes/${fonte.referencia_id}`}>
              Ler a seção completa
            </Link>
          )}
          {fonte.tipo === 'regra' && (
            <Link className={link} to={`/mundo/${fonte.referencia_id}`}>
              Abrir a regra da casa
            </Link>
          )}
        </p>
      </details>
    </li>
  );
}

/** Texto para colar em outro lugar, com o livro e a página no lugar do número do trecho. */
export function comPaginas({ texto, fontes }: Pick<Troca, 'texto' | 'fontes'>) {
  return texto.replaceAll('**', '').replace(/\[(\d+)\]/g, (citacao, numero) => {
    const fonte = fontes.find((item) => item.numero === Number(numero));
    if (!fonte) return citacao;
    return fonte.referencia
      ? `(${fonte.referencia.livro_titulo}, p. ${fonte.referencia.pagina})`
      : `(regra da casa: ${fonte.titulo})`;
  });
}
