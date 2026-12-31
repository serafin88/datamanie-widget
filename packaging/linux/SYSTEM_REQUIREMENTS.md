# Native Linux system requirements

## English

Supported target environments:
- Linux Mint 27 Cinnamon, X11, amd64.
- Linux Mint 27 Xfce, X11, amd64.

Version 1.3.0 support is subject to final practical acceptance testing.

Runtime requirements:
- Python 3.14 or later.
- System PySide6 / Qt Widgets 6.10.2 or later.
- Python keyring 25 or later, below 27.
- greenlet 3.1.1 or later, below 4.
- Node.js 20 or later.
- System Chromium 159 or later at /usr/bin/chromium.
- Qt X11 platform support, DejaVu Sans and xdg-utils.
- Available and unlocked system Secret Service credential storage.

The application does not bundle Chromium, Node.js, Python or Qt.
A compatible system browser is required.

The Chromium sandbox must remain enabled.
The application does not provide an unsandboxed fallback.

GNOME Keyring is the recommended credential storage provider.
Fingerprint authentication or automatic desktop login may leave
the credential store locked. The desktop environment may then
request the keyring password.

The application does not bypass credential storage protection
and does not provide a plaintext password storage fallback.

Dependency version constraints are distribution requirements.
They do not establish compatibility with every newer version.

Other Linux distributions and Wayland are outside the current
supported target matrix.

## Installation marker

Package configuration creates a fresh root-owned installation marker
at /var/lib/datamanie-widget/install-id, including on reinstall.
Package removal retains it; purge removes it. Maintainer scripts
do not start the widget or inspect user profiles. The installed widget
uses the marker to detect pending setup on manual launch.

## Migration from a development installation

Disable automatic startup in the development version before
switching to the installed DEB package.

The installed application uses /usr/bin/datamanie-widget.
An existing development startup entry is not automatically
rewritten or removed by the package installer.

Enable automatic startup again from the installed application
after the old development entry has been removed.



### Legacy profile directory permissions

The application may migrate an existing user-owned profile directory
from mode 0775 or 0770 to mode 0700 when the private-group eligibility
and directory identity checks succeed.

Other unsafe writable directory configurations are rejected.
The per-user runtime directory is not migrated.

If instance lock initialization fails, the application reports a
fixed diagnostic to standard error and attempts to display a graphical
warning in an eligible graphical session.

Do not run the widget as root to bypass a startup failure.
Successful permission migration does not establish historical
integrity of existing profile contents.

## Česky

### Identifikátor instalace

Konfigurace balíčku vytvoří nový identifikátor instalace vlastněný
uživatelem root v /var/lib/datamanie-widget/install-id, a to i při
přeinstalaci. Odstranění balíčku jej zachová, purge jej odstraní.
Instalační skripty nespouštějí widget ani neprocházejí uživatelské
profily. Instalovaný widget podle identifikátoru rozpozná nedokončené
nastavení při ručním spuštění.

Cílová podporovaná prostředí:
- Linux Mint 27 Cinnamon, X11, amd64.
- Linux Mint 27 Xfce, X11, amd64.

Podpora verze 1.3.0 je podmíněna závěrečným praktickým ověřením.

Systémové požadavky:
- Python 3.14 nebo novější.
- Systémové PySide6 / Qt Widgets 6.10.2 nebo novější.
- Python keyring od verze 25, nižší než 27.
- greenlet od verze 3.1.1, nižší než 4.
- Node.js 20 nebo novější.
- Systémové Chromium 159 nebo novější v /usr/bin/chromium.
- Podpora Qt X11, písmo DejaVu Sans a xdg-utils.
- Dostupné a odemčené systémové úložiště Secret Service.

Aplikace neobsahuje vlastní Chromium, Node.js, Python ani Qt.
Kompatibilní systémový prohlížeč je podmínkou provozu.

Sandbox Chromium musí zůstat aktivní.
Aplikace nenabízí náhradní spuštění bez sandboxu.

Doporučeným poskytovatelem úložiště je GNOME Keyring.
Při přihlášení otiskem prstu nebo automatickém přihlášení
může úložiště zůstat uzamčené. Pracovní prostředí potom
může vyžadovat zadání hesla ke klíčence.

Aplikace neobchází ochranu úložiště a nenabízí ukládání
hesel v otevřené textové podobě.

Verze závislostí jsou distribučními požadavky.
Nezaručují kompatibilitu se všemi novějšími verzemi.

Ostatní linuxové distribuce a Wayland nejsou součástí
aktuální cílové matice podpory.

## Přechod z vývojové instalace

Před přechodem na instalovaný balíček DEB vypněte
automatické spouštění ve vývojové verzi aplikace.

Nainstalovaná aplikace používá /usr/bin/datamanie-widget.
Instalátor balíčku existující vývojový záznam automatického
spouštění automaticky nepřepisuje ani neodstraňuje.

Po odstranění původního vývojového záznamu můžete automatické
spouštění znovu zapnout v nainstalované aplikaci.



### Oprávnění staršího uživatelského profilu

Aplikace může změnit oprávnění existujícího adresáře profilu
vlastněného aktuálním uživatelem z režimu 0775 nebo 0770 na 0700,
pokud uspějí kontroly soukromé skupiny a identity adresáře.

Ostatní nebezpečné konfigurace oprávnění k zápisu jsou odmítnuty.
Uživatelský runtime adresář tímto způsobem migrován není.

Při selhání inicializace zámku instance aplikace vypíše pevně
definovanou diagnostickou zprávu na standardní chybový výstup
a v odpovídající grafické relaci se pokusí zobrazit varování.

Nespouštějte widget jako root za účelem obejití chyby při spuštění.
Úspěšná migrace oprávnění nepotvrzuje historickou integritu
existujícího obsahu profilu.

## Native package uninstallation (English)

The installed native DEB package provides an application menu entry
named **Uninstall Datamanie Widget** and the equivalent command
`datamanie-widget --uninstall`.

Close the running widget before starting removal. Run the uninstaller
from the current user's graphical session, not as root.

The graphical removal procedure requires:

- An installed native Datamanie Widget DEB package.
- An available system credential storage service.
- A valid per-user `XDG_RUNTIME_DIR`.
- Executable `/usr/bin/sudo`, `/usr/bin/apt-get`,
  `/usr/bin/dpkg-query` and `/usr/bin/x-terminal-emulator`.
- A terminal emulator supporting `-e` with the command and its
  arguments passed separately.
- Authorization to remove the system package through APT.

These are requirements for the graphical removal procedure, not
additional mandatory dependencies for ordinary widget operation.

The removal dialog uses the saved widget language, with Czech as
the fallback. The application menu and terminal tools use their
respective desktop and system localization.

Both removal choices delete the current user's stored account
credentials, browser sessions, cached account data, diagnostic logs,
account-specific settings and managed automatic startup registration.

When retaining preferences, only language, theme, widget scale,
refresh interval, widget visibility, a complete validated position
and a verified startup recommendation are preserved. The registration
is removed; the wizard can offer the recommendation after reinstalling.

After successful user-data cleanup, the application launches
`sudo apt-get --no-auto-remove remove datamanie-widget` when
preferences are retained, or
`sudo apt-get --no-auto-remove purge datamanie-widget` otherwise.

APT may request administrator authorization and confirmation.
Cancelling or failing this operation after cleanup does not restore
deleted user data. Successful terminal launch is not confirmation
that the package has been removed.

Direct APT removal or purging does not perform application-level
cleanup of user profiles, credential stores or automatic startup
entries. The graphical procedure cleans only the current user's
data, not the profiles of other system users.

A non-sensitive runtime lock file may remain in the per-user runtime
directory until that directory is cleaned by the operating system.
Do not launch historical development versions during uninstallation.

### Credential storage and cleanup failures

Unlock the system credential store before starting uninstallation.
If credential deletion fails or absence cannot be confirmed,
package removal is not started. The persistent session reset
barrier is retained at these failure points.

Some user data or credentials may already have been removed.
Cleanup is not rolled back automatically. If the credential
store is locked, unlock it and retry the graphical procedure.

Credential deletion and verification failures produce fixed
standard-error diagnostics without exception contents or
credential values. No automatic retry or credential storage
protection bypass is provided.

The confirmation dialog and all uninstall warning dialogs use
the bundled application window icon.


## Odinstalace nativního balíčku (česky)

Nainstalovaný nativní balíček DEB poskytuje položku nabídky aplikací
**Odinstalovat Datamanie Widget** a odpovídající příkaz
`datamanie-widget --uninstall`.

Před odinstalací ukončete spuštěný widget. Odinstalační rozhraní
spouštějte z grafické relace aktuálního uživatele, nikoliv jako root.

Grafická odinstalace vyžaduje:

- Nainstalovaný nativní balíček DEB aplikace Datamanie Widget.
- Dostupnou systémovou službu pro ukládání přihlašovacích údajů.
- Platný uživatelský adresář `XDG_RUNTIME_DIR`.
- Spustitelné soubory `/usr/bin/sudo`, `/usr/bin/apt-get`,
  `/usr/bin/dpkg-query` a `/usr/bin/x-terminal-emulator`.
- Terminál podporující parametr `-e` s příkazem a jeho argumenty
  předávanými samostatně.
- Oprávnění k odstranění systémového balíčku prostřednictvím APT.

Jde o požadavky grafické odinstalace, nikoliv o další povinné
závislosti běžného provozu widgetu.

Odinstalační dialog používá uložený jazyk widgetu, případně výchozí
češtinu. Nabídka aplikací a terminálové nástroje respektují vlastní
jazykové nastavení desktopového prostředí a systému.

Obě možnosti odinstalace odstraní uložené přihlašovací údaje
aktuálního uživatele, relace prohlížeče, mezipaměť údajů o účtu,
diagnostické protokoly, nastavení konkrétního účtu a spravovanou
registraci automatického spouštění.

Při zachování nastavení zůstane pouze jazyk, motiv, velikost
widgetu, interval aktualizací, viditelnost, platná úplná pozice
a ověřené doporučení automatického spouštění. Registrace se
odstraní; průvodce může doporučení nabídnout po přeinstalaci.

Po úspěšném vyčištění uživatelských dat aplikace spustí
`sudo apt-get --no-auto-remove remove datamanie-widget`
při zachování nastavení, jinak
`sudo apt-get --no-auto-remove purge datamanie-widget`.

APT může vyžadovat oprávnění správce a potvrzení operace.
Zrušení nebo selhání této operace po vyčištění neobnoví odstraněná
uživatelská data. Úspěšné spuštění terminálu nepotvrzuje úspěšné
odstranění balíčku.

Přímé odstranění balíčku prostřednictvím APT, včetně operace purge,
neprovádí aplikační čištění uživatelských profilů, úložišť
přihlašovacích údajů ani položek automatického spouštění.
Grafická odinstalace čistí pouze data aktuálního uživatele,
nikoliv profily ostatních uživatelů systému.

V uživatelském runtime adresáři může zůstat necitlivý soubor
zámku až do vyčištění tohoto adresáře operačním systémem.
Během odinstalace nespouštějte historické vývojové verze aplikace.


### Úložiště přihlašovacích údajů a selhání čištění

Před zahájením odinstalace odemkněte systémovou klíčenku.
Pokud odstranění přihlašovacích údajů selže nebo nelze
potvrdit jejich nepřítomnost, odstranění balíčku se nespustí.
V těchto bodech selhání zůstává zachována trvalá bariéra
resetu relace.

Některá uživatelská data nebo přihlašovací údaje již mohou
být odstraněny. Čištění se automaticky nevrací zpět.
Je-li klíčenka zamčená, odemkněte ji a zopakujte grafickou
odinstalaci.

Selhání odstranění nebo ověření přihlašovacích údajů vypisuje
pevně definované diagnostické zprávy na standardní chybový
výstup bez obsahu výjimek a hodnot přihlašovacích údajů.
Aplikace operaci automaticky neopakuje ani neobchází ochranu
úložiště.

Potvrzovací dialog a všechny varovné dialogy odinstalace
používají ikonu aplikace.


## X11 notification-area activation

On Linux with the Qt xcb platform, explicit primary clicks on the
notification-area icon use an optional native XCB backend.
The Debian package declares libxcb1 as a runtime dependency.

The backend reads the EWMH active-window property and submits checked
activation, raise and map requests. It uses independent short-lived
connections, releases native replies and errors, and does not install
global X11 error handlers or invoke external activation utilities.

Window flags, workspace selection, persistent visibility preferences,
account state and automatic recovery remain unchanged.

Unsupported platforms and recoverable native failures retain the
original Qt behavior. Wayland-specific activation is not implemented.
Successful native requests do not guarantee that the window manager
grants focus. Synchronous native operations have no independent
timeout if the X server stops responding.

Practical candidate and installed-package tray activation testing
passed on Cinnamon X11. Practical installed-package tray
interaction also passed on Xfce X11 with dev9.
Final version 1.2.0 package acceptance remains separate.

## Aktivace widgetu z oznamovací oblasti na X11

Na Linuxu s platformou Qt xcb používá primární kliknutí na ikonu
v oznamovací oblasti volitelný nativní backend XCB. Balíček DEB
deklaruje závislost libxcb1.

Backend zjišťuje aktivní okno pomocí EWMH a odesílá kontrolované
požadavky na aktivaci, přenesení do popředí a zobrazení okna.
Používá samostatná krátkodobá spojení a uvolňuje nativní prostředky.

Nemění příznaky okna, pracovní plochu, uložené předvolby,
stav účtu ani automatickou obnovu widgetu.

Na ostatních platformách a při zachytitelné nativní chybě zůstává
původní chování Qt. Speciální aktivace pro Wayland není implementována.
Úspěšné odeslání požadavku nezaručuje přidělení fokusu správcem oken.
Při nereagujícím X serveru nemají synchronní operace vlastní timeout.

Praktické testy aktivace kandidáta i instalovaného balíčku
na Cinnamon X11 prošly. Praktické ověření ovládání widgetu
z oznamovací oblasti prošlo také na Xfce X11 s balíčkem dev9.
Závěrečná akceptace balíčku verze 1.2.0 zůstává samostatná.
