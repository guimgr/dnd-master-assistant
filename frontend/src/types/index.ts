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
export type Backup = Schemas['Backup'];
export type BackupRestaurado = Schemas['BackupRestaurado'];
export type Situacao = Schemas['Situacao'];
