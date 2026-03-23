"""Auto-detection: match remote URL patterns to personas."""

from __future__ import annotations

from .persona import PersonaStore
from .switcher import get_remote_url, switch, SwitchResult


def auto_switch(
    repo_path: str | None = None,
    store: PersonaStore | None = None,
    dry_run: bool = False,
) -> tuple[SwitchResult | None, str]:
    """Auto-detect and switch persona based on repo's remote URL.

    Args:
        repo_path: Path to the git repository.
        store: PersonaStore instance.
        dry_run: If True, don't actually switch, just report what would happen.

    Returns:
        Tuple of (SwitchResult or None, message).
    """
    store = store or PersonaStore()

    # Get remote URL
    url = get_remote_url(repo_path)
    if not url:
        return None, "No remote 'origin' found. Cannot auto-detect persona."

    # Find matching persona
    match = store.find_by_url(url)
    if match is None:
        return None, f"No persona matches remote URL: {url}"

    key, persona = match

    if dry_run:
        return None, f"Would switch to '{key}' ({persona.name} <{persona.email}>) for {url}"

    result = switch(key, persona, repo_path=repo_path)
    msg = f"Auto-switched to '{key}' ({persona.name} <{persona.email}>) based on {url}"
    return result, msg
