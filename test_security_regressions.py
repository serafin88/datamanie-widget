"""Static guardrails for SEC-01/SEC-02; no Qt, Edge or account needed.

These assertions catch source-level regressions only. Windows sandbox and session
behavior must still be checked in a running build before closing audit findings.
"""
import ast
from pathlib import Path

source = ast.parse((Path(__file__).parent / "app.py").read_text(encoding="utf-8"))

# Every persistent Chromium context launch must explicitly enable sandbox.
launches = [
    node for node in ast.walk(source)
    if isinstance(node, ast.Call)
    and isinstance(node.func, ast.Attribute)
    and node.func.attr == "launch_persistent_context"
]
assert launches, "No launch_persistent_context call was found"
assert all(not any(k.arg == "chromium_sandbox" and isinstance(k.value, ast.Constant)
                   and k.value.value is False for k in call.keywords)
           for call in launches), "Explicit sandbox disable detected"
options = [
    node for node in ast.walk(source)
    if isinstance(node, ast.Dict)
    and any(isinstance(k, ast.Constant) and k.value == "chromium_sandbox"
            and isinstance(v, ast.Constant) and v.value is True
            for k, v in zip(node.keys, node.values))
]
assert options, "Persistent-context launch options lack chromium_sandbox=True"
assert all(any(k.arg is None and isinstance(k.value, ast.Name)
               and k.value.id == "browser_options" for k in call.keywords)
           for call in launches), "Persistent-context launch not using guarded options"

# Keep unsafe account-mutating CLI entrypoints disabled until they use the
# same session-reset barrier and single-instance protection as the GUI.
dangerous = {"--setup", "--clear-credentials"}
literal_flags = {
    node.value for node in ast.walk(source)
    if isinstance(node, ast.Constant) and isinstance(node.value, str)
}
assert not (dangerous & literal_flags), "Unsafe credential CLI flag restored"

# Prohibit explicit no-sandbox process arguments anywhere in application source.
assert "--no-sandbox" not in literal_flags, "Unsafe Chromium launch flag detected"
print("OK: SEC-01/SEC-02 static regression guardrails passed (runtime unverified)")
