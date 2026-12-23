import { Pagina } from '@/features/personagens/partes';
import { formatNumber } from '@/services/formato';
import type { Dificuldade } from '@/types';

/** Provisão de XP. Livro do Mestre, p. 114-115. */
export function Provisao({ dificuldade }: { dificuldade: Dificuldade }) {
  const { baixa, moderada, alta, xp, classificacao, alertas, ref } = dificuldade;
  if (!alta) return <p className="text-suave">Adicione os personagens do grupo para ver a provisão de XP.</p>;
  return (
    <div className="space-y-3">
      <dl className="grid grid-cols-3 gap-2 text-center">
        {(
          [
            ['Baixa', baixa],
            ['Moderada', moderada],
            ['Alta', alta],
          ] as const
        ).map(([nome, valor]) => (
          <div
            key={nome}
            className={`rounded-md border p-2 ${classificacao === nome ? 'border-destaque bg-destaque/10' : 'border-borda'}`}
          >
            <dt className="text-sm text-suave">{nome}</dt>
            <dd className="font-semibold">{formatNumber(valor)} XP</dd>
          </div>
        ))}
      </dl>
      {classificacao && (
        <p>
          As criaturas somam <strong>{formatNumber(xp)} XP</strong>:{' '}
          {classificacao === 'Acima da alta'
            ? 'passa da provisão de dificuldade alta.'
            : `cabe na dificuldade ${classificacao.toLowerCase()}.`}{' '}
          <Pagina referencia={ref} />
        </p>
      )}
      {alertas.map((alerta) => (
        <p key={alerta} className="text-sm text-perigo">
          {alerta}
        </p>
      ))}
    </div>
  );
}
