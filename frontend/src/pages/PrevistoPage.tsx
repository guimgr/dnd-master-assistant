import { PageHeader, Panel } from '@/components/ui';
import type { NavItem } from '@/navegacao';

export function PrevistoPage({ item }: { item: NavItem }) {
  return (
    <>
      <PageHeader title={item.label} />
      <Panel>
        <p>{item.planned?.summary}</p>
        <p className="mt-3 text-suave">Ainda não disponível. Previsto para a Fase {item.planned?.phase}.</p>
      </Panel>
    </>
  );
}
