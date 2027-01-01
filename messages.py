"""Stable user-facing error codes shared by both API transports."""

ERRORS = {
    "invalidMask": "Zkontrolujte hodnoty nastavení obrysu.",
    "alphaUnavailable": "Výřez musí obsahovat průhledné i viditelné části.",
    "emptyMask": "Po úpravě obrysu nezbyl motiv. Zkontrolujte práh, odsazení, rámeček a plochu objektů.",
    "outlineTooLarge": "Výsledný obrys překračuje 2000 mm. Zmenšete model nebo odsazení.",
    "invalidRadii": "Zadejte čtyři nezáporné poloměry rohů v milimetrech.",
    "invalidCrop": "Výřez musí ležet uvnitř původního obrázku.",
    "invalidLocalRequest": "Neplatný lokální požadavek.",
    "requestError": "Požadavek se nepodařilo zpracovat.",
    "requestTooLarge": "Požadavek je příliš velký.",
    "unknownOperation": "Neznámá operace.",
    "conversionError": "Převod se nepodařil.",
    "uploadTooLarge": "Soubor je příliš velký (max. 35 MB).",
    "projectTooLarge": "Soubor projektu je příliš velký.",
    "invalidProject": "Soubor projektu není platný nebo je poškozený.",
    "projectVersion": "Tato verze Color2Mesh soubor projektu nepodporuje.",
    "imageTooLarge": "Maximální velikost obrázku je 40 Mpx.",
    "unreadableImage": "Obrázek nelze načíst. Zkontrolujte formát souboru.",
    "expired": "Obrázek nebo náhled už není dostupný. Vytvořte nový náhled.",
    "detectRange": "Počet barev musí být 2–9.",
    "invalidDetectionMode": "Neplatná metoda detekce barev.",
    "invalidDetectionOptions": "Neplatné pokročilé nastavení barev.",
    "invalidPriorityRows": "Neplatné prioritní barvy.",
    "invalidColor": "Neplatná barva HEX.",
    "invalidFilamentData": "Neplatná data filamentů.",
    "filamentShortage": "Je potřeba {0} různých odstínů. K dispozici je {1}.",
    "filamentLocks": "Počet uzamčených odstínů přesahuje požadovaný počet barev.",
    "filamentLockSlots": "Některé zámky sdílejí odstín a paleta by měla přes devět řádků. Odemkněte řádek nebo snižte požadovaný počet barev.",
    "invalidSetting": "Neplatná hodnota: {0}",
    "settingRange": "Hodnota {0} musí být mezi {1} a {2}.",
    "depthTooLarge": "Hloubka probarvení nesmí překročit tloušťku.",
    "frameSize": "Šířka rámečku musí být menší než polovina kratší strany modelu.",
    "smoothBoolean": "Vyhlazování obrysů musí být zapnuté nebo vypnuté.",
    "autoPitchBoolean": "Automatická velikost pixelu musí být zapnutá nebo vypnutá.",
    "invalidStyle": "Neplatný styl převodu.",
    "invalidPixelGrid": "Neplatná mřížka pixelové úpravy.",
    "editPoint": "Vyberte místo uvnitř náhledu.",
    "editMode": "Neplatný režim přebarvení.",
    "editList": "Úpravy oblastí musí být seznam.",
    "editFilament": "Vyberte filament z aktuální palety.",
    "invalidSelection": "Výběr oblastí musí být seznam.",
    "selectionChanged": "Oblasti se změnily. Vyberte je znovu.",
    "paletteRange": "Zvolte 1–9 platných barev.",
    "diagonalContacts": "Nepodařilo se vyřešit diagonální kontakty.",
    "outlineVertex": "Neplatný vrchol obrysu: {0}",
    "outlineHole": "Vnitřní obrys není uzavřen ve vnějším obrysu.",
    "invalidPolygon": "Neplatný polygon.",
    "triangulationFailed": "Triangulace selhala.",
    "triangulationCoordinates": "Chyba triangulace.",
    "shapelyRequired": "Je nutná knihovna Shapely >= 2.1. Spusťte instalaci.",
    "zeroTriangle": "Nulová plocha trojúhelníku.",
    "triangulationArea": "Triangulace nezachovala plochu.",
    "meshOpen": "Síť není uzavřená.",
    "meshOrientation": "Síť nemá jednotnou orientaci.",
    "meshVolume": "Objem neodpovídá: {0} / {1}",
    "invalidDepth": "Neplatná tloušťka nebo hloubka.",
    "meshComplex": "Obraz je příliš členitý. Zvětšete velikost pixelu nebo minimální plochu ostrůvků.",
    "combinedVolume": "Součet objemů materiálů neodpovídá modelu.",
}


class UserError(ValueError):
    def __init__(self, key, *values):
        super().__init__(ERRORS[key].format(*values))
        self.key = key
        self.values = values


def error_payload(error, fallback="requestError"):
    if isinstance(error, UserError):
        return {"error": str(error), "messageKey": error.key, "messageArgs": error.values}
    return {"error": ERRORS[fallback], "messageKey": fallback}
