import { useState, type FormEvent } from 'react';

import { Button, ErrorMessage, Field, Panel } from '@/components/ui';
import { FaltaModelo, useEscrita, useIAPronta } from '@/features/assistente/escrita';
import { api } from '@/services/api';

interface Fala {
  quem: 'grupo' | 'pnj';
  texto: string;
}

// O servidor aceita até 8 falas de contexto.
const CONTEXTO = 8;

/** A IA fala pelo PNJ. Só vai para o histórico o que a pessoa guardar. */
export function Conversar({
  id,
  nome,
  antes,
  onGuardar,
}: {
  id: string;
  nome: string;
  antes: () => Promise<unknown>;
  onGuardar: (conversa: string) => void;
}) {
  const pronta = useIAPronta();
  const { texto, escrevendo, erro, escrever, limpar, parar } = useEscrita();
  const [conversa, setConversa] = useState<Fala[]>([]);
  const [fala, setFala] = useState('');
  const [segredos, setSegredos] = useState(false);

  const enviar = async (event: FormEvent) => {
    event.preventDefault();
    const dita = fala.trim();
    if (!dita || escrevendo) return;
    const anterior = conversa;
    setConversa([...anterior, { quem: 'grupo', texto: dita }]);
    setFala('');
    // Grava o que ainda está na fila, para o PNJ responder com a ficha atual.
    await antes();
    const resposta = await escrever((signal) =>
      api.assistente.falar({ pnj_id: id, fala: dita, conversa: anterior.slice(-CONTEXTO), segredos }, signal),
    );
    limpar();
    if (resposta) {
      setConversa([...anterior, { quem: 'grupo', texto: dita }, { quem: 'pnj', texto: resposta }]);
    } else {
      setConversa(anterior);
      setFala(dita);
    }
  };
  const linhas = conversa.map(({ quem, texto: dito }) => `${quem === 'grupo' ? 'Grupo' : nome}: ${dito}`);

  return (
    <Panel title="Conversar com a IA">
      {pronta === false && <FaltaModelo />}
      {pronta && (
        <div className="space-y-4">
          <p className="text-sm text-suave">
            A IA responde como {nome}, só com o que está nesta página e o que os jogadores já podem ver. As notas do
            mestre nunca são usadas. Leia antes de dizer à mesa.
          </p>
          {conversa.length > 0 && (
            <ul aria-label="Conversa" className="space-y-2">
              {conversa.map((item, index) => (
                <li key={index} className="break-words whitespace-pre-line">
                  <strong>{item.quem === 'grupo' ? 'Grupo' : nome}:</strong> {item.texto}
                </li>
              ))}
              {escrevendo && (
                <li role="status" className="break-words whitespace-pre-line">
                  <strong>{nome}:</strong> {texto || '…'}
                </li>
              )}
            </ul>
          )}
          {erro && <ErrorMessage error={erro} />}
          <form onSubmit={enviar} className="flex flex-wrap items-end gap-2">
            <div className="min-w-0 flex-1 basis-60">
              <Field
                label="O que o grupo diz"
                placeholder="Exemplo: você viu alguém passar por aqui?"
                maxLength={500}
                value={fala}
                onChange={(event) => setFala(event.target.value)}
              />
            </div>
            {escrevendo ? (
              <Button onClick={parar}>Parar</Button>
            ) : (
              <Button type="submit" variant="principal" disabled={!fala.trim()}>
                Falar
              </Button>
            )}
          </form>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              className="size-4 accent-destaque"
              checked={segredos}
              onChange={(event) => setSegredos(event.target.checked)}
            />
            Pode usar o segredo e as relações que só o mestre vê
          </label>
          {conversa.length > 0 && !escrevendo && (
            <div className="flex flex-wrap gap-2">
              <Button
                onClick={() => {
                  onGuardar(linhas.join('\n'));
                  setConversa([]);
                }}
              >
                Guardar no histórico
              </Button>
              <Button onClick={() => setConversa([])}>Limpar</Button>
            </div>
          )}
        </div>
      )}
    </Panel>
  );
}
