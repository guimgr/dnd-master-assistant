import { Button, ErrorMessage } from '@/components/ui';
import { useEscrita, useIAPronta } from '@/features/assistente/escrita';
import { api } from '@/services/api';

/** Escreve a recapitulação a partir das anotações. Quem aceita é a pessoa. */
export function ResumoIA({ anotacoes, onUsar }: { anotacoes: string; onUsar: (resumo: string) => void }) {
  const pronta = useIAPronta();
  const { texto, avisos, escrevendo, erro, escrever, limpar, parar } = useEscrita();
  if (!pronta) return null;
  return (
    <div className="space-y-3">
      {escrevendo ? (
        <Button onClick={parar}>Parar</Button>
      ) : (
        <Button disabled={!anotacoes} onClick={() => escrever((signal) => api.assistente.resumir(anotacoes, signal))}>
          {texto ? 'Escrever de novo com IA' : 'Escrever com IA'}
        </Button>
      )}
      {erro && <ErrorMessage error={erro} />}
      {(texto || escrevendo) && (
        <section aria-label="Sugestão de resumo" className="space-y-3 rounded-md border border-dashed border-suave p-4">
          <p className="text-sm text-suave">
            Sugestão da IA, feita só com as anotações. Ela pode errar um detalhe: compare antes de usar.
          </p>
          <p role={escrevendo ? 'status' : undefined} className="break-words whitespace-pre-line">
            {texto || 'Lendo as anotações…'}
          </p>
          {avisos.map((aviso) => (
            <p key={aviso} role="note" className="rounded-md border border-perigo p-3 text-sm">
              {aviso}
            </p>
          ))}
          {texto && !escrevendo && (
            <div className="flex flex-wrap gap-2">
              <Button
                variant="principal"
                onClick={() => {
                  onUsar(texto);
                  limpar();
                }}
              >
                Pôr no resumo
              </Button>
              <Button onClick={limpar}>Descartar</Button>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
