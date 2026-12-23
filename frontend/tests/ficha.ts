import type { Escolha, MagiaLista, PersonagemDetalhe, Resultado } from '@/types';

// Regras inventadas: nenhum texto dos livros entra no repositório.
export const numero = (valor: number): Resultado => ({ valor, parcelas: [{ nome: 'Base', valor, ref: null }] });
export const NOMES = ['Força', 'Destreza', 'Constituição', 'Inteligência', 'Sabedoria', 'Carisma'] as const;

export const escolha = (mudancas: Partial<Escolha>): Escolha => ({
  id: 'classe.pericias',
  etapa: 'proficiencias',
  titulo: 'Perícias de Padeiro',
  quantidade: 2,
  selecionadas: [],
  opcoes: ['Amassar', 'Assar', 'Provar'].map((nome) => ({
    valor: nome, nome, disponivel: true, motivo: null, detalhe: '', repetivel: false,
  })),
  magias: null,
  ajuda: '',
  ref: null,
  opcional: false,
  problemas: [],
  ...mudancas,
});

export const personagem = {
  id: 'p1',
  nome: 'Broa',
  jogador: '',
  campanha_id: null,
  criado_em: '2026-12-22T12:00:00Z',
  atualizado_em: '2026-12-22T12:00:00Z',
  excluido_em: null,
  ficha: {
    versao: 1, nivel: 1, xp: 0, classe: 'phb:classe:padeiro', subclasse: null, outras_classes: [], especie: null,
    antecedente: null, metodo_atributos: 'padrao', atributos: { Força: 15 }, rolagens: [], escolhas: {}, pv_rolados: {},
    inventario: [], ajustes: [], equipamento_recebido: false, moedas: { pc: 0, pp: 0, pe: 0, po: 0, pl: 0 },
    moedas_iniciais_po: 0, alinhamento: '', aparencia: '', personalidade: '', historia: '', notas: '',
  },
  estado: {
    pv_atual: 9, pv_temporarios: 0, dados_vida_gastos: {}, espacos_gastos: {}, pacto_gastos: 0, recursos_gastos: {},
    sucessos_morte: 0, falhas_morte: 0, morto: false, inspiracao: false, exaustao: 0, condicoes: [], concentracao: null,
  },
  calculo: {
    nivel: 1, xp_minimo: 0, xp_proximo: 300, classes: [{ chave: 'phb:classe:padeiro', nome: 'Padeiro', nivel: 1, subclasse: null, dado_vida: 8 }],
    novas_classes: [
      { chave: 'phb:classe:ferreiro', nome: 'Ferreiro', dado_vida: 12, motivo: null },
      { chave: 'phb:classe:poeta', nome: 'Poeta', dado_vida: 6, motivo: 'Poeta pede Carisma 13 (você tem Carisma 10).' },
    ],
    especie: null, antecedente: null, tamanho: null, bonus_proficiencia: numero(2),
    atributos: NOMES.map((nome) => ({
      nome, valor: numero(10), modificador: 0, salvaguarda: numero(0), proficiente: false,
    })),
    pericias: [], percepcao_passiva: numero(10), pontos_vida: numero(9), dados_vida: [{ lados: 8, total: 1 }], classe_armadura: numero(12),
    iniciativa: numero(1), deslocamento: numero(9), outros_deslocamentos: [], sentidos: [], resistencias: [],
    ataques: [], ataques_por_acao: 1,
    conjuracoes: [{ origem: 'Padeiro', atributo: 'Sabedoria', cd: numero(12), ataque: numero(4) }],
    espacos: [{ circulo: 1, total: 2 }], pacto: null,
    magias: [{
      nome: 'Fermento', chave: 'phb:magia:fermento', circulo: 1, origem: 'Padeiro', atributo: 'Sabedoria',
      preparo: 'escolhida',
    }],
    recursos: [{
      nome: 'Fornada', maximo: 2, recarga: 'longo', detalhe: '', origem: 'Padeiro', ref: { livro: 'phb', pagina: 1 },
    }],
    armas: [], armaduras: [], ferramentas: [], idiomas: [], caracteristicas: [], peso: 0, capacidade_carga: 50,
    alertas: [], sugestao_atributos: null, escolhas: [escolha({})],
    pendencias: [{ etapa: 'proficiencias', texto: 'Perícias de Padeiro: faltam 2.' }],
    inspiracao_no_descanso: false,
  },
} as unknown as PersonagemDetalhe;

export const magia: MagiaLista = {
  chave: 'phb:magia:fermento', nome: 'Fermento', pagina: 1, circulo: 1, escola: 'Evocação', classes: ['Padeiro'],
  tempo_conjuracao: 'Ação', ritual: false, alcance: 'Toque', componentes: 'V', duracao: 'Concentração, até 1 hora',
  concentracao: true, rejeitado: false,
};

export const ROTAS = {
  'GET /personagens/p1': personagem,
  'GET /personagens?excluidos=false': [],
  'GET /campanhas?excluidas=false': [],
  'GET /biblioteca/magias': [magia],
  'GET /biblioteca/equipamentos': [],
  'GET /biblioteca/loja': { departamentos: [], ofertas: [] },
  'GET /biblioteca/registros?livro=phb&categoria=condicao': { total: 0, registros: [] },
};
