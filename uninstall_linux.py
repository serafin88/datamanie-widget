"""Native Linux uninstall frontend using standard APT commands."""

import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox


# Fixed native paths and package identity avoid shell expansion
# and PATH-based selection of the removal executables.
PACKAGE = "datamanie-widget"
TERMINAL = "/usr/bin/x-terminal-emulator"
SUDO = "/usr/bin/sudo"
APT = "/usr/bin/apt-get"
DPKG_QUERY = "/usr/bin/dpkg-query"
INSTALL_ROOT = Path("/usr/lib/datamanie-widget")


# Keep both languages aligned, especially the irreversible-cleanup
# warning and the distinction between cleanup and package removal.
MESSAGES = {
    "cs": {
        "title": "Odinstalace Datamanie Widget",
        "question": (
            "Chcete zachovat nastavení widgetu "
            "pro případnou další instalaci?"
        ),
        "details": (
            "Přihlašovací údaje, relace, uložená data "
            "a automatické spouštění budou odstraněny "
            "v obou případech.\n\n"
            "Poté se otevře systémový terminál "
            "pro potvrzení odinstalace balíčku. "
            "Pokud odinstalaci v terminálu zrušíte, "
            "odstraněná uživatelská data již nelze obnovit."
        ),
        "keep": "Zachovat nastavení",
        "remove": "Odstranit vše",
        "cancel": "Zrušit",
        "unavailable": (
            "Systémová odinstalace není v tomto "
            "prostředí dostupná. "
            "Uživatelská data nebyla odstraněna."
        ),
        "busy": (
            "Widget je spuštěný. "
            "Ukončete jej a spusťte odinstalaci znovu."
        ),
        "cleanup_failed": (
            "Čištění uživatelských dat se nezdařilo. "
            "Odinstalace balíčku nebyla spuštěna. "
            "Některá data již mohla být odstraněna.\n\n"
            'Pokud je systémová klíčenka zamčená, odemkněte ji před dalším pokusem.'
        ),
        "launch_failed": (
            "Uživatelská data byla vyčištěna, "
            "ale systémový terminál se nepodařilo spustit. "
            "Dokončete odinstalaci příkazem:"
        ),
    },
    "en": {
        "title": "Uninstall Datamanie Widget",
        "question": (
            "Would you like to keep the widget settings "
            "for a possible future installation?"
        ),
        "details": (
            "Credentials, sessions, cached data and "
            "automatic startup will be removed in both cases.\n\n"
            "A system terminal will then open to confirm "
            "package removal. If you cancel package removal "
            "in the terminal, deleted user data cannot "
            "be restored."
        ),
        "keep": "Keep settings",
        "remove": "Remove everything",
        "cancel": "Cancel",
        "unavailable": (
            "System uninstall is unavailable in this "
            "environment. User data has not been removed."
        ),
        "busy": (
            "The widget is running. "
            "Close it and retry uninstall."
        ),
        "cleanup_failed": (
            "User data cleanup failed. Package removal "
            "has not been started. Some user data "
            "may already have been removed.\n\n"
            'If the system keyring is locked, unlock it before retrying.'
        ),
        "launch_failed": (
            "User data cleanup completed, but the "
            "system terminal could not be started. "
            "Complete uninstall using this command:"
        ),
    },
}


def removal_command(keep_preferences):
    """Return a fixed APT command without automatic dependency removal."""
    # APT operates on the system package. User preference retention
    # is implemented separately by the application cleanup callback.
    action = "remove" if keep_preferences else "purge"
    return [
        SUDO,
        APT,
        "--no-auto-remove",
        action,
        PACKAGE,
    ]


def environment_supported():
    """Check the installed native environment before destructive actions."""
    if sys.platform != "linux":
        return False

    if os.getuid() == 0 or os.geteuid() != os.getuid():
        return False

    if Path("/.flatpak-info").exists():
        return False

    # Development copies must not initiate removal of the installed
    # package or use this frontend to delete live account data.
    if Path(__file__).resolve().parent != INSTALL_ROOT:
        return False

    # Executable availability is a prerequisite, not proof of sudo
    # authorization or terminal argument compatibility.
    for name in (TERMINAL, SUDO, APT, DPKG_QUERY):
        path = Path(name)
        if not path.is_file() or not os.access(path, os.X_OK):
            return False

    try:
        # Confirm installed package state without invoking APT or
        # requesting elevated privileges. Bound the query duration.
        result = subprocess.run(
            [
                DPKG_QUERY,
                "-W",
                "-f=${Status}",
                PACKAGE,
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False

    return (
        result.returncode == 0
        and result.stdout.strip() == "install ok installed"
    )


def choose_preferences(messages):
    """Return True to keep preferences, False to remove all, or None."""
    dialog = QMessageBox()
    # Use the same bundled window icon as the main widget.
    dialog.setWindowIcon(
        QIcon(str(Path(__file__).resolve().with_name(
            "DatamanieWidget.ico"
        )))
    )
    dialog.setIcon(QMessageBox.Icon.Question)
    dialog.setWindowTitle(messages["title"])
    dialog.setText(messages["question"])
    dialog.setInformativeText(messages["details"])

    keep = dialog.addButton(
        messages["keep"],
        QMessageBox.ButtonRole.AcceptRole,
    )
    remove = dialog.addButton(
        messages["remove"],
        QMessageBox.ButtonRole.DestructiveRole,
    )
    cancel = dialog.addButton(
        messages["cancel"],
        QMessageBox.ButtonRole.RejectRole,
    )

    # Neither Enter on the default button nor Escape should select
    # a destructive action without an explicit user choice.
    dialog.setDefaultButton(cancel)
    dialog.setEscapeButton(cancel)
    dialog.exec()

    clicked = dialog.clickedButton()

    if clicked is keep:
        return True
    if clicked is remove:
        return False
    return None


def launch_removal(keep_preferences):
    """Start the standard interactive package manager without a shell."""
    # Pass separate arguments without a shell. The terminal owns
    # interactive authorization and confirmation; this process
    # neither supplies a password nor waits for APT completion.
    return subprocess.Popen(
        [
            TERMINAL,
            "-e",
            *removal_command(keep_preferences),
        ],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def show_uninstall_warning(parent, title, message):
    """Show a warning with the bundled application window icon."""
    dialog = QMessageBox(parent)
    dialog.setWindowIcon(
        QIcon(str(Path(__file__).resolve().with_name(
            "DatamanieWidget.ico"
        )))
    )
    dialog.setIcon(QMessageBox.Icon.Warning)
    dialog.setWindowTitle(title)
    dialog.setText(message)
    dialog.setStandardButtons(QMessageBox.StandardButton.Ok)
    dialog.exec()


def run_uninstall(cleanup, language):
    """Confirm and clean user data before launching package removal."""
    # Return 0 for dialog cancellation or successful terminal launch,
    # 2 for a busy widget, and 1 for environment or launch failures.
    # Other nonzero cleanup results are propagated unchanged.
    messages = MESSAGES.get(language, MESSAGES["cs"])

    # Never initialize a privileged or unsupported GUI.
    if sys.platform != "linux":
        return 1
    if os.getuid() == 0 or os.geteuid() != os.getuid():
        return 1

    # Keep a reference to a locally created QApplication for the
    # complete lifetime of the modal removal workflow.
    qt = QApplication.instance()
    if qt is None:
        qt = QApplication([])

    if not environment_supported():
        show_uninstall_warning(
            None, messages["title"], messages["unavailable"]
        )
        return 1

    choice = choose_preferences(messages)

    if choice is None:
        return 0

    # Clean credentials and profile data as the current user before
    # requesting package-manager privileges. Partial cleanup cannot
    # be rolled back by cancelling the later APT operation.
    result = cleanup(keep_preferences=choice)

    if result != 0:
        show_uninstall_warning(
            None,
            messages["title"],
            messages["busy"] if result == 2
            else messages["cleanup_failed"],
        )
        return result

    try:
        # Cleanup has already released its instance locks. This is
        # not an atomic transaction spanning profile and package removal.
        launch_removal(choice)
    except OSError:
        show_uninstall_warning(
            None,
            messages["title"],
            messages["launch_failed"]
            + "\n\n"
            + " ".join(removal_command(choice)),
        )
        return 1

    # Starting the terminal does not prove package removal succeeded.
    return 0
