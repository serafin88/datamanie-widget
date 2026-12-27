# Datamanie Widget

> [!CAUTION]
> **Datamanie Widget je neoficiální aplikace využívající webové rozhraní Moje O₂. Nadměrný počet požadavků nebo opakované neúspěšné pokusy o přihlášení mohou vést k vyžádání ručního ověření (CAPTCHA) nebo dočasnému zablokování přístupu ke službě Moje O₂, a to i při použití běžného webového prohlížeče.**

[English version](README.md)

Neoficiální widget pro českou O2 Datamanii 100 GB / 30 dní pro Windows. Přihlášení e-mailem a heslem bylo ověřeno na jednom účtu. Projekt je nezávislý a není podporován ani schválen společností O2.

![Světlý](docs/images/cs/widget-light.png) ![Tmavý](docs/images/cs/widget-dark.png)

## Stažení a instalace

**Aktuální vydání: [v1.1.1](https://github.com/serafin88/datamanie-widget/releases/tag/v1.1.1) – bezpečnostní a stabilizační aktualizace.**

Stáhněte instalační soubor pro Windows a ověřte jeho kontrolní součet SHA-256 podle souboru `SHA256SUMS.txt` přiloženého k vydání.

Požadavky:

- Windows 10 nebo Windows 11 x64.
- Stabilní verze Microsoft Edge.
- [Microsoft Visual C++ Redistributable x64](https://aka.ms/vc14/vc_redist.x64.exe) verze 14.51.36247 nebo novější.

Instalátor widgetu je určen pro aktuálního uživatele a neobsahuje Microsoft runtime. Instalace runtime může vyžadovat práva správce.

WebView2, Edge Beta, Dev ani Canary nejsou náhradou. Pokud Edge chybí, interaktivní instalace se zastaví a nabídne [oficiální stránku Microsoft Edge](https://www.microsoft.com/edge/download). Tichá instalace se zastaví bez otevření stránky.

Instalátor kontroluje existenci spustitelného souboru prohlížeče, nikoliv jeho funkčnost nebo schopnost spuštění.

Přihlašovací údaje O2 nastavte v menu widgetu.

## Bezpečnostní a stabilizační změny ve verzi 1.1.1

- Výslovně zapnutý Chromium sandbox pro prohlížeč spouštěný přes Playwright.
- Vylepšený reset účtu a relace, správa přihlašovacích údajů a odhlášení.
- Odstranění původních přepínačů příkazové správy účtu.
- Vylepšený životní cyklus požadavků, zpracování časových limitů a validace dat.
- Vylepšené diagnostické protokoly a ochrana soukromí.
- Řízené sestavení vydání a ověřování závislostí.
- Rozšířené automatické regresní testy a licenční dokumentace.

Podrobnosti obsahuje [seznam změn](CHANGELOG.md).

## Stav auditu a akceptace

Nápravný audit verze 1.1.1 byl formálně uzavřen 27. 12. 2026.

- Původní auditní nálezy: 20/20 uzavřeno.
- Finální akceptace zabalené aplikace (TEST-01): 17/17 etap uzavřeno se zdokumentovanými omezeními.
- Finální automatická regrese: 726 úspěšných, 6 přeskočených, 0 neúspěšných testů.
- Praktická akceptace na Windows 10 a Windows 11 provedena správcem projektu.

Uzavření neznamená, že byly provedeny všechny původně navržené testovací scénáře. Akceptovaná omezení zůstávají zdokumentována.

Jde o ověření správcem projektu, nikoliv o nový nezávislý bezpečnostní audit, komplexní posouzení zranitelností nativních komponent ani právní certifikaci souladu s licencemi.

Historické bezpečnostní upozornění a nezávislý statický audit verze 1.1.0 zůstávají dostupné v dokumentu [stav vydání 1.1.0](docs/RELEASE_STATUS_1.1.0.md). Uživatelům verze 1.1.0 doporučujeme aktualizaci.

## Digitální podpis a bezpečné stažení

Spustitelné soubory aplikace a instalátor vytvořené projektem **nejsou digitálně podepsané**. Důvěryhodné digitální podepisování je odloženo na neurčito. Správce projektu toto zbývající distribuční riziko akceptoval.

Nepodepsané soubory mohou vyvolat upozornění SmartScreen nebo být odmítnuty bezpečnostními zásadami vyžadujícími důvěryhodný podpis vydavatele.

Kontrolní součty SHA-256 a manifesty sestavení ověřují integritu, nikoliv totožnost vydavatele.

Stahujte pouze z oficiálních vydání projektu. Nevypínejte Windows Defender, SmartScreen ani jiné bezpečnostní ochrany kvůli instalaci.

## Známá omezení

- Přihlášení e-mailem a heslem bylo ověřeno na jednom účtu O2.
- Webové rozhraní O2 se může změnit.
- Linux není podporovanou platformou vydání.
- Bitová reprodukovatelnost sestavení nebyla prokázána.
- Další akceptovaná omezení auditu jsou zaznamenána v projektové dokumentaci.

Viz [známé problémy](docs/KNOWN_ISSUES.md) a [auditní dokumentace](docs/AUDIT.md).

## Dokumentace

- [Uživatelský návod](docs/cs/USER_GUIDE.md)
- [Sestavení](docs/BUILD.md)
- [Architektura](docs/ARCHITECTURE.md)
- [Bezpečnost a hlášení zranitelností](SECURITY.md)
- [Auditní dokumentace](docs/AUDIT.md)
- [Výsledky testování](docs/TEST_REPORT.md)
- [Přezkum vydání](docs/RELEASE_REVIEW.md)
- [Historický stav vydání 1.1.0](docs/RELEASE_STATUS_1.1.0.md)
- [Zdroje Qt/PySide](docs/QT_SOURCES.md)
- [Výměna LGPL knihoven](docs/LGPL_LIBRARY_REPLACEMENT.md)
- [Licence komponent třetích stran](THIRD_PARTY_NOTICES.md)
- [Známé problémy](docs/KNOWN_ISSUES.md)
- [Plán dalšího vývoje](docs/ROADMAP.md)
- [Seznam změn](CHANGELOG.md)
- [Licence MIT pro původní kód](LICENSE)
