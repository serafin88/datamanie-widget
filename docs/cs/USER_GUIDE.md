# Uživatelský návod

Spusťte instalátor Windows, vyberte jazyk a v menu widgetu nastavte přihlašovací údaje. Vyžaduje Microsoft Edge.

Kliknutím na ozubené kolo otevřete menu: aktualizace, jazyk, motiv, velikost (50–200 %), interval (5–60 minut) a automatické spouštění. Odinstalujte přes aplikace Windows; lze zachovat motiv, velikost a interval. Při chybě ověřte připojení, Edge a přihlašovací údaje; neoficiální rozhraní O2 se může změnit. Diagnostika je v menu.


Požadavek Windows: nainstalujte Microsoft Visual C++ Redistributable x64 (14.51.36247 nebo novější) od [Microsoftu](https://aka.ms/vc14/vc_redist.x64.exe). Instalace může vyžadovat práva správce. Instalátor widgetu jej neobsahuje.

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
