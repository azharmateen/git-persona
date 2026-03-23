"""CLI for git-persona: add, switch, list, auto, current, remove, audit, hook."""

from __future__ import annotations

import sys

import click

from .auditor import audit_repo, format_audit
from .auto_detect import auto_switch
from .hook import install_hook, uninstall_hook
from .persona import Persona, PersonaStore
from .switcher import get_current_identity, get_remote_url, switch


@click.group()
@click.version_option(package_name="git-persona")
def cli() -> None:
    """git-persona: Manage multiple git identities."""


@cli.command()
@click.argument("key")
@click.option("--name", "-n", required=True, help="Git user.name.")
@click.option("--email", "-e", required=True, help="Git user.email.")
@click.option("--ssh-key", default=None, help="Path to SSH private key.")
@click.option("--gpg-key", default=None, help="GPG signing key ID.")
@click.option("--rule", "-r", multiple=True, help="URL matching rule (e.g., github.com/org/*).")
def add(key: str, name: str, email: str, ssh_key: str | None, gpg_key: str | None, rule: tuple[str, ...]) -> None:
    """Add or update a persona."""
    store = PersonaStore()
    persona = Persona(
        name=name,
        email=email,
        ssh_key=ssh_key,
        gpg_key=gpg_key,
        signing=gpg_key is not None,
        rules=list(rule),
    )
    store.add(key, persona)
    click.echo(f"Persona '{key}' saved: {name} <{email}>")
    if rule:
        click.echo(f"  Rules: {', '.join(rule)}")
    if ssh_key:
        click.echo(f"  SSH key: {ssh_key}")
    if gpg_key:
        click.echo(f"  GPG key: {gpg_key}")


@cli.command("switch")
@click.argument("key")
@click.option("--global", "global_scope", is_flag=True, help="Set globally instead of per-repo.")
def switch_cmd(key: str, global_scope: bool) -> None:
    """Switch to a persona."""
    store = PersonaStore()
    persona = store.get(key)
    if not persona:
        available = ", ".join(store.list_all().keys())
        click.echo(f"Persona '{key}' not found. Available: {available or 'none'}", err=True)
        sys.exit(1)

    result = switch(key, persona, global_scope=global_scope)

    if result.success:
        click.echo(f"Switched to '{key}' ({result.scope})")
        click.echo(f"  Name:  {result.name}")
        click.echo(f"  Email: {result.email}")
        if result.ssh_configured:
            click.echo(f"  SSH:   configured")
        if result.gpg_configured:
            click.echo(f"  GPG:   configured")
    else:
        click.echo(f"Failed to switch: {result.error}", err=True)
        sys.exit(1)


@cli.command("list")
def list_cmd() -> None:
    """List all personas."""
    store = PersonaStore()
    personas = store.list_all()

    if not personas:
        click.echo("No personas configured. Add one with: git-persona add <key> --name <name> --email <email>")
        return

    # Get current identity for comparison
    identity = get_current_identity()
    current_email = identity.get("email", "").lower() if identity.get("email") else ""

    for key, persona in personas.items():
        is_active = persona.email.lower() == current_email
        marker = " *" if is_active else ""
        click.echo(f"  {key:15s}  {persona.name} <{persona.email}>{marker}")
        if persona.ssh_key:
            click.echo(f"  {'':15s}  SSH: {persona.ssh_key}")
        if persona.gpg_key:
            click.echo(f"  {'':15s}  GPG: {persona.gpg_key}")
        if persona.rules:
            for rule in persona.rules:
                click.echo(f"  {'':15s}  Rule: {rule}")

    click.echo(f"\n  (* = currently active)")


@cli.command()
@click.option("--quiet", "-q", is_flag=True, help="Only output on success/failure, no details.")
def auto(quiet: bool) -> None:
    """Auto-detect and switch persona based on remote URL."""
    result, msg = auto_switch()
    if quiet:
        if result and result.success:
            sys.exit(0)
        else:
            sys.exit(1)

    click.echo(msg)
    if result and not result.success:
        sys.exit(1)


@cli.command()
def current() -> None:
    """Show current git identity."""
    identity = get_current_identity()
    remote = get_remote_url()

    click.echo(f"Name:    {identity.get('name') or 'not set'}")
    click.echo(f"Email:   {identity.get('email') or 'not set'}")
    if identity.get("ssh_command"):
        click.echo(f"SSH:     {identity['ssh_command']}")
    if identity.get("gpg_key"):
        click.echo(f"GPG:     {identity['gpg_key']}")
    if remote:
        click.echo(f"Remote:  {remote}")

        # Check which persona matches
        store = PersonaStore()
        match = store.find_by_url(remote)
        if match:
            key, persona = match
            click.echo(f"Persona: {key} ({persona.name} <{persona.email}>)")
            if identity.get("email") and identity["email"].lower() != persona.email.lower():
                click.echo(f"\n  WARNING: Current email does not match expected persona!")
        else:
            click.echo("Persona: no matching persona for this remote")


@cli.command()
@click.argument("key")
def remove(key: str) -> None:
    """Remove a persona."""
    store = PersonaStore()
    if store.remove(key):
        click.echo(f"Removed persona '{key}'")
    else:
        click.echo(f"Persona '{key}' not found", err=True)
        sys.exit(1)


@cli.command()
@click.option("--commits", "-n", default=50, help="Number of recent commits to check.")
def audit(commits: int) -> None:
    """Audit recent commits for identity mismatches."""
    result = audit_repo(max_commits=commits)
    click.echo(format_audit(result))

    if not result.is_clean:
        sys.exit(1)


@cli.group()
def hook() -> None:
    """Manage git hooks for auto-switching."""


@hook.command("install")
@click.option("--global", "global_hook", is_flag=True, help="Install as global git hook.")
def hook_install(global_hook: bool) -> None:
    """Install post-checkout hook for auto-switching."""
    success, msg = install_hook(global_hook=global_hook)
    click.echo(msg)
    if not success:
        sys.exit(1)


@hook.command("uninstall")
def hook_uninstall() -> None:
    """Remove the post-checkout hook."""
    success, msg = uninstall_hook()
    click.echo(msg)


if __name__ == "__main__":
    cli()
