import data from '../data/catalysts.json';
export type Catalyst = { category: 'pdufa' | 'fda'; date: string; ticker: string; company: string; drug: string; indication: string; indication_en?: string; stage?: string; type: string; sample?: boolean };
export function upcoming(category?: 'pdufa' | 'fda'): Catalyst[] {
  const today = new Date().toISOString().slice(0, 10);
  return (data as Catalyst[])
    .filter((c) => c.date >= today && (!category || c.category === category))
    .sort((a, b) => a.date.localeCompare(b.date));
}
