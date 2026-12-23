import { useSearchParams } from 'react-router-dom';

import { Abas } from '@/components/Abas';
import { PageHeader } from '@/components/ui';
import { Armadilhas } from './Armadilhas';
import { CriarComIA } from './CriarComIA';
import { Dados } from './Dados';
import { Ideias } from './Ideias';
import { Pnj } from './Pnj';
import { Tabelas } from './Tabelas';
import { Tesouros } from './Tesouros';

const ABAS = [
  { id: 'dados', label: 'Dados e improviso', conteudo: <Dados /> },
  { id: 'tabelas', label: 'Tabelas dos livros', conteudo: <Tabelas /> },
  { id: 'ideias', label: 'Gerar aventura ou lugar', conteudo: <Ideias /> },
  { id: 'pnj', label: 'Gerar PNJ', conteudo: <Pnj /> },
  { id: 'ia', label: 'Criar com IA', conteudo: <CriarComIA /> },
  { id: 'tesouro', label: 'Gerar tesouro', conteudo: <Tesouros /> },
  { id: 'armadilhas', label: 'Armadilhas e perigos', conteudo: <Armadilhas /> },
];

export function FerramentasPage() {
  const [params, setParams] = useSearchParams();
  const atual = ABAS.find(({ id }) => id === params.get('aba')) ?? ABAS[0]!;
  return (
    <>
      <PageHeader title="Ferramentas do mestre" />
      <div className="space-y-6">
        <Abas label="Ferramentas" abas={ABAS} atual={atual.id} onChange={(aba) => setParams({ aba }, { replace: true })} />
        {atual.conteudo}
      </div>
    </>
  );
}
