"""Source-level guardrails for security, dependency and license policies.

Cover SEC-01, SEC-02, DEP-01, DEP-02 and license collection.
Distribution checks use synthetic inputs; packaged runtime acceptance
remains separately verified.
"""
import ast
from pathlib import Path

app_path = Path(__file__).parent / "app.py"
source_text = app_path.read_text(encoding="utf-8")
source = ast.parse(source_text)
client_text = app_path.with_name("o2_client.py").read_text(encoding="utf-8-sig")
client = ast.parse(client_text)
combined = ast.Module(body=source.body+client.body, type_ignores=[])

def calls_named(tree, name):
    return [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == name
    ]

# SEC-01: exactly one persistent Chromium launch exists.
launches = calls_named(combined, "launch_persistent_context")
assert len(launches) == 1, (
    f"Expected exactly one persistent-context launch, found {len(launches)}"
)

launch = launches[0]
workers = [
    node for node in source.body
    if isinstance(node, ast.ClassDef) and node.name == "FetchThread"
]
assert len(workers) == 1, "Expected exactly one FetchThread class"
worker = workers[0]

def worker_method(name):
    methods = [
        node for node in worker.body
        if isinstance(node, ast.FunctionDef) and node.name == name
    ]
    assert len(methods) == 1, f"Expected exactly one FetchThread.{name} method"
    return methods[0]

run = worker_method("run")
wrapper = worker_method("_fetch")
fetch, = [node for node in client.body if isinstance(node, ast.FunctionDef) and node.name == "fetch_account_data"]
assert launch in ast.walk(fetch), "Browser launch must belong to O2 client"
assert launch not in ast.walk(wrapper)
assert len(wrapper.body) == 1 and isinstance(wrapper.body[0], ast.Return)
delegation = wrapper.body[0].value
assert isinstance(delegation, ast.Call) and isinstance(delegation.func, ast.Name) and delegation.func.id == "fetch_account_data"
assert len(delegation.args) == 1 and isinstance(delegation.args[0], ast.Name) and delegation.args[0].id == "budget"
assert launch not in ast.walk(run), "Browser launch must not bypass the fetch implementation"
fetch_calls = calls_named(run, "_fetch")
assert len(fetch_calls) == 1, "Expected exactly one fetch delegation from run"
fetch_call = fetch_calls[0]
assert (
    isinstance(fetch_call.func.value, ast.Name)
    and fetch_call.func.value.id == "self"
    and len(fetch_call.args) == 1
    and isinstance(fetch_call.args[0], ast.Name)
    and fetch_call.args[0].id == "budget"
    and not fetch_call.keywords
), "Fetch delegation must use the shared request budget"

# The actual launch must receive the guarded browser_options dictionary.
assert any(
    keyword.arg is None
    and isinstance(keyword.value, ast.Name)
    and keyword.value.id == "browser_options"
    for keyword in launch.keywords
), "Persistent-context launch does not receive **browser_options"

assignments = [
    node for node in ast.walk(fetch)
    if isinstance(node, ast.Assign)
    and any(
        isinstance(target, ast.Name) and target.id == "browser_options"
        for target in node.targets
    )
]
assert len(assignments) == 1, "Expected exactly one browser_options assignment"

options = assignments[0].value
assert isinstance(options, ast.Dict), "browser_options must be a literal dictionary"

# Reject duplicate, dynamic or unpacked dictionary keys.
assert all(
    isinstance(key, ast.Constant) and isinstance(key.value, str)
    for key in options.keys
), "browser_options must use explicit string keys"
option_keys = [key.value for key in options.keys]
assert len(option_keys) == len(set(option_keys)), "Duplicate browser option detected"
option_values = dict(zip(option_keys, options.values))
assert "chromium_sandbox" in option_values, "Sandbox option missing"
assert (
    isinstance(option_values["chromium_sandbox"], ast.Constant)
    and option_values["chromium_sandbox"].value is True
), "chromium_sandbox must be explicitly True"
assert "args" not in option_values, "Unexpected custom Chromium launch arguments"
assert "channel" not in option_values, "Browser channel must be selected conditionally"
assert "executable_path" not in option_values, "Browser executable must be selected conditionally"

# Allow only initialization, approved platform browser selection and launch binding.
edge_condition = ast.parse("sys.platform == " + repr("win32"), mode="eval").body
edge_assignment = ast.parse("browser_options[" + repr("channel") + "] = " + repr("msedge")).body[0]
linux_condition = ast.parse(
    "sys.platform == 'linux'", mode="eval"
).body
linux_assignment = ast.parse(
    "browser_options['executable_path'] = '/usr/bin/chromium'"
).body[0]

edge_blocks = [
    node for node in ast.walk(fetch)
    if isinstance(node, ast.If)
    and ast.dump(node.test) == ast.dump(edge_condition)
    and len(node.body) == 1
    and ast.dump(node.body[0]) == ast.dump(edge_assignment)
    and len(node.orelse) == 1
    and isinstance(node.orelse[0], ast.If)
    and ast.dump(node.orelse[0].test) == ast.dump(linux_condition)
    and len(node.orelse[0].body) == 1
    and ast.dump(node.orelse[0].body[0]) == ast.dump(linux_assignment)
    and not node.orelse[0].orelse
]
assert len(edge_blocks) == 1, (
    "Approved Windows Edge and Linux Chromium executable selection missing"
)
edge_block = edge_blocks[0]
linux_block = edge_block.orelse[0]
assert (
    assignments[0].lineno
    < edge_block.lineno
    < linux_block.lineno
    < launch.lineno
), (
    "Browser option initialization or platform selection is out of order"
)
bindings = [
    keyword for keyword in launch.keywords
    if keyword.arg is None
]
assert len(bindings) == 1, "Unexpected additional launch option unpacking"
assert all(
    keyword.arg in (None, "timeout") for keyword in launch.keywords
), "Unexpected explicit launch option"
assert len(assignments[0].targets) == 1, "Unexpected browser_options assignment targets"
allowed_names = {
    id(assignments[0].targets[0]),
    id(edge_block.body[0].targets[0].value),
    id(linux_block.body[0].targets[0].value),
    id(bindings[0].value),
}
actual_names = {
    id(node) for node in ast.walk(fetch)
    if isinstance(node, ast.Name) and node.id == "browser_options"
}
assert actual_names == allowed_names, "Unexpected browser_options access or mutation"

# No retry or alternate launch may occur inside exception handlers.
for handler in (
    node for node in ast.walk(combined)
    if isinstance(node, ast.ExceptHandler)
):
    assert not calls_named(handler, "launch_persistent_context"), (
        "Browser relaunch detected inside exception handler"
    )

# SEC-02: dangerous account-mutating CLI entrypoints stay disabled.
dangerous = {"--setup", "--clear-credentials"}
literal_flags = {
    node.value for node in ast.walk(combined)
    if isinstance(node, ast.Constant) and isinstance(node.value, str)
}
assert not (dangerous & literal_flags), "Unsafe credential CLI flag restored"
assert not any(flag in source_text or flag in client_text for flag in dangerous), "Unsafe or outdated credential CLI reference found"
assert "--no-sandbox" not in literal_flags, "Unsafe Chromium launch flag detected"

print("OK: SEC-01 launch, sandbox binding and fallback guardrails passed")
print("OK: SEC-02 credential CLI guardrails passed")
print("NOTE: Runtime sandbox behavior remains unverified")

# DEP-01: application code must not explicitly load external fonts.
# This is a source-level guardrail, not a restriction on Qt system fonts.
font_modules = (
    "app.py", "o2_auth.py", "o2_client.py", "o2_parser.py",
    "data_validation.py", "error_types.py", "request_budget.py",
    "log_manager.py", "translations.py", "translations_en.py",
)
for filename in font_modules:
    font_tree = ast.parse(
        app_path.with_name(filename).read_text(encoding="utf-8-sig")
    )
    forbidden = {
        "QFontDatabase", "QRawFont", "FontLoader",
        "addApplicationFont", "addApplicationFontFromData",
    }
    for node in ast.walk(font_tree):
        names = []
        if isinstance(node, ast.Name):
            names.append(node.id)
        elif isinstance(node, ast.Attribute):
            names.append(node.attr)
        elif isinstance(node, ast.alias):
            names.extend(node.name.split("."))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if node.value in forbidden:
                names.append(node.value)
        assert not forbidden.intersection(names), (
            f"Explicit font-loading API in {filename}: "
            f"{getattr(node, 'lineno', '?')}"
        )

import hashlib

def tooltip_method_digest(node, text=source_text):
    """Fingerprint reviewed source independently of AST dump formatting."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.splitlines(keepends=True)
    first = min(
        [node.lineno] + [
            decorator.lineno for decorator in node.decorator_list
        ]
    )
    segment = "".join(lines[first - 1:node.end_lineno])
    if not segment:
        raise RuntimeError("Reviewed method source unavailable")
    return hashlib.sha256(segment.encode("utf-8")).hexdigest()

widget_class, = [
    node for node in source.body
    if isinstance(node, ast.ClassDef) and node.name == "Widget"
]

reviewed_tooltip_methods = {
    "_init_tray": "e96c5adf2b80e8e6c88bf1be0bb94ed6a35ddf74abde2190ee7ce5e1bf9565cb",
    "_update_tray": "316a2b1441dbd828e37fa6e027142fb7c53a527cc52d259a359edbe16e7edf87",
    "update_credit_presentation": "8e27a425b615531f1f90b2b3b66a57901b58f2fe5a630a36357eca0a30dae6d0",
}

reviewed_tooltip_calls = {
    "_init_tray": "self._tray.setToolTip(APP_NAME)",
    "_update_tray": "tray.setToolTip(text)",
    "update_credit_presentation": "widget.setToolTip(tooltip)",
}

# Verify the constant used by the initial tray tooltip.
app_name_assignments = [
    node for node in ast.walk(source)
    if isinstance(node, ast.Name)
    and node.id == "APP_NAME"
    and isinstance(node.ctx, ast.Store)
]
assert len(app_name_assignments) == 1
app_name_definition = ast.parse(
    "APP_NAME = 'Datamanie Widget'"
).body[0]
assert any(
    ast.dump(node) == ast.dump(app_name_definition)
    for node in source.body
), "Unexpected application name definition"

specialized_tooltips = set()

for method_name, digest in reviewed_tooltip_methods.items():
    method, = [
        node for node in widget_class.body
        if isinstance(node, ast.FunctionDef)
        and node.name == method_name
    ]

    assert tooltip_method_digest(method) == digest, (
        f"Specialized tooltip method requires review: {method_name}"
    )

    expected_call = ast.parse(
        reviewed_tooltip_calls[method_name], mode="eval"
    ).body

    actual_calls = calls_named(method, "setToolTip")

    assert len(actual_calls) == 1
    assert ast.dump(actual_calls[0]) == ast.dump(expected_call)

    specialized_tooltips.add(id(actual_calls[0]))

assert len(specialized_tooltips) == 3

# All other application tooltips must use the existing escaping helper.
tooltips = calls_named(source, "setToolTip")
assert tooltips, "No application tooltip setters found"
for tooltip in tooltips:
    if id(tooltip) in specialized_tooltips:
        continue
    assert len(tooltip.args) == 1 and not tooltip.keywords
    argument = tooltip.args[0]
    assert (
        isinstance(argument, ast.Call)
        and isinstance(argument.func, ast.Name)
        and argument.func.id == "safe_tooltip"
        and len(argument.args) == 1
        and not argument.keywords
    ), f"Unprotected tooltip at line {tooltip.lineno}"

# Direct QLabel and QMessageBox constructors must configure PlainText
# before assigning text. Implicit Qt-created labels are outside this check.
for constructor in ("QLabel", "QMessageBox"):
    constructors = [
        node for node in ast.walk(source)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == constructor
    ]
    assert constructors, f"No {constructor} constructors found"
    verified = set()
    for owner in ast.walk(source):
        for _, statements in ast.iter_fields(owner):
            if not isinstance(statements, list):
                continue
            for index, statement in enumerate(statements):
                if not isinstance(statement, ast.Assign):
                    continue
                if statement.value not in constructors:
                    continue
                assert len(statement.targets) == 1
                target = statement.targets[0]
                assert isinstance(target, ast.Name)
                if constructor == "QLabel":
                    assert not statement.value.args
                    assert not statement.value.keywords
                assert index + 1 < len(statements)
                expected_format = ast.parse(
                    target.id + ".setTextFormat(Qt.TextFormat.PlainText)"
                ).body[0]
                assert ast.dump(statements[index + 1]) == ast.dump(
                    expected_format
                ), f"Missing immediate PlainText setup: {constructor}"
                verified.add(statement.value)
    assert verified == set(constructors), (
        f"Unverified {constructor} construction"
    )

print("OK: DEP-01 font API and text-format guardrails passed")
print("NOTE: System font loading and native Qt CVE remain outside these checks")


# DEP-02: exercise the actual distribution filters without importing
# PyInstaller or building the application.
import subprocess
import sys
import tempfile
from types import SimpleNamespace

distribution_root = app_path.parent
network_names = (
    "qt6network.dll",
    "qtnetwork.pyd",
    "qtuiotouchplugin.dll",
    "qnetworklistmanager.dll",
    "qcertonlybackend.dll",
    "qopensslbackend.dll",
    "qschannelbackend.dll",
)

network_paths = (
    "PySide6/Qt6Network.dll",
    "PySide6/QtNetwork.pyd",
    "PySide6/plugins/generic/qtuiotouchplugin.dll",
    "PySide6/plugins/networkinformation/qnetworklistmanager.dll",
    "PySide6/plugins/tls/qcertonlybackend.dll",
    "PySide6/plugins/tls/qopensslbackend.dll",
    "PySide6/plugins/tls/qschannelbackend.dll",
)

excluded_paths = network_paths + (
    "PySide6/opengl32sw.dll",
    "nested/vcruntime140.dll",
    "nested/msvcp140.dll",
    "nested/concrt140.dll",
    "nested/vccorlib140.dll",
    "nested/vcomp140.dll",
    "PySide6/Qt6Qml.dll",
    "PySide6/Qt6Quick.dll",
    "PySide6/Qt6Pdf.dll",
    "PySide6/Qt6VirtualKeyboard.dll",
    "PySide6/plugins/platforminputcontexts/qtvirtualkeyboardplugin.dll",
    "PySide6/translations/qt_de.qm",
)

retained_paths = (
    "PySide6/Qt6Core.dll",
    "PySide6/Qt6Gui.dll",
    "PySide6/Qt6Widgets.dll",
    "PySide6/Qt6OpenGL.dll",
    "PySide6/QtCore.pyd",
    "PySide6/QtGui.pyd",
    "PySide6/QtWidgets.pyd",
    "PySide6/plugins/platforms/qwindows.dll",
    "PySide6/translations/qt_cs.qm",
    "PySide6/translations/qt_en.qm",
    "playwright/driver/node.exe",
    "python315.dll",
    "libssl-3.dll",
    "libcrypto-3.dll",
)

def check_distribution_spec():
    tree = ast.parse(
        (distribution_root / "DatamanieWidget.spec").read_text(
            encoding="utf-8"
        )
    )

    # Execute only the reviewed spec structure with synthetic build objects.
    # No PyInstaller imports, real Analysis or executable creation.
    imports = [
        node for node in tree.body
        if isinstance(node, (ast.Import, ast.ImportFrom))
    ]
    assert len(imports) == 1
    assert isinstance(imports[0], ast.ImportFrom)
    assert imports[0].module == "PyInstaller.utils.hooks"
    assert {item.name for item in imports[0].names} == {
        "collect_all", "collect_submodules"
    }

    entries = [
        (name, "synthetic-source", "BINARY")
        for name in excluded_paths + retained_paths
    ]
    analyses = []
    collections = []

    def fake_analysis(*args, **kwargs):
        result = SimpleNamespace(
            binaries=list(entries),
            datas=list(entries),
            pure=[],
            scripts=[],
        )
        analyses.append((result, kwargs))
        return result

    def fake_collect(*args, **kwargs):
        collections.append(args)
        return None

    namespace = {
        "collect_all": lambda name: ([], [], []),
        "collect_submodules": lambda name: [],
        "Analysis": fake_analysis,
        "PYZ": lambda *args, **kwargs: None,
        "EXE": lambda *args, **kwargs: None,
        "COLLECT": fake_collect,
    }

    executable = ast.Module(
        body=[node for node in tree.body if node not in imports],
        type_ignores=[],
    )
    exec(compile(executable, "<distribution-spec>", "exec"), namespace)

    assert len(analyses) == 1
    analysis, options = analyses[0]

    required_excludes = {
        "PySide6.QtNetwork",
        "PySide6.QtQuick",
        "PySide6.QtQml",
        "PySide6.QtPdf",
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
    }

    assert required_excludes <= set(options["excludes"]), (
        "Required PyInstaller module exclusion missing"
    )

    for label, values in (
        ("binaries", analysis.binaries),
        ("datas", analysis.datas),
    ):
        assert [entry[0] for entry in values] == list(retained_paths), (
            f"Incorrect distribution filtering: {label}"
        )

    keep = namespace["keep"]

    for name in excluded_paths:
        assert not keep((name, "", "BINARY")), (
            f"Excluded component retained: {name}"
        )
        alternate = name.upper().replace("/", "\\")
        assert not keep((alternate, "", "BINARY")), (
            f"Case or separator bypass: {name}"
        )

    for name in retained_paths:
        assert keep((name, "", "BINARY")), (
            f"Required component removed: {name}"
        )

    assert len(collections) == 1
    assert collections[0][-2] is analysis.binaries
    assert collections[0][-1] is analysis.datas

check_distribution_spec()

def distribution_guard_case(files, expected_code, diagnostic):
    with tempfile.TemporaryDirectory(
        prefix="datamanie-distribution-test-"
    ) as temporary:
        root = Path(temporary)

        if files is not None:
            dist = root / "dist/DatamanieWidget"
            dist.mkdir(parents=True)

            for name in files:
                path = dist / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"synthetic-test-file")

            # Supply the required help assets without weakening the guard.
            for language in ("cs", "en"):
                relative = Path("help") / (language + ".html")
                destination = dist / "_internal" / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(
                    (distribution_root / relative).read_bytes()
                )

        result = subprocess.run(
            [
                sys.executable, "-X", "utf8", "-B",
                str(distribution_root / "verify_runtime.py"),
            ],
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=30,
        )
        output = result.stdout.decode("utf-8", errors="replace")

        assert result.returncode == expected_code, (
            f"Unexpected distribution guard exit: {output}"
        )
        assert diagnostic in output, (
            f"Missing distribution guard diagnostic: {output}"
        )

distribution_guard_case(
    None, 1, "Distribution missing"
)
distribution_guard_case(
    retained_paths, 0, "Qt Network distribution guard passed"
)
distribution_guard_case(
    ["nested/vcruntime140.dll"], 1, "Unexpected MSVC DLLs"
)
distribution_guard_case(
    ["nested/opengl32sw.dll"], 1,
    "Unexpected software OpenGL renderer"
)

for name in network_names:
    distribution_guard_case(
        ["nested/deeper/" + name], 1,
        "Unexpected Qt Network components"
    )

distribution_guard_case(
    ["nested/deeper/QT6NETWORK.DLL"], 1,
    "Unexpected Qt Network components"
)
distribution_guard_case(
    ["nested/qt6network.dll.txt"], 0,
    "Qt Network distribution guard passed"
)

print("OK: DEP-02 distribution spec filtering passed")
print("OK: DEP-02 distribution guard scenarios passed (13/13)")
print("NOTE: Synthetic checks do not replace packaged runtime tests")


# DEP-02: preserve required native distribution license notices.
def check_native_license_collector(source):
    import ast

    tree = ast.parse(source)
    assignments = [
        node for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name)
            and target.id == "PACKAGES"
            for target in node.targets
        )
    ]

    assert len(assignments) == 1, "Invalid license package declaration"
    packages = ast.literal_eval(assignments[0].value)

    required = {
        "PySide6_Essentials", "shiboken6",
        "playwright", "greenlet", "pywin32", "tomli"
    }

    assert required.issubset(set(packages)), (
        "Required native package license missing"
    )
    assert packages.count("tomli") == 1, (
        "Invalid tomli license package count"
    )

    exclusions = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "ignore_patterns"
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "shutil"
    ]

    assert any(
        {"mesa-11.2.2", "llvm-3.6.2.src"}.issubset({
            arg.value for arg in node.args
            if isinstance(arg, ast.Constant)
            and isinstance(arg.value, str)
        })
        for node in exclusions
    ), "Historical renderer notice exclusion missing"


check_native_license_collector(
    (Path(__file__).parent / "collect_licenses.py").read_text(
        encoding="utf-8-sig"
    )
)
print("[PASS] Native license collector policy")

# DEP-02: unused Qt image format plugins.
def check_unused_image_plugins(project_root):
    import ast
    import shutil
    import subprocess
    import sys
    import tempfile
    from pathlib import Path

    names = {
        "qgif.dll", "qicns.dll", "qjpeg.dll",
        "qtga.dll", "qtiff.dll", "qwbmp.dll",
        "qwebp.dll",
    }

    spec_path = project_root / "DatamanieWidget.spec"
    tree = ast.parse(spec_path.read_text(encoding="utf-8-sig"))
    keep = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "keep"
    )
    namespace = {}

    # Reconstruct literal global configuration used by keep().
    for node in tree.body:
        if node is keep:
            break

        if isinstance(node, ast.Assign):
            try:
                value = ast.literal_eval(node.value)
            except (ValueError, TypeError, SyntaxError):
                continue

            for target in node.targets:
                if isinstance(target, ast.Name):
                    namespace[target.id] = value

        elif isinstance(node, ast.AnnAssign):
            if isinstance(node.target, ast.Name):
                try:
                    namespace[node.target.id] = ast.literal_eval(
                        node.value
                    )
                except (ValueError, TypeError, SyntaxError):
                    continue

    assert "optional" in namespace, (
        "Spec optional plugin configuration missing"
    )

    module = ast.Module(body=[keep], type_ignores=[])
    exec(compile(module, str(spec_path), "exec"), namespace)

    for name in sorted(names):
        for prefix in (
            "PySide6/plugins/imageformats/",
            "PySide6\\plugins\\imageformats\\",
        ):
            for spelling in (name, name.upper()):
                entry = (prefix + spelling, spelling, "BINARY")
                assert not namespace["keep"](entry), (
                    "Unused image plugin accepted: " + spelling
                )

    for name in ("qico.dll", "qsvg.dll", "qjpeg.dll.txt"):
        entry = (
            "PySide6/plugins/imageformats/" + name,
            name,
            "BINARY"
        )
        assert namespace["keep"](entry), (
            "Required or unrelated file rejected: " + name
        )

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        guard = root / "verify_runtime.py"
        shutil.copyfile(project_root / guard.name, guard)
        dist = root / "dist" / "DatamanieWidget"
        plugins = dist / "_internal" / "PySide6" / "plugins"
        plugins = plugins / "imageformats"
        plugins.mkdir(parents=True)

        # This isolated guard copy requires matching source and bundled help.
        for language in ("cs", "en"):
            relative = Path("help") / (language + ".html")
            content = (project_root / relative).read_bytes()
            for destination in (
                root / relative,
                dist / "_internal" / relative,
            ):
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(content)

        def run_guard():
            return subprocess.run(
                [sys.executable, "-B", str(guard)],
                cwd=str(root),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60
            )

        for name in ("qico.dll", "qsvg.dll", "qjpeg.dll.txt"):
            (plugins / name).write_bytes(b"synthetic")

        result = run_guard()
        assert result.returncode == 0, result.stdout
        assert (
            "Qt image format distribution guard passed"
            in result.stdout
        ), result.stdout

        for name in sorted(names):
            candidate = plugins / name.upper()
            candidate.write_bytes(b"synthetic")
            try:
                result = run_guard()
                assert result.returncode != 0, (
                    "Image distribution guard accepted " + name
                )
                assert (
                    "Unexpected Qt image format plugins:"
                    in result.stdout
                ), result.stdout
                assert name in result.stdout.casefold(), result.stdout
            finally:
                candidate.unlink()

    print("[PASS] Unused Qt image plugin filter and guard")


check_unused_image_plugins(Path(__file__).resolve().parent)
