import { Link } from 'react-router-dom';

import { PageHeader, Panel } from '@/components/ui';
import { RichText } from '@/features/biblioteca/Blocos';
import { MANUAL } from './textoDoManual';

export function ManualPage() {
  return (
    <>
      <PageHeader title="Manual" />
      <nav aria-label="Assuntos do manual" className="mb-6">
        <ul className="flex flex-wrap gap-x-4 gap-y-2">
          {MANUAL.map(({ id, titulo }) => (
            <li key={id}>
              <a href={`#${id}`} className="text-destaque underline">
                {titulo}
              </a>
            </li>
          ))}
        </ul>
      </nav>
      <div className="space-y-6">
        {MANUAL.map(({ id, titulo, resumo, abrir, passos }) => (
          <div key={id} id={id} className="scroll-mt-4">
            <Panel title={titulo}>
              <p className="mb-3 text-suave">{resumo}</p>
              <ol className="list-decimal space-y-2 pl-5">
                {passos.map((passo) => (
                  <li key={passo}>
                    <RichText text={passo} />
                  </li>
                ))}
              </ol>
              {abrir && (
                <p className="mt-4">
                  <Link to={abrir.path} className="text-destaque underline">
                    Abrir {abrir.rotulo}
                  </Link>
                </p>
              )}
            </Panel>
          </div>
        ))}
      </div>
    </>
  );
}
