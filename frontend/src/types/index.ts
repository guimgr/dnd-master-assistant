import type { components } from './openapi';

type Schemas = components['schemas'];

export type CampanhaResumo = Schemas['CampanhaResumo'];
export type CampanhaDetalhe = Schemas['CampanhaDetalhe'];
export type CampanhaCriar = Pick<Schemas['CampanhaCriar'], 'nome'> & Partial<Schemas['CampanhaCriar']>;
export type CampanhaEditar = Partial<Schemas['CampanhaEditar']>;
export type Backup = Schemas['Backup'];
export type BackupRestaurado = Schemas['BackupRestaurado'];
export type Situacao = Schemas['Situacao'];
