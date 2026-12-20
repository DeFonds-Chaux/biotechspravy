export const u = (p: string) => import.meta.env.BASE_URL.replace(/\/$/, '') + p;
export const launched = import.meta.env.BASE_URL === '/';
export const fmt = (d: Date | string) => new Date(d).toLocaleDateString('sk-SK');
