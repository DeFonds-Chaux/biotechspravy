// Pevný zoznam tém. Každý článok má práve jednu (pole category). Nová téma = nový riadok tu a v .pages.yml.
export const VYHLAD = 'Týždenný výhľad';
export const TEMY = [
  { name: 'Rakovina', slug: 'rakovina', keywords: 'onkológia nádor', intro: 'Ako fungujú lieky a testy pri nádorových ochoreniach a čo o nich ukázali štúdie.' },
  { name: 'Srdce a cievy', slug: 'srdce-a-cievy', keywords: 'kardiológia', intro: 'Ako sa lieči vysoký tlak, cholesterol a choroby srdca a ciev a čo ukázali štúdie.' },
  { name: 'Obezita a cukrovka', slug: 'obezita-a-cukrovka', keywords: 'chudnutie diabetes', intro: 'Lieky na chudnutie a cukrovku, ich výsledky v štúdiách a riziká.' },
  { name: 'Mozog a psychika', slug: 'mozog-a-psychika', keywords: 'psychiatria neurológia', intro: 'Ako sa skúma a lieči depresia, epilepsia, Alzheimerova choroba, bolesť a ďalšie ochorenia mozgu a nervov.' },
  { name: 'Imunita a infekcie', slug: 'imunita-a-infekcie', keywords: 'transplantácie vakcíny', intro: 'Lieky a vakcíny proti infekciám, liečba porúch imunity a transplantácie.' },
  { name: 'Vzácne choroby', slug: 'vzacne-choroby', keywords: 'zriedkavé genetické', intro: 'Prvé a nové liečby zriedkavých a dedičných ochorení.' },
  { name: 'Špeciály', slug: 'specialy', keywords: 'rekapitulácia prehľad rok', intro: 'Rekapitulácie, prehľady a dlhšie články o tom, ako funguje medicínsky výskum.' },
  { name: 'Ostatné', slug: 'ostatne', keywords: '', intro: 'Ďalšie témy z medicíny a biotechnológií.' },
];
export const KATEGORIE = [...TEMY.map((t) => t.name), VYHLAD] as [string, ...string[]];
export const temaUrl = (name: string) =>
  name === VYHLAD ? '/tyzdenny-vyhlad/' : `/temy/${TEMY.find((t) => t.name === name)!.slug}/`;
