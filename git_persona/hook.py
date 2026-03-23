"""Git hook: post-checkout hook that auto-switches persona."""

from __future__ import annotations

import os
import stat
from pathlib import Path

HOOK_SCRIPT = """#!/bin/sh
# git-persona post-checkout hook
# Auto-switches git identity based on remote URL rules
# Installed by: git-persona hook install

# Only run on branch checkout (not file checkout)
if [ "$3" != "1" ]; then
    exit 0
fi

# Check if git-persona is available
if command -v git-persona >/dev/null 2>&1; then
    git-persona auto --quiet 2>/dev/null || true
fi
"""

GLOBAL_HOOK_TEMPLATE = """#!/bin/sh
# git-persona global post-checkout hook
# Auto-switches git identity based on remote URL rules
# Installed by: git-persona hook install --global

if [ "$3" != "1" ]; then
    exit 0
fi

if command -v git-persona >/dev/null 2>&1; then
    git-persona auto --quiet 2>/dev/null || true
fi
"""


def install_hook(repo_path: str | None = None, global_hook: bool = False) -> tuple[bool, str]:
    """Install the post-checkout hook.

    Args:
        repo_path: Path to the git repository (for local install).
        global_hook: If True, install as a global git hook.

    Returns:
        Tuple of (success, message).
    """
    if global_hook:
        return _install_global_hook()

    return _install_local_hook(repo_path)


def _install_local_hook(repo_path: str | None = None) -> tuple[bool, str]:
    """Install hook in a specific repository."""
    cwd = Path(repo_path) if repo_path else Path.cwd()
    hooks_dir = cwd / ".git" / "hooks"

    if not hooks_dir.parent.exists():
        return False, f"Not a git repository: {cwd}"

    hooks_dir.mkdir(parents=True, exist_ok=True)
    hook_path = hooks_dir / "post-checkout"

    # Check if hook already exists
    if hook_path.exists():
        content = hook_path.read_text()
        if "git-persona" in content:
            return True, f"Hook already installed at {hook_path}"
        # Append to existing hook
        with open(hook_path, "a") as f:
            f.write("\n" + HOOK_SCRIPT.split("#!/bin/sh\n", 1)[1])
        return True, f"Appended git-persona to existing hook at {hook_path}"

    hook_path.write_text(HOOK_SCRIPT)
    hook_path.chmod(hook_path.stat().st_mode | stat.S_IEXEC)

    return True, f"Installed post-checkout hook at {hook_path}"


def _install_global_hook() -> tuple[bool, str]:
    """Install a global git hook template."""
    import subprocess

    # Get or set core.hooksPath
    try:
        result = subprocess.run(
            ["git", "config", "--global", "core.hooksPath"],
            capture_output=True, text=True, timeout=5,
        )
        hooks_dir = result.stdout.strip()
    except Exception:
        hooks_dir = ""

    if not hooks_dir:
        hooks_dir = str(Path.home() / ".git-hooks")
        try:
            subprocess.run(
                ["git", "config", "--global", "core.hooksPath", hooks_dir],
                capture_output=True, timeout=5,
            )
        except Exception as e:
            return False, f"Failed to set core.hooksPath: {e}"

    hooks_path = Path(hooks_dir)
    hooks_path.mkdir(parents=True, exist_ok=True)
    hook_file = hooks_path / "post-checkout"

    if hook_file.exists():
        content = hook_file.read_text()
        if "git-persona" in content:
            return True, f"Global hook already installed at {hook_file}"

    hook_file.write_text(GLOBAL_HOOK_TEMPLATE)
    hook_file.chmod(hook_file.stat().st_mode | stat.S_IEXEC)

    return True, f"Installed global post-checkout hook at {hook_file}\n  core.hooksPath = {hooks_dir}"


def uninstall_hook(repo_path: str | None = None) -> tuple[bool, str]:
    """Remove the post-checkout hook from a repository."""
    cwd = Path(repo_path) if repo_path else Path.cwd()
    hook_path = cwd / ".git" / "hooks" / "post-checkout"

    if not hook_path.exists():
        return True, "No post-checkout hook found."

    content = hook_path.read_text()
    if "git-persona" not in content:
        return True, "Post-checkout hook exists but is not from git-persona."

    hook_path.unlink()
    return True, f"Removed post-checkout hook from {hook_path}"
