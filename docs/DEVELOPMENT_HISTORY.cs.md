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
