import { Link, Route, Routes } from 'react-router-dom';

import { Layout } from '@/components/Layout';
import { PageHeader } from '@/components/ui';
import { CampanhaPage } from '@/features/campanhas/CampanhaPage';
import { CampanhasPage } from '@/features/campanhas/CampanhasPage';
import { NAVIGATION } from '@/navegacao';
import { ConfiguracoesPage } from '@/pages/ConfiguracoesPage';
import { PainelPage } from '@/pages/PainelPage';
import { PrevistoPage } from '@/pages/PrevistoPage';

export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<PainelPage />} />
        <Route path="campanhas" element={<CampanhasPage />} />
        <Route path="campanhas/:id" element={<CampanhaPage />} />
        <Route path="configuracoes" element={<ConfiguracoesPage />} />
        {NAVIGATION.filter((item) => item.planned).map((item) => (
          <Route key={item.path} path={item.path} element={<PrevistoPage item={item} />} />
        ))}
        <Route
          path="*"
          element={
            <>
              <PageHeader title="Página não encontrada" />
              <Link to="/" className="text-destaque underline">
                Voltar ao painel
              </Link>
            </>
          }
        />
      </Route>
    </Routes>
  );
}
