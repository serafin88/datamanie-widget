"""Static guardrails for SEC-01/SEC-02; runtime remains separately verified."""
import ast
from pathlib import Path

app_path = Path(__file__).parent / "app.py"
source_text = app_path.read_text(encoding="utf-8")
source = ast.parse(source_text)

def calls_named(tree, name):
    return [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == name
    ]

# SEC-01: exactly one persistent Chromium launch exists.
launches = calls_named(source, "launch_persistent_context")
assert len(launches) == 1, (
    f"Expected exactly one persistent-context launch, found {len(launches)}"
)

launch = launches[0]
run_functions = [
    node for node in ast.walk(source)
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    and node.name == "run"
    and launch in ast.walk(node)
]
assert len(run_functions) == 1, "Browser launch must belong to exactly one run() method"
run = run_functions[0]

# The actual launch must receive the guarded browser_options dictionary.
assert any(
    keyword.arg is None
    and isinstance(keyword.value, ast.Name)
    and keyword.value.id == "browser_options"
    for keyword in launch.keywords
), "Persistent-context launch does not receive **browser_options"

assignments = [
    node for node in ast.walk(run)
    if isinstance(node, ast.Assign)
    and any(
        isinstance(target, ast.Name) and target.id == "browser_options"
        for target in node.targets
    )
]
assert len(assignments) == 1, "Expected exactly one browser_options assignment"

options = assignments[0].value
assert isinstance(options, ast.Dict), "browser_options must be a literal dictionary"

option_values = {
    key.value: value
    for key, value in zip(options.keys, options.values)
    if isinstance(key, ast.Constant)
}
assert "chromium_sandbox" in option_values, "Sandbox option missing"
assert (
    isinstance(option_values["chromium_sandbox"], ast.Constant)
    and option_values["chromium_sandbox"].value is True
), "chromium_sandbox must be explicitly True"

# Prevent later mutation or replacement of the guarded options.
for node in ast.walk(run):
    if node is assignments[0]:
        continue
    targets = []
    if isinstance(node, ast.Assign):
        targets = node.targets
    elif isinstance(node, (ast.AnnAssign, ast.NamedExpr)):
        targets = [node.target]
    for target in targets:
        assert not (
            isinstance(target, ast.Name)
            and target.id == "browser_options"
        ), "browser_options reassignment detected"
        if (
            isinstance(target, ast.Subscript)
            and isinstance(target.value, ast.Name)
            and target.value.id == "browser_options"
        ):
            assert not (
                isinstance(target.slice, ast.Constant)
                and target.slice.value == "chromium_sandbox"
            ), "chromium_sandbox mutation detected"

# No retry or alternate launch may occur inside exception handlers.
for handler in (
    node for node in ast.walk(run)
    if isinstance(node, ast.ExceptHandler)
):
    assert not calls_named(handler, "launch_persistent_context"), (
        "Browser relaunch detected inside exception handler"
    )

# Windows must retain the explicitly selected Edge channel.
assert any(
    isinstance(node, ast.Constant) and node.value == "msedge"
    for node in ast.walk(run)
), "Microsoft Edge channel selection missing"

# SEC-02: dangerous account-mutating CLI entrypoints stay disabled.
dangerous = {"--setup", "--clear-credentials"}
literal_flags = {
    node.value for node in ast.walk(source)
    if isinstance(node, ast.Constant) and isinstance(node.value, str)
}
assert not (dangerous & literal_flags), "Unsafe credential CLI flag restored"
assert not any(flag in source_text for flag in dangerous), "Unsafe or outdated credential CLI reference found"
assert "--no-sandbox" not in literal_flags, "Unsafe Chromium launch flag detected"

print("OK: SEC-01 launch, sandbox binding and fallback guardrails passed")
print("OK: SEC-02 credential CLI guardrails passed")
print("NOTE: Runtime sandbox behavior remains unverified")
