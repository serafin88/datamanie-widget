# Datamanie Widget v1.0.16 – testovací vydání

Nezávislá neoficiální aplikace, není produktem O₂. Ověřujeme pouze českou předplacenou Datamanii 100 GB s přihlášením e-mailem a heslem na jednom reálném účtu. Jiné tarify a metody nejsou ověřeny. Playwright ovládá Edge podle textu a vlastností formuláře, nikoli souřadnic. Změny webu, přihlášení či neoficiálního API mohou vyžadovat aktualizaci widgetu.

- Interval aktualizace: 5, 10, 15 (výchozí), 30 nebo 60 minut. Neaktuální data po dvojnásobku intervalu.
- Nenastavený widget čeká na e-mail a heslo bez spuštění prohlížeče.
- Odhlášení odstraňuje místní údaje, profil a cache; nejde o odhlášení všech relací na serveru O₂. Při selhání je načítání blokováno; opakujte odhlášení nebo nastavení přihlášení.
- Filtr telefonního čísla: prázdný znamená bez omezení.
- Diagnostickou konzoli lze přepnout v menu Diagnostika.
- reset_datamanie.bat je vývojový nástroj, odstraní i nastavení a logy. Používejte pouze po ukončení widgetu.

Tato verze vyžaduje regresní testování na Windows. Následuje historická dokumentace starších verzí.

# Datamanie Widget v1.0.15 – bezpečnější diagnostika

SEC-01/02/06: diagnostika chyb používá pouze pevné kategorie, bez surových výjimek a tracebacků. Schéma API vypisuje pouze známé klíče a jejich počty. Prázdná chyba má kategorii other. Starší logy nejsou automaticky mazány ani anonymizovány. Vzhled a autentizace nezměněny. Windows EXE a živý provoz vyžadují ověření.

# Datamanie Widget v1.0.14 – užší okno

**Jediná funkční změna oproti v1.0.13:** šířka widgetu zmenšena z 300 na **280 px**. Výška zůstává 250 px. Nadpis „Obnova balíčku“ a datum `DD.MM.RRRR` nadále lícují pravým okrajem, bez zalamování. Ostatní funkce a nastavení jsou nezměněné.

# Datamanie Widget v1.0.14 – finální zarovnání data (varianta C)

Změny oproti v1.0.12:
- „Obnova balíčku“ i hodnota data lícují **pravým okrajem** s vnitřním pravým okrajem widgetu.
- Datum se zobrazuje vždy v jednotném formátu **DD.MM.RRRR**, např. `20.11.2026` či `03.03.2027`. Bez mezer a bez zalamování.
- Starší uložené datum s mezerami se při zobrazení převádí na nový formát.
- Konec platnosti starších uložených dat se stále vyhodnocuje správně.
- Rozměry widgetu **280 × 250 px**, ostatní vzhled, načítání O₂, diagnostika a přepínání běžné/diagnostické verze zůstávají jako ve v1.0.12.

## Sestavení na Windows 11

1. Ukonči předchozí verzi widgetu.
2. Rozbal archiv a spusť `build_windows.bat`.
3. Spusť **jen** `dist\DatamanieWidget\DatamanieWidget.exe`, nikoli EXE z `build`.
4. K přepínání do diagnostiky zachovej obě složky v `dist` vedle sebe i se všemi `_internal` soubory.

Sestavení Windows EXE a výsledné vykreslení Qt musí být ověřeno na Windows; kód má ověřenou syntaxi a datumové formátování.

---

# Datamanie Widget v1.0.12 – zarovnání pravého sloupce

Jediná změna oproti v1.0.11: pravý okraj hodnoty „20. 11. 2026“ (a nadpisu „Obnova balíčku“) je zarovnaný k pravému vnitřnímu okraji widgetu, stejně jako pravý okraj ukazatele dat. Pravý sloupec vyplní zbývající šířku. Velikost okna 280 × 250 px, načítání, nastavení i diagnostika se nemění.

Znovu spusť `build_windows.bat` a používej EXE ze `dist\DatamanieWidget\DatamanieWidget.exe` (spolu se složkou `_internal`).

---

# Datamanie Widget v1.0.11 – obousměrné přepnutí diagnostiky

Novinka: menu **Diagnostika** v běžném EXE nabízí **Spustit diagnostickou konzoli** a v diagnostickém EXE nabízí **Přepnout do běžného režimu**. Po volbě se spustí cílové EXE, původní se bezpečně ukončí a cílové počká na uvolnění zámku jedné instance.

**Pozor:** Zavření konzolového okna křížkem program kompletně ukončí. Pokud se chceš vrátit do běžného widgetu, použij nabídku přes ozubené kolečko.

Sestav obě EXE pomocí `build_windows.bat`. Obě složky `dist\DatamanieWidget` a `dist\DatamanieWidgetDebug` ponech vedle sebe. Přepínání zatím nebylo ověřeno na skutečných Windows, jen kontrolou kódu.

## Původní návod

# Datamanie Widget v1.0.10

Změny: diagnostická verze se spouští přímo přes položku menu a počká na ukončení běžné varianty (společný zámek instancí); zpřesněné rozpoznání odmítnutého přihlášení podle textu webu; neověřené přihlášení má vlastní chybový stav; neopakuje se nenalezené číslo osmkrát. Ovládání O₂ probíhá podle prvků, textů a API, nikoli podle pevných souřadnic.

**Sestavení Windows:** `build_windows.bat`; spouštějte z `dist\DatamanieWidget\DatamanieWidget.exe`. Složky `DatamanieWidget` a `DatamanieWidgetDebug` musejí zůstat vedle sebe.

**Test:** v menu zvolte Spustit diagnostickou konzoli. Otevře se konzolové okno, běžný widget se zavře a diagnostická varianta se po uvolnění zámku otevře. Pokud přepnutí selže, konzole ukáže příčinu. Ověřte správné a nesprávné heslo a následný návrat ke správnému heslu.

**Poznámka:** Testy byly provedeny na kódu, nikoli proti živému O₂ ani na Windows 11. Přístupové údaje a cookies nikdy neposílejte.

---

# Datamanie Widget v1.0.9 – automatický přechod do diagnostiky

**Novinka:** Ozubené kolečko → Diagnostika → **Spustit diagnostickou konzoli**. Widget sám zahájí ukončení, pomocná instance vyčká, až původní proces skutečně skončí (a uvolní zámek), a spustí `DatamanieWidgetDebug.exe` s konzolí. Pokud se pracovní vlákno Playwright ještě ukončuje, pomocná instance na něj počká. Pokud se do dvou minut proces neukončí, diagnostiku raději nespustí, aby nedošlo ke kolizi instancí.

Přepnutí vyžaduje **obě sestavené složky vedle sebe**:

- `dist\DatamanieWidget\DatamanieWidget.exe`
- `dist\DatamanieWidgetDebug\DatamanieWidgetDebug.exe`

Každá složka musí obsahovat také vlastní `_internal`. Po spuštění diagnostické varianty můžeš skončit přes Ukončit a běžnou verzi pak opět spustit. Automatické přepnutí *zpět* zatím není součástí nabídky.

Diagnostická verze nyní při přímém spuštění zapne konzolové výpisy automaticky; `run_debug.bat` zůstává použitelný.

Pro aktualizaci proveď `build_windows.bat` na Windows a zachovej **celý** výsledný adresář `dist` s oběma aplikacemi. Změna nebyla testována na živém Windows; sestavení a přepnutí je nutné ověřit tam. Vzhled a datové načítání se nemění.

---

# Datamanie Widget v1.0.9 – diagnostika a bezpečnější změny nastavení

- **Oprava možného samovolného ukončení:** `QApplication.setQuitOnLastWindowClosed(False)` zabraňuje tomu, aby se zavření dialogu nastavení považovalo za zavření posledního okna. Widget se nadále ukončuje přes „Ukončit“.
- **Zastavit načítání / Pokračovat v načítání** přes ozubené kolečko. Pozastavení je trvalé i po restartu. Běžící Playwright úloha se zastaví při nejbližším kontrolním bodu; může tedy ještě chvíli běžet. Po pozastavení se nepřepíší zobrazovaná data.
- **Diagnostika → Zapisovat diagnostické výpisy:** ukládá výpisy do `%APPDATA%\DatamanieWidget\diagnostic.log` (bez celých JSON odpovědí, cookies a hesel). „Otevřít diagnostický protokol“ jej otevře.
- **Konzolová verze:** `build_windows.bat` vytvoří dvě samostatné složky. Pro běžný provoz použij `dist\DatamanieWidget\DatamanieWidget.exe`. Pro diagnostiku ukonči běžnou verzi a spusť `run_debug.bat`; to spouští `dist\DatamanieWidgetDebug\DatamanieWidgetDebug.exe` s výpisy v konzoli.
- Poznámka: Přepínač v nastavení zapíná logování. Samotné otevření konzolového okna vyžaduje spuštění diagnostického EXE, protože běžné EXE je záměrně sestavené bez konzole. Obě EXE sdílejí nastavení a zámek proti souběžnému běhu.
- Nečekané Python výjimky zapisuje `crash.log`. **Před sdílením logu zkontroluj, zda neobsahuje citlivé údaje.**
- Vzhled a rozměry 280 × 250 px zůstaly beze změny.

## Test

1. Ukonči starou verzi i případné zbylé procesy ve Správci úloh.
2. Spusť `build_windows.bat`.
3. Spusť běžné EXE a otevři telefonní číslo nebo dialog hesla. Po zavření dialogu musí widget zůstat běžet.
4. Zapni „Zapisovat diagnostické výpisy“. Potom otestuj neexistující číslo a případně zapni „Zastavit načítání“.
5. Pokud něco selže, ukonči běžné EXE a spusť `run_debug.bat`. Konzoli můžeš při testování sledovat; nepředávej nikomu přihlašovací údaje, cookies ani kompletní odpovědi API.

Sestavení Windows EXE je třeba provést na Windows 11. Zdrojové soubory jsou kompatibilní s původním Python spuštěním.

## Chybové stavy (doplnění)

Widget nyní zobrazuje stručnou příčinu v dolním řádku, například **Číslo nenalezeno**, **Datamanie nenalezena**, **Chybné přihlášení**, **Přihlášení vypršelo**, **Bez připojení**, **O₂ nedostupné**, **Časový limit**, **Chyba dat O₂**, **Chyba prohlížeče**, případně **Jiná chyba**. Důvod se určuje podle dostupných důkazů – samotná odpověď HTTP 401 není důkazem špatného hesla. Neaktuální hodnoty zůstávají viditelné s uvedením času posledního úspěšného načtení. Když dosud nejsou žádná data, zobrazují se pomlčky.

**Omezení:** Pokud se při změně telefonního čísla nepovede načíst žádný seznam služeb, widget chybu nepřisuzuje automaticky neexistujícímu číslu. Uvádí obecnější chybu. Přihlašovací formulář O₂ se může změnit a některé chyby proto mohou skončit jako „Jiná chyba“. Pro detail používej diagnostický protokol.

Test klasifikace bez instalace Qt: `py test_error_labels.py`.

**Bezpečnost:** Diagnostika záměrně nevypisuje těla API odpovědí ani hodnoty cookies. Výjimky ale mohou být nepředvídatelné; před případným odesláním logu vždy zkontroluj jeho obsah.

### Zkušební postup bez restartu

1. Ukonči předchozí widget a v případě potřeby zkontroluj procesy ve Správci úloh.
2. Spusť `build_windows.bat` a **běžné** EXE z `dist\\DatamanieWidget`.
3. V ozubeném kolečku vyber „Zastavit načítání“ a „Pokračovat v načítání“.
4. Zapni „Diagnostika → Zapisovat diagnostické výpisy“.
5. Zadej testovací neexistující číslo. Widget musí zůstat na ploše a nesmí zaměnit poslední známá data s jinou SIM.
6. Vrať původní číslo nebo vymaž pole pro automatické vyhledání; ověř úspěšné načtení.
7. Pro konzolový test ukonči běžnou aplikaci a spusť `run_debug.bat`.

---

## 1.1.1 - Validace dat a účtové relace (25. 12. 2026)

Dokončena implementace a cílená validace etapy CODE-01.

- Samostatný validační modul data_validation.py pro konfiguraci, účtová data a autorizaci relace.
- Rozlišení chybějících, platných, neúplných a nedostupných přihlašovacích údajů.
- Trvalá bezpečnostní blokace účtu, ověřované čištění relace a ochrana před použitím neplatných uložených dat.
- Kontrola výsledků pracovního vlákna, výběru účtu a ukládání nastavení.
- Bezpečné numerické výpočty, časové údaje a lokalizované chybové stavy.
- Dynamický celkový objem dat, výpustka u dlouhých hodnot a úplné hodnoty v tooltipech.
- Ověření všech sedmi podporovaných velikostí widgetu.

Výsledky: 830 kumulativních úspěšných validačních kontrol, 320 trvalých testů unittest a pět dalších regresních skriptů. Opakované regresní běhy nejsou započítány znovu.

Vizuálně ověřeny simulované objemy 100, 150 a 200 GB a extrémní konečné hodnoty. Nejde o ověření skutečných dodatečných datových balíčků O2.

Známá omezení jsou zaznamenána v KNOWN_ISSUES.md. Budoucí průzkum dokupování dat a schválené rozdělení komunikace a parseru jsou uvedeny v ROADMAP.md.

Následuje CODE-02: životní cyklus pracovního vlákna, generace požadavků a odmítání opožděných výsledků.

Release 1.1.1 zůstává pozastavena do dokončení auditu. Finální sestavení, instalační a provozní ověření nejsou tímto záznamem potvrzeny.

## 1.1.1 - CODE-02 (25. 12. 2026)

Dokončena implementace životního cyklu pracovního vlákna a kompletní regrese.

- Generace požadavků a kontrola identity odesílatele signálu.
- Odmítání opožděných, cizích a duplicitních výsledků a chyb.
- Opětovná autorizace relace před přijetím výsledku.
- Odložené obnovení aktualizace do bezpečného uvolnění původního vlákna.
- Bezpečné ukončení aplikace bez násilného ukončování vlákna.

990 kumulativních validačních kontrol, 348 trvalých testů unittest a pět dalších regresních skriptů. Kompletní regrese 10/10 souborů PASS. Opakované regrese nejsou započteny znovu.

GUI: 24/24 s nativním backendem Windows. Lifecycle: 28/28 s backendem offscreen. Podrobné výsledky jsou v TEST_REPORT.md.

Následuje CODE-03: časové limity a rušení síťových operací. Release 1.1.1 zůstává pozastavena.

## 2026-12-25 - CODE-03C

Implementace společného časového rozpočtu, kooperativního rušení operací a integrace autentizace byla dokončena na úrovni zdrojového kódu. Odesílání koncových signálů bylo sjednoceno a přesunuto za úklid prostředků.

Regrese: 451/451 permanentních unittest testů a 13/13 regresních souborů. Kumulativně 1114 úspěšných kontrol (1094 funkčních a 20 negativních statických bezpečnostních scénářů).

Formální uzavření CODE-03C čeká na kontrolu dokumentace. CODE-03D zůstává otevřená. Vydání 1.1.1 zůstává ve stavu HOLD.

### Formální uzavření CODE-03C - 2026-12-25

Dokumentační kontrola byla dokončena. CODE-03C je formálně uzavřena na úrovni zdrojového kódu. Historické výsledky zůstávají zachovány. Počítidlo validací zůstává 1114. Další etapou je CODE-03D. Vydání 1.1.1 zůstává ve stavu HOLD.

## 2026-12-25 - CODE-03D

Dokončena implementace a kompletní regrese ochrany síťových operací, klasifikace přechodných chyb a dočasného prodlužování intervalu aktualizace bez změny uložené preference.

Výsledky: 1417 kumulativních validací (1397 funkčních a 20 negativních statických bezpečnostních kontrol), 555/555 permanentních testů, 13/13 regresních souborů a integrita 19/19 souborů.

Původní regrese odhalila 46 chyb zastaralých testovacích fixtures. Opraveno sedm fixtures, zachováno všech 124 testovacích metod. Produkční kód se při opravě nezměnil. Opakovaná regrese není započítána znovu.

CODE-03D a celá etapa CODE-03 jsou formálně uzavřeny na úrovni zdrojového kódu. Následuje CODE-04. Vydání 1.1.1 zůstává ve stavu HOLD.

## 2026-12-25 - CODE-04

Odd\u011blen klient O2 a parser do samostatn\u00fdch modul\u016f. Zaveden explicitn\u00ed intern\u00ed datov\u00fd kontrakt a samostatn\u00e9 testy v\u00fdb\u011bru slu\u017eby. Zp\u0159\u00edsn\u011bna kontrola HTTPS origin\u016f a odm\u00edt\u00e1n\u00ed p\u0159esm\u011brovan\u00fdch API odpov\u011bd\u00ed a p\u0159\u00edm\u00fdch po\u017eadavk\u016f (SEC-03).

V\u00fdsledky: 1501 kumulativn\u00edch validac\u00ed (1481 funk\u010dn\u00edch a 20 negativn\u00edch statick\u00fdch bezpe\u010dnostn\u00edch kontrol), 639/639 permanentn\u00edch test\u016f, 15/15 regresn\u00edch soubor\u016f a integrita 32/32 soubor\u016f.

Ne\u00fasp\u011b\u0161n\u00e1 aplikace SEC-03 byla bezpe\u010dn\u011b vr\u00e1cena zp\u011bt. P\u0159\u00ed\u010dinou byla chybn\u00e1 interpretace stavov\u00e9ho v\u00fdstupu Gitu, nikoliv selh\u00e1n\u00ed produk\u010dn\u00edho k\u00f3du. Opakovan\u00e1 aplikace s p\u0159esn\u00fdm porovn\u00e1n\u00edm NUL odd\u011blen\u00fdch z\u00e1znam\u016f pro\u0161la. Opakovan\u00e9 regrese se nezapo\u010d\u00edt\u00e1vaj\u00ed znovu.

Kontrola integrace potvrdila nez\u00e1vislost modul\u016f a absenci cyklick\u00fdch statick\u00fdch import\u016f. Skute\u010dn\u00e9 sestaven\u00ed, \u017eiv\u00e1 komunikace O2 a vzd\u00e1len\u00e9 CI z\u016fst\u00e1vaj\u00ed neov\u011b\u0159en\u00e9. Vyd\u00e1n\u00ed 1.1.1 z\u016fst\u00e1v\u00e1 ve stavu HOLD.

Dokumenta\u010dn\u00ed kontrola byla dokon\u010dena. CODE-04 je form\u00e1ln\u011b uzav\u0159ena na \u00farovni zdrojov\u00e9ho k\u00f3du. Po\u010d\u00edtadla z\u016fst\u00e1vaj\u00ed 1501 validac\u00ed a 639 permanentn\u00edch test\u016f.

## 2026-12-25 - CODE-05

Izolovaný test reprodukoval zápis demo výjimky do simulovaného produkčního crash.log po obnovení cest. Oprava zachytává běžné výjimky z run_gui() uvnitř dočasného demo prostředí, zachovává návratový kód 1, obnovu cest a úklid. Negativní kontrola selhala na očekávané podmínce; opravená implementace prošla všemi čtyřmi scénáři.

Úplná regrese: 639/639 unittest metod, 5/5 skriptů, 15/15 souborů, 12,74 s. Kumulativně 1505 validací (1485 funkčních a 20 negativních statických bezpečnostních scénářů). Po dokumentační akceptaci je CODE-05 uzavřena na úrovni zdrojové implementace. Následuje CODE-06; SEC-04 a distribuční ověření zůstávají otevřené. Vydání 1.1.1 zůstává ve stavu HOLD.

## 2026-12-26 – CODE-06

Původní klasifikace podle podřetězců byla nahrazena sdíleným typovaným kontraktem 14 kategorií. Zachovány lokalizované popisky, ochrany životního cyklu workeru a nezávislá metadata pro přechodné chyby a backoff. Opraveno rozlišování potvrzeného nesouladu služby či telefonu od neúplných nebo neplatných dat a neznámých HTTP chyb.

Při integraci byly opraveny zastaralé testovací kontrakty a chybějící závislost izolovaného testu; GUI regrese následně prošla s nativním backendem Windows. Selhání přenosu ne-ASCII kotvy bylo opraveno bez změny produkce. Další cílená kontrola odhalila chybnou kategorii při shodném telefonu a odlišném produktu; po opravě prošlo 38/38 scénářů. Tři parserové testy byly sladěny s novým kontraktem, ostatních 41 zůstalo nezměněno. Historické neúspěchy jsou zaznamenány v TEST_REPORT.md.

Do stávajícího worker suite přibylo 23 metod (154 → 177), celkem 662 unittest metod. Po aplikaci typovaného kontraktu i následné úpravě nabídky prošlo 662/662 metod, 5/5 skriptů a 15/15 souborů. Nabídka ozubeného kolečka nyní nabízí příkaz Znovu vyhledat Datamanii bez zatržítka, nikoliv přepínač; telefonní filtr zůstává samostatný. Uživatel vizuální výsledek potvrdil.

Na zdrojové verzi byl uživatelem ověřen běžný živý provoz s existujícím účtem O2 včetně automatického vyhledání s telefonním filtrem i bez něj. Dva doložené úspěšné refreshe aktualizovaly cache a diagnostiku. Úplná autentizace od čistého stavu, více účtů, ruční výběr reference, všechny živé chyby a soukromí kompletních logů nebyly tímto prokázány. Náměty k průzkumu ručního výběru a času obnovení balíčku jsou v ROADMAP.md.

Kumulativně 1533 validací (1513 funkčních, 20 negativních statických bezpečnostních scénářů); konzervativně 28 nových samostatně doložených kontrol. Úplný rozpis a vyloučení opakovaných scénářů jsou v TEST_REPORT.md. Formální uzavření CODE-06 na úrovni zdrojové implementace čeká na řízenou aplikaci dokumentace CODE-06.7C. Další samostatný audit SEC-04; vydání 1.1.1 zůstává ve stavu HOLD.

## 2026-12-26 – SEC-04

Zaveden samostatný log_manager.py s typovanými událostmi, omezením velikosti, rotací, koordinací zápisů a čištěním protokolů. Doplněna lokalizovaná potvrzení a bezpečná inspekce cest včetně předků a opakované kontroly po potvrzení. LOG-11 odhalen při cílené kontrole přesměrování předka. Diagnostický režim záměrně zachovává vynucené logování.

Přidáno 35 metod správy protokolů a 12 metod inspekce. Linux: 709/709, Windows: 704/709 a pět NOT_RUN, obě platformy 16/16 regresních souborů. Windows junction: 18/18, 12 nativních dialogů, čtyři změny během potvrzení. Historické neúspěchy testovacích harnessů a opravy počítadel zachovány. Živá kontrola uživatelem 9/9, kontrola čerstvého vzorku diagnostiky PASS; nejde o úplný audit soukromí.

Konzervativní přírůstek 47 metod: celkem 1580 validací (1560 funkčních, 20 negativních statických), 709 permanentních metod. Neformální linuxový experiment není započítán. Formální uzavření SEC-04 čeká na akceptaci dokumentace; vydání HOLD.

### Formální uzavření SEC-04 - 2026-12-26

SEC-04 byla formálně uzavřena na úrovni zdrojové implementace manifestem SEC-04.10. Historické výsledky zůstávají zachovány. Uzavřeny jsou CODE-01 až CODE-06, SEC-03 a SEC-04, celkem 8/20 auditních nálezů.

## 2026-12-26 - DEP-01

Provedena inventura závislostí a expozice nativní zranitelnosti Qt CVE-2026-124650. Qt/PySide6 zůstává ve verzi 6.12.1. Centrální popisky a čtyři explicitní dialogy používají prostý text. Všech jedenáct míst nastavujících tooltip používá společnou funkci pro escapování textu.

Doplněno pět permanentních GUI metod a čtyři negativní statické scénáře. Původní regrese selhala ve dvou metodách kvůli chybějící funkci safe_tooltip v izolovaném testovacím prostoru. Testovací soubory byly obnoveny; následná oprava testu zachovala produkční kód a regrese prošla.

Windows: 714 metod, 709 PASS, pět NOT_RUN a šest historických záznamů skip. Nové přeskočené metody: 0. Linuxová regrese po změnách DEP-01 zatím nebyla provedena.

Konzervativní přírůstek devíti validací: pět funkčních a čtyři negativní statické. Celkem 1589 validací (1565 funkčních a 24 negativních statických), 714 permanentních metod.

Ochrana omezuje expozici na úrovni aplikace, neopravuje nativní knihovnu Qt. Načítání systémových písem a náhradních fontů zůstává možné. DEP-01 zůstává OPEN, uzavřeno 8/20 auditních nálezů. Vydání 1.1.1 zůstává HOLD.

## 2026-12-26 - DEP-02: eliminace Qt Network

Inventarizována existující neověřená distribuce:
906 souborů, 66 PE. Porovnáno 32 nativních souborů
PySide6 s instalovaným balíčkem a jeho záznamy RECORD;
všechny kontrolní součty souhlasily.

Statická analýza určila sedm komponent Qt Network
k odstranění. Izolované čisté sestavení
obsahovalo 322 souborů a 58 PE. Vyloučeno sedm komponent
Qt Network a dříve odstraněný softwarový
OpenGL renderer.

Funkčnost demo GUI byla pozorována. Dvě
živé aktualizace O2 uspěly s uloženým
profilem; nové přihlášení nebylo testováno.

Trvale upraveny DatamanieWidget.spec, verify_runtime.py a existující
test_security_regressions.py. Syntetická kontrola 13/13 PASS,
negativní mutace 6/6 odmítnuty očekávaným
mechanismem. Produkční aplikační kód
ani verze závislostí nebyly změněny.

Konzervativní přírůstek: šest negativních
statických validací. Celkem 1595 validací
(1565 funkčních, 30 negativních statických),
714 permanentních metod, 8/20 uzavřených nálezů.

DEP-01 a DEP-02 zůstávají OPEN. Audit zbývajících
nativních komponent a kontrola finálního instalátoru
nejsou dokončeny. Vydání 1.1.1 zůstává HOLD.

## 2026-12-26 - DEP-02: nativní původ a oprava licencí

Lokální původ ověřen porovnáním všech 58 nativních souborů:
35 shod s evidencí RECORD instalovaných balíčků,
21 shod s instalací CPythonu a dvě shody s manifestem
experimentálního sestavení. Nejde o nezávislé ověření
pravosti upstream binárních souborů.

Identifikovány verze běhových prostředí CPython, Node.js a Qt.
Přesné verze některých vestavěných knihoven zůstávají otevřené.

Doplněna chybějící licence MIT balíčku tomli 2.5.0.
Izolovaný sběr licencí zachoval 322 původních souborů
a vytvořil distribuci s 888 soubory. Trvalá oprava
a statická regrese prošly.

Tři nové negativní statické scénáře byly odmítnuty.
Celkem 1598 validací (1565 funkčních a 33 negativních
statických), 714 permanentních metod, 8/20 uzavřených nálezů.

DEP-01, DEP-02 a LIC-01 zůstávají OPEN.
Úplné licenční posouzení, kontrola bezpečnostních oznámení
a finálního instalátoru nejsou dokončeny.
Vydání 1.1.1 zůstává HOLD.


## DEP-02.C consolidation - souhrnná dokumentace

### DEP-02 - redukce obrazových pluginů

Z izolované distribuce bylo odstraněno sedm nepotřebných obrazových pluginů Qt: GIF, ICNS, JPEG, TGA, TIFF, WBMP a WebP.

Obě EXE prošla testem demo režimu. Debug EXE navíc dvakrát úspěšně načetlo spotřebu a kredit O2. Vizuální kontrola byla přijata.

Trvalý distribuční filtr, kontrola distribuce a sedm negativních regresních scénářů byly ověřeny v DEP-02.B-R4. Tři historická selhání testovací infrastruktury zůstávají zaznamenána.

Aktuální stav: 1605 validací (1565 funkčních a 40 negativních statických), 714 permanentních metod, 8/20 uzavřených nálezů.

Ověření finálního instalátoru a zbývající bezpečnostní a licenční mezery zůstávají otevřené. RELEASE HOLD.


## DEP-02.G - Final distribution evidence (2026-12-26)

Dokonceno overeni skutecneho obsahu instalatoru 1.1.1.
Vsech 881 souboru odpovida SHA-256 sestavene distribuce.
Overeno 51 nativnich souboru a absence 15 vyloucenych komponent.

Aktualizace existujici instalace stejne verze ve Windows
a nasledny live runtime prosly. Cista instalace, odinstalace
a aktualizace primo z 1.1.0 zatim nejsou overeny.

Linux X11/xcb: 714/714 metod, bez preskocenych testu.
Puvodni kontrola pokryti selhala kvuli primemu spusteni
test_o2_parser.py. Chybejicich 44 metod nasledne proslo
prostrednictvim unittest. Historicky FAIL zustava zachovan.

Oficialni SBOM CPythonu deklaruje libffi 3.4.4,
zlib-ng 2.2.5 a XZ 5.8.1.1. Nejde o nezavisle potvrzeni
presne korespondence zdrojovych kodu s binarkami.
Pouzitelnost CVE-2026-34743 zustava nevyresena.

Pocitadla: 1565 funkcnich + 40 negativnich statickych
validaci = 1605 celkem. Permanentni metody: 714.
Uzavrene auditni nalezy: 8/20.

DEP-01, DEP-02 a LIC-01 zustavaji OPEN. Release HOLD.


## DEP-02.H - Formal closure with notes (2026-12-26)

DEP-02 formalne uzavren s vyhradami (CLOSED_WITH_NOTES)
na zaklade vyslovneho rozhodnuti spravce projektu.

Inventarizace nativnich komponent, redukce distribuce,
overeni skutecneho obsahu instalatoru a regrese byly prijaty.

Zbyvajici bezpecnostni a licencni mezery nejsou prohlaseny
za odstranene. Pouzitelnost CVE-2026-34743 zustava nevyresena.
Uplnost bezpecnostniho prehledu, mapovani vlozenych knihoven
a nezavisle overeni jejich puvodu nejsou dolozeny.

DEP-01 a LIC-01 zustavaji OPEN.
Uzavrene auditni nalezy: 9/20.
Validace: 1605. Permanentni metody: 714.
Release HOLD.


## DEP-01.F - Formal closure with notes (2026-12-26)

DEP-01 formalne uzavren s vyhradami (CLOSED_WITH_NOTES)
na zaklade vyslovneho rozhodnuti spravce projektu.

Vsechna schvalena aplikacni opatreni ke snizeni rizika
CVE-2026-124650 byla implementovana a otestovana.

Nativni zranitelnost Qt 6.12.1 zustava neopravena.
Uplna nedosazitelnost zranitelneho kodu nebyla prokazana.
Nacitani instalovanych a nahradnich fontu zustava mozne.

Spravce projektu akceptuje zbyvajici riziko.
Vyhodnoceni kompatibilni opravene verze Qt/PySide zustava
budoucim ukolem. Aplikacni ochranna opatreni budou zachovana.

DEP-01 a DEP-02: CLOSED_WITH_NOTES.
LIC-01: OPEN.
Uzavrene auditni nalezy: 10/20.
Validace: 1605. Permanentni metody: 714.
Release HOLD.


## Uzavreni LIC-01 s poznamkami

Spravce schvalil uzavreni LIC-01 v minimalnim rozsahu.
Bylo doplneno devet licencnich a doprovodnych dokumentu.
Produkci kod ani zavislosti nebyly zmeneny.

Qt a PySide6 6.12.1 jsou distribuovany jako samostatne,
neupravene dynamicke knihovny. Tri nalezene nahradni DLL
jsou binarne identicke s distribuovanymi soubory.
Prakticky test upravene knihovny nebyl proveden.
Neni znam mechanismus aplikace blokujici kompatibilni vymenu.

Uplna pravni shoda ani uplna korespondence sestaveni
vsech vlozenych knihoven nebyla nezavisle overena.
Obsah noveho instalatoru bude overen pri dalsim sestaveni.

LIC-01: CLOSED_WITH_NOTES.
Uzavreno 11 z 20 nalezu.
1605 validaci, 714 permanentnich metod, bez novych validaci.
Release: HOLD.


## SEC-01.C - Uzavreni SEC-01 (2026-12-26)

SEC-01: CLOSED.

Explicitni Chromium sandbox a absence nebezpecneho fallbacku
byly overeny ve zdrojovem kodu. Nezavisle packaged runtime
testy na Windows 10 s Microsoft Edge prosly v headless
i visible rezimu, vcetne uspesneho nacteni dat O2.

Zachycene renderery mely untrusted integrity, restricted
token a aktivni AppContainer. Nebyly zachyceny argumenty
--no-sandbox ani --disable-gpu-sandbox.

Nejde o uplny audit izolace prohlizece nebo operacniho systemu.
Dukazy byly archivovany a jejich integrita overena.
Produkci kod ani zavislosti nebyly zmeneny.

SEC-05: kandidatni nalez tykajici se moznosti ulozeni hesla
v persistentnim profilu Edge. Skutecne ulozeni hesla nebylo
overeno. Samostatne vysetreni zustava otevrene.

Dokumentacni dluh pro DOC-02: KNOWN_ISSUES.md obsahuje
historicke stavy DEP-01 a DEP-02 vyzadujici aktualizaci.

Uzavreno 12 z 20 nalezu.
1567 funkcich a 40 negativnich statickych validaci.
Celkem 1607 validaci, 714 permanentnich metod.
Release: HOLD.

## SEC-02.F - Uzavreni SEC-02 a vyhodnoceni SEC-05 (2026-12-26)

SEC-02: CLOSED.
SEC-05: CLOSED, mimo puvodnich 20 nalezu.

Na Windows 10 byly overeny zakazane CLI operace,
odhlaseni, obnova prihlaseni, zmena prihlasovacich udaju
stejneho uctu a zotaveni po selhani resetu.
Blokace relace prezila restart aplikace.

Izolovany synteticky experiment potvrdil moznost ulozeni
hesla prohlizecem a ucinnost preference
credentials_enable_service=false.

Ochrana byla implementovana pred spustenim prohlizece.
Bylo pridano osm permanentnich testovacich metod.
Globalni politiky prohlizece ani sandbox nebyly zmeneny.

Cilene runtime overeni proslo na Windows 11 a Linuxu
ze zdrojoveho kodu a na Windows 10 z noveho instalatoru.
Ve vsech kontrolovanych aktivnich profilech bylo nalezeno
nula ulozenych prihlasovacich zaznamu.

Skutecne ulozeni hesla O2 pred opravou nebylo testovano.
Drive ulozena hesla nejsou automaticky odstranovana.

Bylo upraveno ceske a anglicke doporuceni pri chybe
prohlizece. Ctyri lokalizacni kontroly prosly.
Testovany instalator tuto posledni upravu jeste neobsahuje.

Linux: 722/722 metod pred lokalizacni upravou.
Windows 11: 722 metod, 716 PASS, 6 raw skips, 0 FAIL.

LINUX-GUI-01 byl zaznamenan do KNOWN_ISSUES.md.
Oprava zustava odlozena do budouciho vyvoje Linuxu.

Uzavreno 13 z 20 puvodnich nalezu.
1608 funkcnich a 40 negativnich statickych validaci.
Celkem 1648 validaci, 722 permanentnich metod.

Podrobnosti a omezeni: AUDIT.md a TEST_REPORT.md.
Dalsi etapa: DIST-01.
Release: HOLD.

### Konecne rozhodnuti spravce k SEC-05

Spravce dne 2026-12-26 schvalil uplne uzavreni
SEC-02 a SEC-05.

GitHub Releases API vykazalo nula stazeni instalatoru
verze 1.1.0. Instalace z jinych zdroju nejsou vylouceny.

Automaticka migrace historickych databazi hesel
ani dalsi ochrana proti rucni manipulaci s profilem
nebudou implementovany.

Standardni odhlaseni odstranuje aktivni profil.
Zdokumentovana omezeni zustavaji v platnosti.

SEC-05: CLOSED.


## TEST-01 - Finalni build a prakticka akceptace (2026-12-27)

Etapy A, B a C byly dokonceny.
Vyhodnoceni D.1 bylo schvaleno s poznamkami.

Finalni instalator byl vytvoren z kontrolovaneho snapshotu.
Integrita 885 souboru distribuce byla overena.
Prakticke overeni probehlo na Windows 11 a Windows 10.
Byla potvrzena funkcnost ziveho uctu O2, odhlaseni,
obnova spojeni, GUI, reinstalace a upgrade z verze 1.1.0.

Drive prijate automatizovane a bezpecnostni dukazy zustavaji
zachovany. Neprovedene scenare nejsou oznaceny jako PASS.

1648 funkcnich a 40 negativnich statickych validaci.
Celkem 1688 validaci, 732 permanentnich metod.
Finalni regrese: 726 PASS, 6 SKIP, 0 FAIL.
Doplnkove regresni skripty: 5/5 PASS.

Roadmapa 1.1.2 obsahuje ctyri schvalene pozadavky:
upravu dialogu odinstalace, klasifikaci sitovych chyb,
volbu automatickeho spousteni v instalatoru a systray ikonu.
Presne chovani systray ikony bude teprve definovano.

Podrobnosti: AUDIT.md, TEST_REPORT.md, KNOWN_ISSUES.md
a ROADMAP.md.

Formalni uzavreni TEST-01 zustava predmetem D.3.
Uzavreno 19/20 puvodnich nalezu.
Release: HOLD.
