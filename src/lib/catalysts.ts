import data from '../data/catalysts.json';
export type Catalyst = { date: string; ticker: string; company: string; drug: string; indication: string; type: string; sample?: boolean };
export function upcoming(): Catalyst[] {
  const today = new Date().toISOString().slice(0, 10);
  return (data as Catalyst[]).filter((c) => c.date >= today).sort((a, b) => a.date.localeCompare(b.date));
}
