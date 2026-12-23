import {
  BookOpen,
  Bot,
  CalendarDays,
  Castle,
  Dices,
  Gem,
  House,
  Map,
  Route,
  ScrollText,
  Settings,
  Shield,
  Skull,
  Sparkles,
  Swords,
  UserRound,
  UsersRound,
  type LucideIcon,
} from 'lucide-react';

export interface NavItem {
  path: string;
  label: string;
  icon: LucideIcon;
  /** Presente enquanto o módulo não existe. */
  planned?: { phase: number; summary: string };
}

export const NAVIGATION: NavItem[] = [
  { path: '/', label: 'Painel inicial', icon: House },
  { path: '/personagens', label: 'Personagens', icon: UserRound },
  { path: '/campanhas', label: 'Campanhas', icon: ScrollText },
  { path: '/sessoes', label: 'Sessões', icon: CalendarDays },
  { path: '/aventuras', label: 'Aventuras', icon: Map },
  { path: '/combate', label: 'Combate', icon: Swords },
  { path: '/encontros', label: 'Encontros', icon: Skull },
  { path: '/viagens', label: 'Viagens e perseguições', icon: Route },
  { path: '/magias', label: 'Magias', icon: Sparkles },
  { path: '/equipamentos', label: 'Equipamentos', icon: Shield },
  { path: '/itens-magicos', label: 'Itens mágicos', icon: Gem },
  { path: '/pnjs', label: 'PNJs', icon: UsersRound },
  { path: '/bastioes', label: 'Bastiões', icon: Castle },
  { path: '/ferramentas', label: 'Ferramentas do mestre', icon: Dices },
  { path: '/regras', label: 'Biblioteca de regras', icon: BookOpen },
  {
    path: '/assistente',
    label: 'Assistente IA',
    icon: Bot,
    planned: { phase: 6, summary: 'Consulta de regras e apoio à narrativa com um modelo local.' },
  },
  { path: '/configuracoes', label: 'Configurações', icon: Settings },
];
