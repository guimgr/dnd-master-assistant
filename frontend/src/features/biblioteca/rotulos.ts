import type { RegistroDetalhe } from '@/types';

type Situacao = RegistroDetalhe['situacao'];

/** Nome de cada categoria no singular e no plural. */
export const CATEGORIAS: Record<string, [string, string]> = {
  regra: ['Regra', 'Regras'],
  glossario: ['Glossário', 'Glossário'],
  condicao: ['Condição', 'Condições'],
  classe: ['Classe', 'Classes'],
  subclasse: ['Subclasse', 'Subclasses'],
  opcao_classe: ['Opção de classe', 'Opções de classe'],
  especie: ['Espécie', 'Espécies'],
  antecedente: ['Antecedente', 'Antecedentes'],
  talento: ['Talento', 'Talentos'],
  magia: ['Magia', 'Magias'],
  equipamento: ['Equipamento', 'Equipamentos'],
  criatura: ['Criatura', 'Criaturas'],
};

export const SITUACOES: Record<Situacao, { label: string; help: string }> = {
  extraido: { label: 'Texto do livro', help: 'Copiado do livro, sem conferência automática dos valores.' },
  consistente: { label: 'Conferido automaticamente', help: 'Os valores batem com outras partes do livro.' },
  validado: { label: 'Conferido por você', help: 'Você comparou com a página e confirmou.' },
  rejeitado: { label: 'Marcado como errado', help: 'Você marcou que este registro não está certo.' },
};

const CAMPOS: Record<string, string> = {
  acoes: 'Ação',
  alcance: 'Alcance',
  armaduras: 'Armaduras',
  armas: 'Armas',
  atributo_primario: 'Atributo primário',
  atributos: 'Atributo',
  bonus: 'bônus de proficiência',
  caracteristica: 'característica do nível',
  caracteristicas: 'Característica',
  categoria: 'Categoria',
  circulo: 'Círculo',
  classe: 'Classe',
  classe_armadura: 'Classe de Armadura',
  classes: 'Classes',
  colunas: 'coluna',
  concentracao: 'Concentração',
  custo: 'Custo',
  custo_pc: 'Custo em peças de cobre',
  dado_vida: 'Dado de vida',
  dano: 'Dano',
  descricao: 'Descrição',
  desvantagem_furtividade: 'Desvantagem em Furtividade',
  deslocamento: 'Deslocamento',
  detalhes: 'Detalhe',
  duracao: 'Duração',
  equipamento: 'Equipamento',
  equipamento_inicial: 'Equipamento inicial',
  escola: 'Escola',
  ferramentas: 'Ferramentas',
  forca_minima: 'Força mínima',
  iniciativa: 'Iniciativa',
  linhas: 'linha',
  maestria: 'Maestria',
  marcadores: 'Marcadores C, M e R',
  marcador: 'Marcador',
  material: 'Material',
  material_consumido: 'Material consumido',
  material_custo_pc: 'Custo do material em peças de cobre',
  modificador: 'modificador',
  nivel: 'nível',
  nivel_desafio: 'Nível de Desafio',
  nome: 'nome',
  pericias: 'Perícias',
  peso: 'Peso',
  pontos_vida: 'Pontos de Vida',
  pre_requisito: 'Pré-requisito',
  progressao: 'Tabela de níveis',
  propriedades: 'Propriedade',
  repetivel: 'Repetível',
  ritual: 'Ritual',
  salvaguarda: 'salvaguarda',
  salvaguardas: 'Salvaguarda',
  secao: 'seção',
  somatico: 'Componente somático',
  tabela: 'Tabela do livro',
  talento: 'Talento',
  tamanho: 'Tamanho',
  tempo_conjuracao: 'Tempo de conjuração',
  texto: 'texto',
  tipo: 'Tipo',
  tipo_criatura: 'Tipo de criatura',
  tipo_dano: 'Tipo de dano',
  tracos: 'Traço',
  verbal: 'Componente verbal',
  xp: 'XP',
};

/** "atributos/Força/valor" vira "Atributo › Força › valor". Posições contam a partir de 1. */
export const fieldLabel = (campo: string) =>
  campo
    .split(/[/.]/)
    .map((part) => (campo.includes('/') && /^\d+$/.test(part) ? String(Number(part) + 1) : (CAMPOS[part] ?? part)))
    .join(' › ');

export const categoryLabel = (categoria: string) => CATEGORIAS[categoria]?.[0] ?? categoria;

export function formatValue(value: string | number | boolean | null) {
  if (value === null || value === '') return 'vazio';
  if (typeof value === 'boolean') return value ? 'sim' : 'não';
  return String(value);
}
