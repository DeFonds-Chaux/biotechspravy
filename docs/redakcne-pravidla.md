# Redakčné pravidlá – Biotech správy

Interný pracovný dokument (repozitár je verejný, takže je viditeľný). Všetko tu je návrh na úpravu.

## 1. Poslanie
Zrozumiteľne a bez konšpirácií informovať širokú verejnosť (SK, CZ) o prelomových liekoch a trendoch v medicíne. Investori sú vedľajšia skupina (približne 1 %).

## 2. Výber tém
Autor píše o čomkoľvek, čo ho zaujme, bez obmedzenia tém. Zaznamenávame aj skoré výsledky (napríklad pozitívne výsledky vo fáze 1). Jediné pravidlo je správne zarámovanie: pri skorých alebo malých štúdiách vždy uviesť fázu, počet pacientov a že ide o prvé údaje.

## 3. Úrovne zdrojov
| Úroveň | Zdroj | Pravidlo |
|---|---|---|
| A | FDA, EMA, Európska komisia, SÚKL, recenzované štúdie, ClinicalTrials.gov | Fakty možno tvrdiť priamo |
| B | Tlačové správy firiem, podania SEC (8-K) | Fakty (dátumy, počty) áno. Hodnotenie firmy uvádzať ako tvrdenie firmy |
| C | Konferenčné abstrakty, preprinty | Vždy označiť "zatiaľ nerecenzované" |
| D | Médiá, sociálne siete, BPC, e-maily z portfólia | Len ako vodidlo, nikdy ako zdroj. Nájsť primárny zdroj |

Každé číslo a silné tvrdenie musí viesť aspoň k zdroju A alebo B. Neprekladáme ani neprerozprávame články iných médií.

## 4. Typy článkov
- **Správa** (300 až 500 slov): čo sa stalo, ako liek funguje, čo to znamená, čo zatiaľ nevieme, zdroje.
- **Rozbor** (dlhší, s grafmi): viac zdrojov, čísla zo štúdie, kontext, dostupnosť u nás.

Povinné časti oboch: **Čo zatiaľ nevieme** (limity, nejasnosti) a **Zdroje** (odkazy). Ak je liek schválený v EÚ, pridať **Dostupnosť na Slovensku / v Česku**, ak sa dá overiť (SÚKL).

## 5. Jazyk a opatrnosť (zdravie)
- Nepísať "vyliečil", "zázračný", "prelomový liek na rakovinu" bez pridania, pre koho a s akým prínosom.
- Pri štúdiách vždy uviesť: počet pacientov, porovnanie (s čím), čo sa meralo, nie len "pozitívne výsledky".
- "Predbežné", "u pacientov v štúdii", "zatiaľ neschválené" tam, kde to platí.
- Žiadne rady o liečbe. Pri otázkach na zdravie odkaz na lekára.
- Názvy liekov: účinná látka (INN) + obchodný názov pri prvom výskyte.
- Číslo = zdroj. Ak sa číslo nedá dohľadať, nepíše sa.

## 6. Kontrola pred zverejnením (kontrolný zoznam)
- [ ] Každé číslo má zdroj úrovne A alebo B
- [ ] Názov lieku, firmy a ticker sú správne
- [ ] Je uvedené, čo zatiaľ nevieme
- [ ] Tvrdenia firmy sú označené ako tvrdenia firmy
- [ ] Je tam odkaz na originálny zdroj
- [ ] Dátum a stav schválenia sú aktuálne (schválené vs. skúmané)

## 7. Opravy
Chyby opravujeme otvorene: pod článkom sa uvedie, čo sa zmenilo a kedy.

## 8. Použitie AI
Koncepty môže pripraviť AI (Gemini alebo Claude). Zverejňuje ich autor po kontrole. Či a kde to uviesť verejne, rozhoduje autor.

## 9. Automatizácia a náklady (plán)
Cieľ: približne 2 až 4 články týždenne (podľa toho, čo stojí za napísanie), AI sa používa len tam, kde sa oplatí.

1. **Zber kandidátov bez AI (zadarmo).** Skript raz denne prejde len vybrané zdroje (nové schválenia FDA, CHMP a Európska komisia, podania SEC 8-K, RSS tlačových správ). Filtruje len zjavný šum (napríklad finančné správy a oznamy o investorských prezentáciách) a radí podľa dôležitosti: schválenia, výsledky štúdií, rozhodnutia regulátora.
2. **Týždenný zoznam.** Do súboru alebo na Telegram príde zoznam maximálne 10 až 15 kandidátov: len názov, firma, zdroj a odkaz. Bez AI.
3. **Ty vyberieš 2 až 4.** Až vtedy sa spustí AI na návrh konceptu z primárneho zdroja.
4. **Koncept ide do repozitára** ako `draft: true`. Ty skontroluješ a zverejníš.
5. **Tvoje vlastné nálezy** idú rovno na krok 3.

Odhad nákladov: AI sa volá len pre vybrané články, takže pár centov týždenne.
