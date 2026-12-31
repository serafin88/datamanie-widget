# Datamanie Widget

> [!CAUTION]
> **Datamanie Widget je neoficiální aplikace využívající webové rozhraní Moje O₂. Nadměrný počet požadavků nebo opakované neúspěšné pokusy o přihlášení mohou vést k vyžádání ručního ověření (CAPTCHA) nebo dočasnému zablokování přístupu ke službě Moje O₂, a to i při použití běžného webového prohlížeče.**

[English version](README.md)

Neoficiální widget pro českou O2 Datamanii 100 GB / 30 dní. Přihlášení e-mailem a heslem bylo ověřeno na jednom účtu. Projekt je nezávislý a není podporován ani schválen společností O2.

![Světlý](docs/images/cs/widget-light.png) ![Tmavý](docs/images/cs/widget-dark.png)

## Stažení a instalace

Soubory verze 1.3.0 vybírejte z [oficiálních vydání](https://github.com/serafin88/datamanie-widget/releases). Pokud zde verze není uvedena, není veřejně dostupná.
Před instalací porovnejte SHA-256 se zveřejněným součtem pro stejnou verzi a platformu.

- **Linux Mint 27 amd64** — pro Cinnamon nebo Xfce na X11 použijte `datamanie-widget_1.3.0_amd64.deb`.
  V adresáři se staženým souborem spusťte `sudo apt install ./datamanie-widget_1.3.0_amd64.deb`.
  Viz [požadavky a instalace](docs/cs/USER_GUIDE.md#linux).
- **Windows x64** — spusťte `DatamanieWidget-Setup-1.3.0.exe`.

### Windows

Požadavky:

- Windows 10 nebo Windows 11 x64.
- Stabilní verze Microsoft Edge.
- [Microsoft Visual C++ Redistributable x64](https://aka.ms/vc14/vc_redist.x64.exe) verze 14.51.36247 nebo novější.

Instalátor widgetu je určen pro aktuálního uživatele a neobsahuje Microsoft runtime. Instalace runtime může vyžadovat práva správce.

WebView2, Edge Beta, Dev ani Canary nejsou náhradou. Pokud Edge chybí, interaktivní instalace se zastaví a nabídne [oficiální stránku Microsoft Edge](https://www.microsoft.com/edge/download). Tichá instalace se zastaví bez otevření stránky.

Instalátor kontroluje existenci spustitelného souboru prohlížeče, nikoliv jeho funkčnost nebo schopnost spuštění.

Přihlašovací údaje O2 nastavte v menu widgetu.

## Verze 1.3.0

Vývoj funkcí verze 1.3.0 je uzavřen. Viz [záznam akceptace](docs/FINAL_ACCEPTANCE.md) a dostupnost v [oficiálních vydáních](https://github.com/serafin88/datamanie-widget/releases).

Schválené cílové platformy:

| Platforma | Architektura | Pracovní prostředí |
|---|---|---|
| Windows 10 | x64 | Nativní prostředí Windows |
| Windows 11 | x64 | Nativní prostředí Windows |
| Linux Mint 27 | amd64 | Cinnamon X11 |
| Linux Mint 27 | amd64 | Xfce X11 |

Novinky ve verzi 1.3.0:

- Průvodce prvním nastavením a volba zachování či obnovení předvoleb po instalaci.
- Aktualizovaný izolovaný demo režim se syntetickými údaji účtu (spusťte nainstalovaný widget s parametrem `--demo`; viz uživatelská příručka).
- Ochrana proti souběžnému spuštění a vylepšená migrace automatického spouštění.
- Jednotné ikony aplikace a aktualizovaná dvojjazyčná nápověda.

Dřívější vývojové změny zahrnují:

- Integraci do oznamovací oblasti.
- Vylepšené automatické spouštění a odinstalaci.
- Vylepšenou klasifikaci síťových chyb a chování aktualizací.
- Vylepšené zobrazení platnosti a kreditů účtu.
- Vylepšené přihlašování a správu životního cyklu přihlašovacích údajů.
- Nativní linuxový balíček DEB.

Instalátor pro Windows a balíček DEB verze 1.2.0 prošly [technickou akceptací](docs/BLOCK_C_ACCEPTANCE.md)
na příslušných cílových platformách. Nezávislý audit bezpečnosti
a předatelnosti projektu zůstal nedokončený.

### Požadavky pro Linux

- Python 3.14 nebo novější.
- Systémové PySide6 / Qt Widgets 6.10.2 nebo novější.
- Python keyring od verze 25, nižší než 27.
- greenlet od verze 3.1.1, nižší než 4.
- Node.js 20 nebo novější.
- Systémové Chromium 159 nebo novější.
- Dostupné a odemčené systémové úložiště Secret Service.

Doporučeným poskytovatelem úložiště je GNOME Keyring.
Při automatickém přihlášení nebo přihlášení otiskem prstu
může úložiště zůstat uzamčené.

Sandbox Chromium je povinný. Aplikace nenabízí spuštění
prohlížeče bez sandboxu ani ukládání hesel v otevřené textové podobě.

Ostatní linuxové distribuce, Wayland, Chromium Snap a balíčky RPM
nejsou součástí schváleného rozsahu podpory.

Minimální verze závislostí nezaručují kompatibilitu se všemi
jejich novějšími verzemi.

Podrobné požadavky na instalaci, integraci do pracovního prostředí
a odinstalaci obsahují [systémové požadavky pro Linux](packaging/linux/SYSTEM_REQUIREMENTS.md).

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
- Dvě sestavení DEB ve stejném prostředí byla bajtově shodná. Reprodukovatelnost mezi prostředími ani u Windows nebyla prokázána.
- Další akceptovaná omezení auditu jsou zaznamenána v projektové dokumentaci.

Viz [známé problémy](docs/KNOWN_ISSUES.md) a [auditní dokumentace](docs/AUDIT.md).

## Dokumentace

- [Uživatelský návod](docs/cs/USER_GUIDE.md)
- [Sestavení](docs/BUILD.md)
- [Architektura](docs/ARCHITECTURE.md)
- [Systémové požadavky pro Linux](packaging/linux/SYSTEM_REQUIREMENTS.md)
- [Pravidla linuxové distribuce](packaging/linux/DISTRIBUTION_POLICY.md)
- [Ověření linuxových komponent](packaging/linux/PAYLOAD_VERIFICATION.md)
- [Licence linuxových komponent třetích stran](packaging/linux/THIRD_PARTY_NOTICES_LINUX.md)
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
