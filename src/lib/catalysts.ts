import auto from '../data/catalysts.json';
import manual from '../data/pdufa_manual.json';
export type Catalyst = { category: 'pdufa' | 'fda'; date: string; ticker: string; company: string; drug: string; indication: string; indication_en?: string; stage?: string; type: string; sample?: boolean; source?: string; source_label?: string };
// Zoznam z primárnych zdrojov (pdufa_manual.json) má prednosť pred automatickými dátami (ak sa BPC znova zapne).
function all(): Catalyst[] {
  const map = new Map<string, Catalyst>();
  for (const c of auto as Catalyst[]) if (!c.sample) map.set(`${c.category}|${c.ticker}|${c.date}`, c);
  for (const c of manual as Catalyst[]) map.set(`${c.category}|${c.ticker}|${c.date}`, c);
  return [...map.values()];
}
export function upcoming(category?: 'pdufa' | 'fda', days = 30): Catalyst[] {
  const now = new Date();
  const today = now.toISOString().slice(0, 10);
  const end = new Date(now.getTime() + days * 86400000).toISOString().slice(0, 10);
  return all()
    .filter((c) => c.date >= today && c.date <= end && (!category || c.category === category))
    .sort((a, b) => a.date.localeCompare(b.date));
}
