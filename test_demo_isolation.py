"""Runtime regression tests for CODE-05 demo isolation."""
import sys
from pathlib import Path
from contextlib import ExitStack, redirect_stderr
from io import StringIO
from unittest.mock import patch
import app
import o2_client

def check_rediscovery_menu():
    # Exercise the actual account menu block without accessing live accounts.
    import ast
    from pathlib import Path
    from types import SimpleNamespace
    from translations_en import EN
    tree = ast.parse(Path(app.__file__).read_bytes())
    method, = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == 'open_menu']
    label = 'Znovu vyhledat Datamanii'
    blocks = [node for node in ast.walk(method) if isinstance(node, ast.If) and ast.unparse(node.test) == 'not self.demo' and any(isinstance(item, ast.Constant) and item.value == label for item in ast.walk(node))]
    assert len(blocks) == 1
    program = compile(ast.Module(body=blocks, type_ignores=[]), '<account-menu-test>', 'exec')
    assert EN.get(label) == 'Rediscover Datamanie'
    assert 'Vyhledat Datamanii automaticky' not in EN
    def walk_actions(menu, parents=()):
        """Yield actions together with their containing submenu path."""
        for action in menu.actions():
            yield parents, action
            submenu = action.menu()
            if submenu is not None:
                yield from walk_actions(
                    submenu, parents + (action.text(),)
                )

    for language in ('cs', 'en'):
        calls = []
        def callback(*args): calls.append('rediscover')
        def forbidden(*args): raise AssertionError('Unexpected account action')
        translate = (lambda text: EN.get(text, text)) if language == 'en' else (lambda text: text)
        for demo in (False, True):
            menu = app.QMenu()
            try:
                widget = SimpleNamespace(demo=demo, settings={'dashboard_ref': 'auto'}, enable_autodetect=callback, edit_phone=forbidden, edit_credentials=forbidden, logout=forbidden, refresh_visible=forbidden)
                exec(program, {'self': widget, 'menu': menu, 'tr': translate})
                matches = [
                    (parents, action)
                    for parents, action in walk_actions(menu)
                    if action.text() == translate(label)
                ]
                actions = [action for parents, action in matches]
                if demo:
                    assert not actions
                else:
                    assert len(actions) == 1
                    assert matches[0][0] == (
                        translate('Účet a služba'),
                    )
                    assert actions[0].isEnabled()
                    assert not actions[0].isCheckable()
                    actions[0].trigger()
                    assert calls == ['rediscover']
            finally:
                menu.deleteLater()
        print('PASS: rediscovery command', language)

def test_demo():
    original = app.ROOT, app.CONFIG, app.CACHE
    forbidden = ('credential_state', "get_credentials", "save_credentials", "clear_credentials", "configure_credentials", "login_automatically", "set_windows_startup", "windows_startup_enabled", "startup_supported", "startup_enabled", "set_startup", "FetchThread")
    captured = []
    # Capture actual Qt menu actions without entering a blocking menu event loop.
    class TestMenu(app.QMenu):
        def exec(self, *args):
            def walk(menu):
                for action in menu.actions():
                    if not action.isSeparator(): yield action.text()
                    if action.menu(): yield from walk(action.menu())
            captured.append(list(walk(self)))
    def run(args):
        assert args.demo
        assert app.ROOT != original[0]
        assert app.CONFIG.parent == app.CACHE.parent == app.ROOT
        run.root = app.ROOT
        qt = app.QApplication.instance() or app.QApplication([])
        check_rediscovery_menu()
        with ExitStack() as stack:
            # Fail immediately if demo mode attempts any sensitive operation.
            mocks = [stack.enter_context(patch.object(app, name, side_effect=AssertionError(name))) for name in forbidden]
            mocks.extend(stack.enter_context(patch.object(o2_client, name, side_effect=AssertionError(name))) for name in ("fetch_account_data", "get_credentials", "login_automatically"))
            mocks.append(stack.enter_context(patch.object(app, "fetch_account_data", side_effect=AssertionError("fetch_account_data"))))
            mocks.append(stack.enter_context(patch.object(app.subprocess, "Popen", side_effect=AssertionError("Popen"))))
            stack.enter_context(patch.object(app, "QMenu", TestMenu))
            w = app.Widget(True)
            try:
                assert w.values == dict(remaining_gb=33.3, total_gb=100, credit=333, bonus_credit=33, expiry="3.3.3333", updated_at=None, phone="999 333 333")
                assert not w.timer.isActive()
                for name in ("begin_session_reset", "logout", "enable_autodetect", "edit_phone", "first_run_guide", "edit_credentials", "refresh_visible", "refresh"):
                    getattr(w, name)()
                w.finish_session_reset('missing')
                w.finish_session_reset('present')
                w.toggle_startup(True)
                w.switch_variant(True)
                w.set_theme("dark")
                forbidden_labels = ["Znovu vyhledat Datamanii", "Filtr telefonn\u00edho \u010d\u00edsla\u2026", "Nastavit e-mail / heslo\u2026", "Odhl\u00e1sit se\u2026", "Spustit test s viditeln\u00fdm Edge", "Spou\u0161t\u011bt automaticky s Windows", "Spouštět automaticky po přihlášení", "P\u0159epnout do b\u011b\u017en\u00e9ho re\u017eimu", "Spustit diagnostickou konzoli"]
                for language in ("cs", "en"):
                    w.change_language(language)
                    captured.clear()
                    w.open_menu()
                    assert len(captured) == 1, "Menu not captured"
                    labels = captured[0]
                    assert not any(app.tr(text) in labels for text in forbidden_labels)
                    assert app.tr("O aplikaci") in labels
                    assert app.tr("Ukon\u010dit") in labels
                    print("PASS: demo menu", language)
                saved, status = app.read_json_object(app.CONFIG)
                assert status == 'ok'
                assert saved["theme"] == "dark"
                assert saved["language"] == "en"
                assert w.values == dict(remaining_gb=33.3, total_gb=100, credit=333, bonus_credit=33, expiry="3.3.3333", updated_at=None, phone="999 333 333")
            finally:
                w.close()
            for mock in mocks: mock.assert_not_called()
        return 0
    with patch.object(sys, "argv", ["app.py", "--demo"]), patch.object(app, "run_gui", side_effect=run):
        assert app.main() == 0
    assert (app.ROOT, app.CONFIG, app.CACHE) == original
    assert not run.root.exists()
    print("PASS: demo isolation and temporary directory cleanup")

def test_cli():
    cases = [("--visible-browser",), ("--install-startup",), ("--remove-startup",), ("--uninstall-cleanup",), ("--keep-preferences",), ("--handoff-from", "123")]
    with ExitStack() as stack:
        mocks = [stack.enter_context(patch.object(app, name, side_effect=AssertionError(name))) for name in ("set_windows_startup", "set_startup", "uninstall_cleanup", "await_previous_instance", "run_gui", "get_credentials", "clear_credentials")]
        for flags in cases:
            with patch.object(sys, "argv", ["app.py", "--demo", *flags]), redirect_stderr(StringIO()):
                try:
                    app.main()
                except SystemExit as exc:
                    assert exc.code == 2, flags
                else:
                    raise AssertionError(flags)
            print("PASS: rejected", " ".join(flags))
        for mock in mocks: mock.assert_not_called()

def test_crash_isolation():
    # Exercise the actual entry point and crash hook in isolated child processes.
    import json
    import os
    import subprocess
    import tempfile
    child = r'''
import atexit
import json
import sys
from pathlib import Path
import app
base = Path(sys.argv[1])
demo = sys.argv[2] == "demo"
failure = sys.argv[3] == "failure"
app.ROOT = base / "fake-live"
app.CONFIG = app.ROOT / "settings.json"
app.CACHE = app.ROOT / "last_data.json"
original = app.ROOT, app.CONFIG, app.CACHE
evidence = {"reports": []}
actual_report = app._report_uncaught
def report(exc_type, exc, tb):
    actual_report(exc_type, exc, tb)
    log = app.ROOT / "crash.log"
    evidence["reports"].append({"root": str(app.ROOT), "type": exc_type.__name__, "record": log.read_text(encoding="utf-8")})
def run(args):
    evidence["demo"] = args.demo
    evidence["root"] = str(app.ROOT)
    evidence["consistent"] = app.CONFIG == app.ROOT / "settings.json" and app.CACHE == app.ROOT / "last_data.json"
    if failure:
        raise RuntimeError("Synthetic CODE-05 regression failure")
    return 0
def finish():
    evidence["restored"] = (app.ROOT, app.CONFIG, app.CACHE) == original
    evidence["root_exists"] = Path(evidence["root"]).exists() if "root" in evidence else None
    (base / "evidence.json").write_text(json.dumps(evidence), encoding="utf-8")
atexit.register(finish)
app._report_uncaught = report
app.run_gui = run
sys.argv = ["app.py"] + (["--demo"] if demo else [])
raise SystemExit(app.main())
'''
    source = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix="datamanie-crash-regression-") as directory:
        for demo in (True, False):
            for failure in (False, True):
                mode = "demo" if demo else "live"
                outcome = "failure" if failure else "normal"
                base = Path(directory) / (mode + "-" + outcome)
                live = base / "fake-live"
                live.mkdir(parents=True)
                sentinels = {"settings.json": b"SETTINGS", "last_data.json": b"CACHE", "diagnostic.log": b"DIAGNOSTIC", "crash.log": b"CRASH"}
                for name, value in sentinels.items():
                    (live / name).write_bytes(value)
                env = dict(os.environ)
                env.update({"APPDATA": str(base / "appdata"), "LOCALAPPDATA": str(base / "localappdata"), "XDG_CONFIG_HOME": str(base / "config"), "HOME": str(base / "home"), "USERPROFILE": str(base / "profile"), "DATAMANIE_CONSOLE": "1"})
                process = subprocess.run([sys.executable, "-B", "-c", child, str(base), mode, outcome], cwd=source, env=env, capture_output=True, text=True, timeout=30)
                assert process.returncode == int(failure), (mode, outcome, process.returncode, process.stdout, process.stderr)
                e = json.loads((base / "evidence.json").read_text(encoding="utf-8"))
                assert e["demo"] is demo and e["consistent"] and e["restored"], e
                gui_root = Path(e["root"])
                assert (gui_root != live) if demo else (gui_root == live), e
                assert e["root_exists"] is (not demo), e
                assert len(e["reports"]) == int(failure), e
                assert process.stdout.count("Unexpected error [") == int(failure), process.stdout
                if failure:
                    report = e["reports"][0]
                    assert Path(report["root"]) == gui_root, report
                    assert report["type"] == "RuntimeError", report
                    assert report["record"].count("Unexpected error [") == 1, report
                    assert "Synthetic CODE-05 regression failure" not in report["record"], report
                expected_names = set(sentinels)
                if failure and not demo:
                    expected_names.add(".log-storage.lock")
                    lock = live / ".log-storage.lock"
                    assert lock.is_file() and not lock.is_symlink(), lock
                actual_names = {p.name for p in live.iterdir()}
                assert actual_names == expected_names, (mode, outcome, actual_names, expected_names)
                for name, expected in sentinels.items():
                    actual = (live / name).read_bytes()
                    if name == "crash.log" and failure and not demo:
                        assert actual.startswith(expected) and actual.count(b"Unexpected error [") == 1, name
                    else:
                        assert actual == expected, name
                print("PASS: crash isolation", mode, outcome)


if __name__ == "__main__":
    sys.excepthook = sys.__excepthook__
    test_cli()
    test_demo()
    test_crash_isolation()
    print("=== CODE-05 REGRESSION TESTS: PASS ===")
