import { Link, Route, Routes } from 'react-router-dom';

import { Layout } from '@/components/Layout';
import { PageHeader } from '@/components/ui';
import { AssistentePage } from '@/features/assistente/AssistentePage';
import { BastiaoPage } from '@/features/bastioes/BastiaoPage';
import { BastioesPage } from '@/features/bastioes/BastioesPage';
import { BestiarioPage } from '@/features/biblioteca/BestiarioPage';
import { BibliotecaPage } from '@/features/biblioteca/BibliotecaPage';
import { RegistroPage } from '@/features/biblioteca/RegistroPage';
import { RegistrosPage } from '@/features/biblioteca/RegistrosPage';
import { SecaoPage } from '@/features/biblioteca/SecaoPage';
import { SumarioPage } from '@/features/biblioteca/SumarioPage';
import { CampanhaPage } from '@/features/campanhas/CampanhaPage';
import { CampanhasPage } from '@/features/campanhas/CampanhasPage';
import { CombatePage } from '@/features/combate/CombatePage';
import { CombatesPage } from '@/features/combate/CombatesPage';
import { EncontrosPage } from '@/features/combate/EncontrosPage';
import { ConsultaProvider } from '@/features/biblioteca/Consulta';
import { EquipamentosPage } from '@/features/biblioteca/EquipamentosPage';
import { ItensMagicosPage } from '@/features/biblioteca/ItensMagicosPage';
import { MagiasPage } from '@/features/biblioteca/MagiasPage';
import { EstradaPage } from '@/features/estrada/EstradaPage';
import { PerseguicaoPage } from '@/features/estrada/PerseguicaoPage';
import { ViagemPage } from '@/features/estrada/ViagemPage';
import { FerramentasPage } from '@/features/ferramentas/FerramentasPage';
import { EntidadePage } from '@/features/mundo/EntidadePage';
import { EntidadesPage } from '@/features/mundo/ListaEntidades';
import { SessoesPage } from '@/features/sessoes/ListaSessoes';
import { SessaoPage } from '@/features/sessoes/SessaoPage';
import { CriarPage } from '@/features/personagens/CriarPage';
import { FichaPage } from '@/features/personagens/FichaPage';
import { LojaPage } from '@/features/personagens/LojaPage';
import { PersonagensPage } from '@/features/personagens/PersonagensPage';
import { ConfiguracoesPage } from '@/pages/ConfiguracoesPage';
import { ManualPage } from '@/pages/ManualPage';
import { PainelPage } from '@/pages/PainelPage';

export function App() {
  return (
    <Routes>
      <Route
        element={
          <ConsultaProvider>
            <Layout />
          </ConsultaProvider>
        }
      >
        <Route index element={<PainelPage />} />
        <Route path="personagens" element={<PersonagensPage />} />
        <Route path="personagens/:id" element={<FichaPage />} />
        <Route path="personagens/:id/criar" element={<CriarPage />} />
        <Route path="personagens/:id/loja" element={<LojaPage />} />
        <Route path="combate" element={<CombatesPage />} />
        <Route path="combate/:id" element={<CombatePage />} />
        <Route path="encontros" element={<EncontrosPage />} />
        <Route path="magias" element={<MagiasPage />} />
        <Route path="equipamentos" element={<EquipamentosPage />} />
        <Route path="itens-magicos" element={<ItensMagicosPage />} />
        <Route path="bestiario" element={<BestiarioPage />} />
        <Route path="bastioes" element={<BastioesPage />} />
        <Route path="bastioes/:id" element={<BastiaoPage />} />
        <Route path="viagens" element={<EstradaPage />} />
        <Route path="viagens/:id" element={<ViagemPage />} />
        <Route path="perseguicoes/:id" element={<PerseguicaoPage />} />
        <Route path="campanhas" element={<CampanhasPage />} />
        <Route path="campanhas/:id" element={<CampanhaPage />} />
        <Route path="ferramentas" element={<FerramentasPage />} />
        <Route path="mundo/:id" element={<EntidadePage />} />
        <Route path="pnjs" element={<EntidadesPage key="pnj" tipo="pnj" />} />
        <Route path="aventuras" element={<EntidadesPage key="aventura" tipo="aventura" />} />
        <Route path="sessoes" element={<SessoesPage />} />
        <Route path="sessoes/:id" element={<SessaoPage />} />
        <Route path="regras" element={<BibliotecaPage />} />
        <Route path="regras/registros" element={<RegistrosPage />} />
        <Route path="regras/registros/:chave" element={<RegistroPage />} />
        <Route path="regras/secoes/:id" element={<SecaoPage />} />
        <Route path="regras/livros/:livro" element={<SumarioPage />} />
        <Route path="configuracoes" element={<ConfiguracoesPage />} />
        <Route path="manual" element={<ManualPage />} />
        <Route path="assistente" element={<AssistentePage />} />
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
