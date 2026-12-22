import { Dices } from 'lucide-react';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { Button, ErrorMessage, NumberInput } from '@/components/ui';
import { formatSigned } from '@/services/formato';
import { useFicha } from './contexto';
import { etapaDaPendencia } from './CriarPage';
import { rolar } from './dados';

/** Livro do Jogador, p. 42. O valor fixo é a metade do Dado de Vida mais 1. */
export function SubirNivel({ onClose }: { onClose: () => void }) {
  const { personagem, alterarEEsperar, gravando } = useFicha();
  const { ficha, calculo } = personagem;
  const navigate = useNavigate();
  const lados = calculo.dado_vida ?? 0;
  const fixo = lados / 2 + 1;
  const [dado, setDado] = useState<number | null>(null);
  const [erro, setErro] = useState<Error | null>(null);
  const novo = ficha.nivel! + 1;
  const constituicao = calculo.atributos.find(({ nome }) => nome === 'Constituição')?.modificador ?? 0;

  const subir = async () => {
    const { [String(novo)]: _, ...rolados } = ficha.pv_rolados ?? {};
    const antes = new Set(calculo.pendencias.map(({ texto }) => texto));
    try {
      const { calculo: depois } = await alterarEEsperar({
        acao: 'editar',
        ficha: { nivel: novo, pv_rolados: dado === null ? rolados : { ...rolados, [novo]: dado } },
      });
      onClose();
      const pendencia = depois.pendencias.find(({ texto }) => !antes.has(texto));
      if (pendencia) navigate(`/personagens/${personagem.id}/criar?etapa=${etapaDaPendencia(pendencia.etapa)}`);
    } catch (error) {
      setErro(error as Error);
    }
  };

  return (
    <div className="space-y-4">
      <p>
        {calculo.classe} passa do nível {ficha.nivel} para o {novo}. Como somar os Pontos de Vida?
      </p>
      <div className="grid gap-2 sm:grid-cols-2">
        <Button variant={dado === null ? 'principal' : 'secundario'} aria-pressed={dado === null} onClick={() => setDado(null)}>
          Valor fixo: {fixo}
        </Button>
        <Button variant={dado === null ? 'secundario' : 'principal'} aria-pressed={dado !== null} onClick={() => setDado(rolar(lados))}>
          <Dices aria-hidden className="size-4" /> Jogar d{lados}
        </Button>
      </div>
      {dado !== null && (
        <label className="flex items-center gap-2 text-sm">
          Resultado
          <NumberInput className="w-16" min={1} max={lados} value={dado} onCommit={setDado} />
          <span className="text-suave">Troque se jogou na mesa.</span>
        </label>
      )}
      <p className="text-sm text-suave">Com a Constituição ({formatSigned(constituicao)}), cada nível soma pelo menos 1.</p>
      {erro && <ErrorMessage error={erro} />}
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancelar</Button>
        <Button variant="principal" disabled={gravando} onClick={subir}>
          Subir para o nível {novo}
        </Button>
      </div>
    </div>
  );
}
