import type { components } from './openapi';

type Schemas = components['schemas'];

export type CampanhaResumo = Schemas['CampanhaResumo'];
export type CampanhaDetalhe = Schemas['CampanhaDetalhe'];
export type CampanhaCriar = Pick<Schemas['CampanhaCriar'], 'nome'> & Partial<Schemas['CampanhaCriar']>;
export type CampanhaEditar = Partial<Schemas['CampanhaEditar']>;
export type Biblioteca = Schemas['Biblioteca'];
export type Bloco = RegistroDetalhe['blocos'][number];
export type CorrecaoGravar = Pick<Schemas['CorrecaoGravar'], 'campo' | 'valor'> & Partial<Schemas['CorrecaoGravar']>;
export type ItemSumario = Schemas['ItemSumario'];
export type PaginaBusca = Schemas['PaginaBusca'];
export type PaginaRegistros = Schemas['PaginaRegistros'];
export type Referencia = Schemas['Referencia'];
export type RegistroDetalhe = Schemas['RegistroDetalhe'];
export type ResultadoBusca = Schemas['ResultadoBusca'];
export type RevisaoGravar = Pick<Schemas['RevisaoGravar'], 'decisao'> & Partial<Schemas['RevisaoGravar']>;
export type SecaoDetalhe = Schemas['SecaoDetalhe'];
export type PersonagemResumo = Schemas['PersonagemResumo'];
export type PersonagemDetalhe = Schemas['PersonagemDetalhe'];
export type PersonagemExportado = Schemas['PersonagemExportado'];
export type PersonagemCriar = Pick<Schemas['PersonagemCriar'], 'nome'> & Partial<Schemas['PersonagemCriar']>;
export type Ficha = PersonagemDetalhe['ficha'];
export type Estado = PersonagemDetalhe['estado'];
export type Calculo = PersonagemDetalhe['calculo'];
export type ClasseFicha = Schemas['ClasseFicha'];
export interface PersonagemEditar {
  nome?: string;
  jogador?: string;
  campanha_id?: string | null;
  ficha?: Partial<Ficha>;
  estado?: Partial<Estado>;
}
export type MudarPV = Pick<Schemas['MudarPV'], 'tipo' | 'valor'> & Partial<Schemas['MudarPV']>;
export type Descansar = Pick<Schemas['Descansar'], 'tipo'> & Partial<Schemas['Descansar']>;
export type Comprar = Pick<Schemas['Comprar'], 'chave'> & Partial<Schemas['Comprar']>;
export type Vender = Pick<Schemas['Vender'], 'item_id'> & Partial<Schemas['Vender']>;
export type LojaLista = Schemas['LojaLista'];
export type Oferta = Schemas['Oferta'];
export type OpcoesCriacao = Schemas['OpcoesCriacao'];
export type OpcaoCriacao = Schemas['OpcaoCriacao'];
export type Escolha = Schemas['Escolha'];
export type Opcao = Schemas['Opcao'];
export type FiltroMagias = Schemas['FiltroMagias'];
export type Resultado = Schemas['Resultado'];
export type Ref = Schemas['Ref'];
export type ItemInventario = Schemas['ItemInventario'];
export type MagiaLista = Schemas['MagiaLista'];
export type EquipamentoLista = Schemas['EquipamentoLista'];
type Evento<T extends { tipo: string }> = Pick<T, 'tipo'> & Partial<T>;
/** O servidor confere os campos de cada evento. */
export type EventoNovo =
  | Evento<Schemas['Adicionar']>
  | Schemas['Remover']
  | { tipo: 'editar'; id: string; campos: Partial<Schemas['CamposDoCombatente']> }
  | Schemas['Iniciativa']
  | Schemas['Desempatar']
  | Schemas['Comecar']
  | Schemas['PassarTurno']
  | (Schemas['Gastar'] & { usada: boolean })
  | Schemas['GastarContador']
  | { tipo: 'dano'; alvos: { id: string; metade?: boolean }[]; valor: number; tipo_dano?: Schemas['Dano']['tipo_dano']; critico?: boolean }
  | Schemas['Cura']
  | Schemas['Temporarios']
  | Schemas['SalvaguardaMorte']
  | Schemas['Estabilizar']
  | Schemas['Vida']
  | { tipo: 'efeito'; ids: string[]; efeito: Pick<Schemas['EfeitoNovo'], 'nome'> & Partial<Schemas['EfeitoNovo']> }
  | Schemas['TirarEfeito']
  | Schemas['Exaustao']
  | Schemas['Concentracao']
  | Schemas['Anotar']
  | Schemas['Encerrar'];
export type TipoDano = NonNullable<Schemas['Dano']['tipo_dano']>;
export type CombateCriar = Pick<Schemas['CombateCriar'], 'nome'> & Partial<Schemas['CombateCriar']>;
export type CombateEditar = Partial<Schemas['CombateEditar']>;
export type CombateResumo = Schemas['CombateResumo'];
export type CombateDetalhe = Schemas['CombateDetalhe'];
export type Combatente = Schemas['Combatente'];
export type CriaturaDados = Pick<Schemas['CriaturaDados'], 'nome' | 'pv_maximo'> & Partial<Schemas['CriaturaDados']>;
export type CriaturaDetalhe = Schemas['CriaturaDetalhe'];
export type Dificuldade = Schemas['Dificuldade'];
export type TipoEntidade = Schemas['EntidadeResumo']['tipo'];
export type Campo = Schemas['Campo'];
export type EntidadeResumo = Schemas['EntidadeResumo'];
export type EntidadeDetalhe = Schemas['EntidadeDetalhe'];
export type EntidadeCriar = Schemas['EntidadeCriar'];
export type EntidadeEditar = Partial<Schemas['EntidadeEditar']>;
export type RelacaoDetalhe = Schemas['RelacaoDetalhe'];
export type RelacaoCriar = Pick<Schemas['RelacaoCriar'], 'origem_id' | 'tipo'> & Partial<Schemas['RelacaoCriar']>;
export type RelacaoEditar = Partial<Schemas['RelacaoEditar']>;
export type VisaoJogadores = Schemas['VisaoJogadores'];
export type SessaoResumo = Schemas['SessaoResumo'];
export type SessaoDetalhe = Schemas['SessaoDetalhe'];
export type SessaoCriar = Pick<Schemas['SessaoCriar'], 'campanha_id'> & Partial<Schemas['SessaoCriar']>;
export type SessaoEditar = Partial<Schemas['SessaoEditar']>;
export type SessaoDados = SessaoDetalhe['dados'];
export type Cena = SessaoDados['cenas'][number];
export type ItemMarcavel = SessaoDados['pistas'][number];
export type Backup = Schemas['Backup'];
export type BackupRestaurado = Schemas['BackupRestaurado'];
export type Situacao = Schemas['Situacao'];
export type TabelaResumo = Schemas['TabelaResumo'];
export type TabelaDetalhe = Schemas['TabelaDetalhe'];
export type Sortear = Pick<Schemas['Sortear'], 'tabela'> & Partial<Schemas['Sortear']>;
export type Sorteio = Schemas['Sorteio'];
export type GerarPnj = Partial<Schemas['GerarPnj']>;
export type PnjGerado = Schemas['PnjGerado'];
export type Gerar = Pick<Schemas['Gerar'], 'tipo'> & Partial<Schemas['Gerar']>;
export type Gerado = Schemas['Gerado'];
export type CalendarioDetalhe = Schemas['CalendarioDetalhe'];
export type CalendarioCriar = Pick<Schemas['CalendarioCriar'], 'modelo'> & Partial<Schemas['CalendarioCriar']>;
export type CalendarioEditar = Partial<Schemas['CalendarioEditar']>;
export type EstruturaDoCalendario = Schemas['Estrutura'];
export type DataDoCalendario = Schemas['DataPedida'];
export type MarcoPedido = Pick<Schemas['MarcoPedido'], 'titulo' | 'data'> & Partial<Schemas['MarcoPedido']>;
export type AvancarCalendario = Pick<Schemas['Avancar'], 'dias'> & Partial<Schemas['Avancar']>;
export type GerarTesouro = Pick<Schemas['GerarTesouro'], 'tipo' | 'nd'> & Partial<Schemas['GerarTesouro']>;
export type Tesouro = Schemas['Tesouro'];
export type Improviso = Schemas['Improviso'];
export type MudarLealdade = Pick<Schemas['MudarLealdade'], 'acao'> & Partial<Schemas['MudarLealdade']>;
export type BastiaoResumo = Schemas['BastiaoResumo'];
export type BastiaoDetalhe = Schemas['BastiaoDetalhe'];
export type BastiaoCriar = Pick<Schemas['BastiaoCriar'], 'personagem_id' | 'nome'> & Partial<Schemas['BastiaoCriar']>;
export type BastiaoEditar = Partial<Schemas['BastiaoEditar']>;
export type InstalacaoDisponivel = Schemas['InstalacaoDisponivel'];
export type InstalacaoNova = Partial<Schemas['InstalacaoNova']>;
export type InstalacaoEditar = Partial<Schemas['InstalacaoEditar']>;
export type Instalacao = BastiaoDetalhe['estado']['instalacoes'][number];
export type FuncaoDaInstalacao = Schemas['Funcao'];
export type CampoDaOrdem = Schemas['OpcaoDeOrdem']['campos'][number];
export type OrdemNova = Pick<Schemas['OrdemNova'], 'instalacao_id' | 'opcao'> & Partial<Schemas['OrdemNova']>;
export type TurnoNovo = Omit<Partial<Schemas['TurnoNovo']>, 'ordens'> & { ordens?: OrdemNova[] };
export type OrdemDada = Schemas['OrdemDada'];
export type TurnoDetalhe = Schemas['TurnoDetalhe'];
export type EventoDeBastiao = TurnoDetalhe['eventos'][number];
export type MonstroLista = Schemas['MonstroLista'];
export type ItemMagicoLista = Schemas['ItemMagicoLista'];
export type ItemProprio = Schemas['ItemProprio'];
export type ItemProprioDados = ItemProprio['dados'];
export type ItemProprioGravar = { nome: string; dados: ItemProprioDados; derivado_de?: string | null };
export type ResumoDeEstrada = Schemas['ResumoDeEstrada'];
export type ViagemDetalhe = Schemas['ViagemDetalhe'];
export type ViagemEditar = Partial<Schemas['ViagemEditar']>;
export type ViajanteNovo = Partial<Schemas['ViajanteNovo']>;
export type Estagio = NonNullable<ViagemDetalhe['estado']['estagios']>[number];
export type EstagioEditar = Partial<Schemas['EstagioEditar']>;
export type AndamentoDoEstagio = ViagemDetalhe['andamentos'][number];
export type TesteDeViagem = Pick<Schemas['TesteDeViagem'], 'desafio' | 'viajante_id'> & Partial<Schemas['TesteDeViagem']>;
export type PerseguicaoDetalhe = Schemas['PerseguicaoDetalhe'];
export type PerseguicaoEditar = Partial<Schemas['PerseguicaoEditar']>;
export type Corredor = NonNullable<PerseguicaoDetalhe['estado']['corredores']>[number];
export type CorredorAgora = PerseguicaoDetalhe['ordem'][number];
export type CorredorNovo = Pick<Schemas['CorredorNovo'], 'lado'> & Partial<Schemas['CorredorNovo']>;
export type CorredorEditar = Partial<Schemas['CorredorEditar']>;
export type TurnoDePerseguicao = Partial<Schemas['TurnoDePerseguicao']>;
export type FugaPedida = Pick<Schemas['FugaPedida'], 'corredor_id'> & Partial<Schemas['FugaPedida']>;
export type PerigosLista = Schemas['PerigosLista'];
export type PerigoDoLivro = PerigosLista['itens'][number];
export type ArmadilhaPropria = Schemas['ArmadilhaPropria'];
export type ArmadilhaDados = Required<Schemas['ArmadilhaDados']>;
export type ArmadilhaGravar = { nome: string; dados: ArmadilhaDados; derivado_de?: string | null };
export type CriarNaCampanha = Pick<Schemas['CriarNaCampanha'], 'nome'> & Partial<Schemas['CriarNaCampanha']>;
export type EstadoIA = Schemas['EstadoIA'];
export type PerfilIA = EstadoIA['perfis'][number];
export type ConfiguracaoIA = Partial<Schemas['ConfiguracaoIA']>;
export type Pergunta = Pick<Schemas['Pergunta'], 'pergunta'> & Partial<Schemas['Pergunta']>;
export type Fonte = Schemas['Fonte'];
export type EventoFim = Schemas['EventoFim'];
export type EventoIA =
  | Schemas['EventoFontes']
  | Schemas['EventoTexto']
  | EventoFim
  | Schemas['EventoProgresso']
  | Schemas['EventoErro'];
export type Fala = Pick<Schemas['Fala'], 'pnj_id' | 'fala'> & Partial<Schemas['Fala']>;
export type Proposta = Schemas['Proposta'];
export type PedidoCriacao = Pick<Schemas['PedidoCriacao'], 'tipo'> & Partial<Schemas['PedidoCriacao']>;
