# Uživatelský návod

Tento návod popisuje verzi 1.2.0 pro Windows a Linux Mint.
Dostupnost balíčků ověřte v [oficiálních vydáních](https://github.com/serafin88/datamanie-widget/releases).

## Podporovaná prostředí

- Windows 10 a Windows 11 x64.
- Linux Mint 27 Cinnamon X11, amd64.
- Linux Mint 27 Xfce X11, amd64.

Ostatní linuxové distribuce, Wayland a Chromium Snap
nejsou součástí schváleného rozsahu podpory.

## Instalace

### Windows

Nainstalujte stabilní verzi Microsoft Edge a Microsoft Visual C++
Redistributable x64 (14.51.36247 nebo novější) od
[Microsoftu](https://aka.ms/vc14/vc_redist.x64.exe).

Instalace Microsoft runtime může vyžadovat práva správce.
Instalátor widgetu jej neobsahuje.

Spusťte instalátor widgetu a vyberte jazyk.

Interaktivní průvodce instalací obsahuje stránku
**Bezpečnostní upozornění**, která vysvětluje absenci
digitálního podpisu, možná bezpečnostní upozornění Windows
a účel a omezení kontrolních součtů SHA-256.

Před pokračováním v instalaci si upozornění přečtěte.

Windows může zobrazit vlastní bezpečnostní upozornění
ještě před spuštěním instalátoru. Informační stránka
instalátoru nenahrazuje bezpečnostní kontroly Windows
ani neobchází bezpečnostní zásady.

Pokračujte průvodcem instalací a podle potřeby nastavte
automatické spouštění.

Spustitelné soubory pro Windows a instalátor vytvořené
projektem nejsou digitálně podepsané. Ověřte kontrolní
součty vydání.

Kvůli instalaci nevypínejte Windows Defender, SmartScreen
ani jiné bezpečnostní ochrany.

### Linux

Použijte nativní balíček DEB pro Linux Mint 27, amd64.

Před instalací ověřte kontrolní součet balíčku podle
důvěryhodných podkladů projektu.

Ověřený balíček nainstalujte prostřednictvím systémového
správce balíčků. APT může zajistit deklarované závislosti.

Aplikace vyžaduje systémový Python, Qt, Node.js a Chromium
spolu s dostupným systémovým úložištěm přihlašovacích údajů.

Viz úplné
[systémové požadavky pro Linux](../../packaging/linux/SYSTEM_REQUIREMENTS.md).

Doporučeným poskytovatelem úložiště je GNOME Keyring.
Při automatickém přihlášení nebo přihlášení otiskem prstu
může klíčenka zůstat zamčená.
Na výzvu pracovního prostředí ji odemkněte.

Widget nespouštějte jako root.

Při přechodu z vývojové instalace nejprve vypněte její
automatické spouštění.

## První spuštění a nastavení účtu

Spusťte Datamanie Widget z nabídky aplikací.

Otevřete menu ozubeným kolem a vyberte:

**Účet a služba > Nastavit e-mail / heslo…**

Zadejte e-mail a heslo svého účtu Moje O2.

Aplikace je určena pro předplacenou Datamanii 100 GB
s třicetidenním obdobím balíčku. Přihlášení e-mailem
a heslem bylo ověřeno na jednom účtu.

V případě potřeby použijte položku **Filtr telefonního čísla…**
pro výběr konkrétního českého telefonního čísla.

Prázdný filtr odstraní omezení podle telefonního čísla.
Položkou **Znovu vyhledat Datamanii** zopakujete vyhledání služby.

Před změnou nastavení účtu počkejte na dokončení načítání.

### Důležité upozornění

Datamanie Widget je neoficiální aplikace využívající webové rozhraní Moje O₂. Nadměrný počet požadavků nebo opakované neúspěšné pokusy o přihlášení mohou vést k vyžádání ručního ověření (CAPTCHA) nebo dočasnému zablokování přístupu ke službě Moje O₂, a to i při použití běžného webového prohlížeče.

### Opětovné spuštění průvodce

V nabídce Nastavení aplikace vyberte Průvodce nastavením…. Průvodce lze spustit znovu bez obnovení výchozího nastavení. Pokud nechcete pokračovat k nastavení účtu, zvolte Ne. Tato funkce není dostupná v demo režimu.

### Integrovaná nápověda

Položka Nápověda v nabídce widgetu otevře místní uživatelský návod ve výchozím webovém prohlížeči podle jazyka aplikace. Návod lze číst bez připojení k internetu a je dostupný také v demo režimu.

## Ovládání widgetu

Hlavní menu otevřete kliknutím na ozubené kolo.

Dostupné ovládací prvky zahrnují:

- Aktualizovat: vyžádá okamžitou aktualizaci.
- Interval aktualizace: 15, 30 nebo 60 minut (výchozí: 15 minut).
- Zastavit načítání / Pokračovat v načítání: řídí automatické aktualizace.
- Motiv: přepíná světlý a tmavý vzhled.
- Velikost widgetu: 50, 75, 100, 125, 150, 175 nebo 200 %.
- Jazyk: přepíná češtinu a angličtinu.
- Účet a služba: spravuje přihlášení a výběr služby.
- Nastavení aplikace: spravuje automatické spouštění a otevření složky nastavení.
- Diagnostika: zpřístupňuje diagnostické funkce.
- O aplikaci: zobrazí informace o aplikaci.
- Ukončit: ukončí aplikaci.

Dostupnost některých položek závisí na aktuálním stavu
aplikace a operačním systému.

## Oznamovací oblast

Ikona v oznamovací oblasti umožňuje přístup k widgetu,
i když je jeho hlavní okno skryté.

Pomocí menu ikony můžete widget skrýt nebo zobrazit.
Předvolba Skrýt widget řídí trvalé nastavení viditelnosti.

Skrytím widgetu nedochází k odhlášení ani ukončení aplikace.

Pokud potřebujete aplikaci úplně ukončit, zejména před
odinstalací, použijte položku **Ukončit**.

Na Linuxu je aktivace z oznamovací oblasti podporována
ve schválených prostředích Cinnamon a Xfce na X11.
Přidělení fokusu závisí na správci oken.

## Automatické spouštění

V nastavení aplikace použijte položku
**Spouštět automaticky po přihlášení**, pokud je dostupná.

Aplikace využívá nativní mechanismus automatického
spouštění aktuálního uživatele ve Windows nebo Linuxu.

Pokud stav automatického spouštění nelze ověřit,
vyřešte oznámený problém místo ručního vytváření
duplicitních položek automatického spouštění.

## Údaje o účtu

Widget zobrazuje dostupné údaje o spotřebě balíčku,
zbývajících datech, obnově balíčku a kreditu.

Standardní a bonusový kredit mohou být zobrazeny
samostatně, pokud jsou příslušné zůstatky dostupné.

Hvězdička u zobrazeného kreditu znamená,
že rozdělení kreditu není dostupné.

Chybějící údaj nelze považovat za nulový zůstatek.

Průměrná denní spotřeba se vztahuje k aktuálnímu
třicetidennímu období.

Po neúspěšné aktualizaci mohou zůstat zobrazeny dříve
načtené údaje. Kontrolujte stav a čas poslední aktualizace.

## Řešení problémů

| Stav nebo problém | Doporučený postup |
|---|---|
| Bez připojení | Zkontrolujte připojení k internetu. |
| O2 nedostupné nebo časový limit | Zkuste aktualizaci později. |
| Číslo nenalezeno | Zkontrolujte filtr telefonního čísla. |
| Datamanie nenalezena | Ověřte aktivní balíček v Moje O2. |
| Chybné přihlášení | Zkontrolujte e-mail a heslo. |
| Nedostupné úložiště hesel | Obnovte dostupnost systémového úložiště hesel. |
| Chyba prohlížeče | Ověřte instalaci podporovaného prohlížeče a přístup k profilu. |
| Vyžadováno ověření | Použijte test s viditelným prohlížečem v diagnostice. |
| Přístup zablokován | Zkuste aktualizaci až později. |
| Přihlášení odmítnuto | Ověřte přístup k účtu v Moje O2. |
| Relace blokována | Postupujte podle zobrazených pokynů. |

O2 může vyžadovat ruční ověření v prohlížeči.

Pokud aplikace tento postup doporučí, použijte
**Diagnostika > Spustit test s viditelným prohlížečem**.

Po zásahu ochrany přihlašování mohou být automatické
aktualizace pozastaveny. Postupujte podle zobrazených pokynů.

Neobcházejte sandbox prohlížeče, ochranu přihlašování
ani systémové úložiště přihlašovacích údajů.

Neoficiální rozhraní O2 se může bez upozornění změnit.

## Odinstalace

### Windows

Ukončete widget pomocí položky Ukončit.

Odinstalujte Datamanie Widget prostřednictvím seznamu
nainstalovaných aplikací Windows nebo registrovaného
odinstalačního programu.

Interaktivní odinstalátor nabízí možnost zachovat
nastavení widgetu pro případnou další instalaci.

Přihlašovací údaje, relace a uložená data účtu jsou
odstraněny bez ohledu na tuto volbu.

Pokud čištění selže, ukončete widget a odinstalaci zopakujte.

### Linux

Ukončete widget pomocí položky Ukončit a odemkněte
systémovou klíčenku.

Z nabídky aplikací spusťte
**Odinstalovat Datamanie Widget** nebo jako aktuální
uživatel grafické relace použijte příkaz:

    datamanie-widget --uninstall

Potvrzovací dialog nabízí:

- Zachovat nastavení.
- Odstranit vše.
- Zrušit.

Obě možnosti odstranění smažou uložené přihlašovací údaje,
relace prohlížeče, uložená data účtu a spravovanou
registraci automatického spouštění.

Při zachování nastavení zůstane pouze jazyk, motiv,
velikost widgetu, interval aktualizací a viditelnost widgetu.

Po úspěšném vyčištění uživatelských dat se otevře
systémový terminál pro potvrzení odstranění balíčku přes APT.

Odstranění balíčku může vyžadovat oprávnění správce.

**Zrušení odinstalace v terminálu neobnoví již odstraněná
uživatelská data.**

Pokud čištění selže, odstranění balíčku se nespustí.
Některá uživatelská data již mohla být odstraněna.

Je-li klíčenka zamčená, odemkněte ji a odinstalaci zopakujte.

Přímé odstranění balíčku přes APT, včetně operace purge,
neprovádí aplikační čištění uživatelských dat.

Grafická odinstalace čistí pouze data aktuálního uživatele.

Další informace:
[systémové požadavky pro Linux](../../packaging/linux/SYSTEM_REQUIREMENTS.md).

#### Systémové závislosti

Odinstalace Datamanie Widgetu automaticky neodstraňuje
systémové závislosti, a to ani při volbě úplného odstranění.

Python, Qt, Chromium, Node.js a další systémové balíčky
mohou využívat také jiné aplikace.

Odinstalační mechanismus proto používá parametr
`--no-auto-remove`.

Pokud chcete zjistit, které automaticky nainstalované
balíčky již systém nepotřebuje, použijte simulaci:

    apt-get -s autoremove

Tento příkaz žádné balíčky neodstraní.

Pokud jste seznam důkladně zkontrolovali a chcete
navržené balíčky skutečně odstranit, můžete použít:

    sudo apt autoremove

**Upozornění:** Tento příkaz se týká všech nepotřebných
automaticky nainstalovaných balíčků v systému, nikoliv
pouze závislostí Datamanie Widgetu.

Pokud si nejste jistí, ponechte systémové balíčky
nainstalované. Jejich odstranění není podmínkou
úspěšné odinstalace widgetu.

## Odhlášení a ochrana soukromí

Přihlašovací údaje jsou uloženy v systémovém úložišti přihlašovacích údajů, nikoli v souboru settings.json.

Pro odhlášení otevřete menu ozubeným kolem, vyberte odhlášení a potvrďte odstranění. Pokud probíhá načítání, počkejte na jeho dokončení.

Úspěšné odhlášení odstraní místní přihlašovací údaje, relaci a data účtu. Nastavení vzhledu a další uživatelské preference zůstávají zachovány. Odhlášení neruší všechny relace na serveru O2.

Pokud odstranění selže, další načítání je blokováno. Zkuste se znovu odhlásit.

## Diagnostika a sdílení dat

Profil prohlížeče a mezipaměť mohou obsahovat soukromé údaje účtu nebo relace.

Nezveřejňujte přihlašovací údaje, cookies, soubory HAR, nastavení, profil prohlížeče, mezipaměť ani protokoly.

Diagnostické chybové výstupy jsou sanitizovány, starší protokoly však nejsou automaticky zpětně sanitizovány. Diagnostické podklady před sdílením zkontrolujte a odstraňte citlivé údaje.

Protokoly lze vymazat prostřednictvím menu widgetu. Při chybě může být odstranění pouze částečné. Při dalším zápisu mohou vzniknout nové protokoly.

Další informace: [Bezpečnostní politika](../../SECURITY.md).
