const DATE = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short' });

export const formatDate = (iso: string) => DATE.format(new Date(iso));

export const formatSize = (bytes: number) =>
  bytes < 1024 * 1024
    ? `${Math.ceil(bytes / 1024)} KB`
    : `${(bytes / (1024 * 1024)).toLocaleString('pt-BR', { maximumFractionDigits: 1 })} MB`;

/** 3 vira "+3" e -1 vira "−1". */
export const formatSigned = (value: number) => (value < 0 ? `−${Math.abs(value)}` : `+${value}`);

export const formatNumber = (value: number) => value.toLocaleString('pt-BR', { maximumFractionDigits: 2 });

/** Sem acentos e sem maiúsculas, para comparar com o que a pessoa digita. */
export const normalize = (text: string) => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();

export const plural = (count: number, one: string, many: string) => `${count} ${count === 1 ? one : many}`;

/** Um dia sem hora, como "2026-12-23". Não passa por fuso, para não mudar de data. */
export const formatDay = (day: string) => day.split('-').reverse().join('/');
