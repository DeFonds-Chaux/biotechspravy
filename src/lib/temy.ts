// Pevný zoznam tém. Každý článok má práve jednu (pole category). Nová téma = nový riadok tu a v .pages.yml.
export const VYHLAD = 'Týždenný výhľad';
export const TEMY = [
  { name: 'Rakovina', slug: 'rakovina', keywords: 'onkológia nádor', intro: 'Nové lieky, testy a výsledky štúdií pri nádorových ochoreniach vrátane rakoviny krvi.' },
  { name: 'Srdce a cievy', slug: 'srdce-a-cievy', keywords: 'kardiológia', intro: 'Novinky v liečbe vysokého tlaku, cholesterolu a chorôb srdca a ciev.' },
  { name: 'Obezita a cukrovka', slug: 'obezita-a-cukrovka', keywords: 'chudnutie diabetes', intro: 'Lieky na chudnutie a cukrovku, ich výsledky v štúdiách a riziká.' },
  { name: 'Mozog a psychika', slug: 'mozog-a-psychika', keywords: 'psychiatria neurológia', intro: 'Novinky v liečbe depresie, epilepsie, Alzheimerovej choroby, bolesti a ďalších ochorení mozgu a nervov.' },
  { name: 'Imunita a infekcie', slug: 'imunita-a-infekcie', keywords: 'transplantácie vakcíny', intro: 'Lieky a vakcíny proti infekciám, liečba porúch imunity a transplantácie.' },
  { name: 'Vzácne choroby', slug: 'vzacne-choroby', keywords: 'zriedkavé genetické', intro: 'Prvé a nové liečby zriedkavých a dedičných ochorení.' },
  { name: 'Ostatné', slug: 'ostatne', keywords: '', intro: 'Ďalšie novinky z medicíny a biotechnológií.' },
];
export const KATEGORIE = [...TEMY.map((t) => t.name), VYHLAD] as [string, ...string[]];
export const temaUrl = (name: string) =>
  name === VYHLAD ? '/tyzdenny-vyhlad/' : `/temy/${TEMY.find((t) => t.name === name)!.slug}/`;
