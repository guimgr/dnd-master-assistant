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
export type Backup = Schemas['Backup'];
export type BackupRestaurado = Schemas['BackupRestaurado'];
export type Situacao = Schemas['Situacao'];
