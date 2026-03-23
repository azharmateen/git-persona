"""Switch persona: set git config user.name, user.email, SSH command."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass

from .persona import Persona


@dataclass
class SwitchResult:
    """Result of switching persona."""

    success: bool
    persona_key: str
    name: str
    email: str
    scope: str  # "local" or "global"
    ssh_configured: bool = False
    gpg_configured: bool = False
    error: str | None = None


def _run_git(args: list[str], cwd: str | None = None) -> tuple[bool, str]:
    """Run a git command. Returns (success, output)."""
    try:
        result = subprocess.run(
            ["git"] + args,
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=10,
        )
        return result.returncode == 0, result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        return False, str(e)


def switch(persona_key: str, persona: Persona, global_scope: bool = False, repo_path: str | None = None) -> SwitchResult:
    """Switch git identity to the given persona.

    Args:
        persona_key: The persona identifier (for display).
        persona: The persona to switch to.
        global_scope: If True, set --global config. Otherwise, per-repo.
        repo_path: Repository path (for local scope).

    Returns:
        SwitchResult.
    """
    scope_flag = "--global" if global_scope else "--local"
    scope_name = "global" if global_scope else "local"
    cwd = repo_path

    # Set user.name
    ok, _ = _run_git(["config", scope_flag, "user.name", persona.name], cwd=cwd)
    if not ok:
        return SwitchResult(
            success=False, persona_key=persona_key, name=persona.name,
            email=persona.email, scope=scope_name,
            error="Failed to set user.name",
        )

    # Set user.email
    ok, _ = _run_git(["config", scope_flag, "user.email", persona.email], cwd=cwd)
    if not ok:
        return SwitchResult(
            success=False, persona_key=persona_key, name=persona.name,
            email=persona.email, scope=scope_name,
            error="Failed to set user.email",
        )

    ssh_configured = False
    gpg_configured = False

    # Configure SSH key
    if persona.resolved_ssh_key:
        ssh_command = f"ssh -i {persona.resolved_ssh_key} -o IdentitiesOnly=yes"
        ok, _ = _run_git(["config", scope_flag, "core.sshCommand", ssh_command], cwd=cwd)
        ssh_configured = ok

    # Configure GPG signing
    if persona.gpg_key:
        _run_git(["config", scope_flag, "user.signingkey", persona.gpg_key], cwd=cwd)
        _run_git(["config", scope_flag, "commit.gpgsign", "true"], cwd=cwd)
        gpg_configured = True
    elif persona.signing:
        _run_git(["config", scope_flag, "commit.gpgsign", "true"], cwd=cwd)
        gpg_configured = True

    return SwitchResult(
        success=True,
        persona_key=persona_key,
        name=persona.name,
        email=persona.email,
        scope=scope_name,
        ssh_configured=ssh_configured,
        gpg_configured=gpg_configured,
    )


def get_current_identity(repo_path: str | None = None) -> dict[str, str | None]:
    """Get the current git identity for a repo."""
    cwd = repo_path

    _, name = _run_git(["config", "user.name"], cwd=cwd)
    _, email = _run_git(["config", "user.email"], cwd=cwd)
    _, ssh_cmd = _run_git(["config", "core.sshCommand"], cwd=cwd)
    _, gpg_key = _run_git(["config", "user.signingkey"], cwd=cwd)

    return {
        "name": name or None,
        "email": email or None,
        "ssh_command": ssh_cmd or None,
        "gpg_key": gpg_key or None,
    }


def get_remote_url(repo_path: str | None = None) -> str | None:
    """Get the origin remote URL."""
    ok, url = _run_git(["remote", "get-url", "origin"], cwd=repo_path)
    return url if ok else None
