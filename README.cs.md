# Datamanie Widget

[English version](README.md)

Neoficiální widget pro českou O2 Datamanii 100 GB / 30 dní pro Windows. Přihlášení e-mailem a heslem bylo ověřeno na jednom účtu. Projekt je nezávislý a není podporován ani schválen společností O2.

![Světlý](docs/images/cs/widget-light.png) ![Tmavý](docs/images/cs/widget-dark.png)

## Stažení a instalace

**Poslední veřejné vydání: [v1.1.0 (24. 12. 2026)](https://github.com/serafin88/datamanie-widget/releases/tag/v1.1.0).** Instalační soubor pro Windows ověřte proti `SHA256SUMS.txt` přiloženému k vydání. Součástí vydání jsou také čtyři archivy zdrojů Qt/PySide a soubor s jejich kontrolními součty.

Požadavky: Windows 10/11 x64, Microsoft Edge a [Microsoft Visual C++ Redistributable x64](https://aka.ms/vc14/vc_redist.x64.exe) verze 14.51.36247 nebo novější. Instalace runtime může vyžadovat práva správce; samotný instalátor widgetu jej neobsahuje a běží bez administrátorských práv. Přihlašovací údaje nastavujte v menu widgetu.

## Bezpečnost a stav vydání

**Bezpečnostní upozornění — 24. 12. 2026:** Nezávislý *statický* audit verze 1.1.0 skončil **CONDITIONAL PASS** (72/100) s 19 otevřenými nálezy, z toho jedním HIGH: prohlížeč spouštěný přes Playwright nemá výslovně zapnutý Chromium sandbox. Alternativní příkazová správa účtu může obejít reset relace prováděný v GUI. Žádný z těchto nálezů nedokazuje únik přihlašovacích údajů. Oba mají přednost v opravné verzi 1.1.1; zveřejněný instalátor 1.1.0 zatím opraven není. Pro změnu účtu a odhlášení používejte GUI, nikoliv přepínače `--setup` a `--clear-credentials`. V prostředí s vyššími bezpečnostními nároky zvažte vyčkání na opravnou verzi.

Instalátor **není digitálně podepsaný**. SHA-256 ověřuje integritu, nikoliv totožnost vydavatele. Stahujte pouze z oficiálního odkazu výše a nevypínejte bezpečnostní ochranu Windows.

Při následné kontrole správce projektu bylo z instalátoru extrahováno 902 souborů, z toho 66 PE souborů (3 EXE, 35 DLL a 28 PYD); u všech 66 byly vypočteny SHA-256. Podpisové řetězce Authenticode byly ověřeny u vybraných komponent Qt, OpenSSL a Node.js; časová razítka také u souborů OpenSSL a Node.js. Jde o dodatečné ověření správcem, **nikoliv o nezávislý audit**. Úplná kontrola zranitelností nativních komponent, přesná shoda LGPL zdrojů a praktická výměna knihoven zůstávají otevřené. Nejde o prokázané porušení licence ani dokončený bezpečnostní audit binárky.

Funkční provoz na Windows 10/11 ověřoval autor, nikoliv nezávislý auditor na vydané binárce. Linux není podporován. Rozhraní O2 se může změnit.

## Stav vývoje: v1.1.1

Verze 1.1.1 je dosud nevydaná bezpečnostní a stabilizační
aktualizace. Nálezy týkající se sandboxu Chromium a resetu
účtu a relace byly ve vývojovém kódu napraveny a ověřeny
správcem projektu. Tyto změny neupravují zveřejněný
instalátor verze 1.1.0.

Ověřování nativních závislostí, licencí a řízeného
sestavení verze 1.1.1 výrazně pokročilo. Evidenci a zbývající
omezení popisuje auditní dokumentace. Nejde o nový
nezávislý bezpečnostní audit ani o komplexní právní
certifikaci souladu s licencemi.

Finální akceptace zabalené aplikace a schválení vydání
dosud neproběhly. Verze 1.1.1 zde není nabízena ke stažení.

## Požadavky instalátoru verze 1.1.1

Instalátor vyžaduje stabilní verzi Microsoft Edge a
Microsoft Visual C++ Redistributable x64 verze 14.51.36247
nebo novější.

WebView2, Edge Beta, Dev ani Canary nejsou náhradou.
Pokud Edge chybí, interaktivní instalace se zastaví
a nabídne [oficiální stránku Microsoft Edge](https://www.microsoft.com/edge/download).
Tichá instalace se zastaví bez otevření stránky.

Instalátor kontroluje existenci spustitelného souboru
prohlížeče, nikoliv jeho funkčnost nebo schopnost spuštění.

## Stav digitálního podpisu

Důvěryhodné digitální podepisování spustitelných souborů
aplikace a instalátoru je odloženo na neurčito.
Správce projektu toto zbýkající distribuční riziko akceptoval.

Nepodepsané soubory mohou vyvolat upozornění SmartScreen
nebo být odmítnuty bezpečnostními zásadami vyžadujícími
důvěryhodný podpis vydavatele. Kontrolní součty SHA-256
ani manifesty sestavení neověřují totožnost vydavatele.

Stahujte pouze z oficiálních vydání projektu.
Nevypínejte Windows Defender, SmartScreen ani jiné
bezpečnostní ochrany kvůli instalaci.

Viz [auditní dokumentace](docs/AUDIT.md) a
[známá omezení](docs/KNOWN_ISSUES.md).

## Dokumentace

- [Uživatelský návod](docs/cs/USER_GUIDE.md)
- [Sestavení](docs/BUILD.md)
- [Architektura](docs/ARCHITECTURE.md)
- [Bezpečnost a hlášení zranitelností](SECURITY.md)
- [Stav vydání a otevřené nálezy](docs/RELEASE_STATUS_1.1.0.md)
- [Zdroje Qt/PySide](docs/QT_SOURCES.md)
- [Výměna LGPL knihoven](docs/LGPL_LIBRARY_REPLACEMENT.md)
- [Seznam změn](CHANGELOG.md)
- [Licence MIT pro původní kód](LICENSE)
