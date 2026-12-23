import { BookMarked, CalendarClock, Flag, MapPin, Scale, Scroll, UserRound, UsersRound, type LucideIcon } from 'lucide-react';

import type { RelacaoDetalhe, TipoEntidade } from '@/types';

export const TIPOS: Record<TipoEntidade, { um: string; novo: string; varios: string; icon: LucideIcon }> = {
  pnj: { um: 'PNJ', novo: 'Novo PNJ', varios: 'PNJs', icon: UsersRound },
  faccao: { um: 'Facção', novo: 'Nova facção', varios: 'Facções', icon: Flag },
  localizacao: { um: 'Lugar', novo: 'Novo lugar', varios: 'Lugares', icon: MapPin },
  missao: { um: 'Missão', novo: 'Nova missão', varios: 'Missões', icon: Scroll },
  evento: { um: 'Evento', novo: 'Novo evento', varios: 'Eventos', icon: CalendarClock },
  aventura: { um: 'Aventura', novo: 'Nova aventura', varios: 'Aventuras', icon: BookMarked },
  regra: { um: 'Regra da casa', novo: 'Nova regra da casa', varios: 'Regras da casa', icon: Scale },
};

export const ORDEM = Object.keys(TIPOS) as TipoEntidade[];

export const PERSONAGEM_ICON = UserRound;

export const enderecoDa = ({ id, tipo }: RelacaoDetalhe['origem']) =>
  tipo === 'personagem' ? `/personagens/${id}` : `/mundo/${id}`;
