// Kalendár PDUFA beží z ručného zoznamu s odkazmi na primárne zdroje (src/data/pdufa_manual.json).
// FDA kalendár (ostatné udalosti) potrebuje dáta z BPC a ostáva skrytý, kým nie je vyriešená licencia.
export const SHOW_PDUFA = true;
export const SHOW_FDA_CALENDAR = false;
export const SHOW_CALENDARS = SHOW_PDUFA || SHOW_FDA_CALENDAR;
// Odber e-mailov je zatiaľ vypnutý (nezbierame osobné údaje). Zapnutie: nastav na true a doplň prevádzkovateľa v Ochrane údajov.
export const SHOW_SUBSCRIBE = false;
