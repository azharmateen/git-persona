"""Persona model and YAML storage at ~/.git-personas.yaml."""

from __future__ import annotations

import os
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

import yaml


CONFIG_PATH = Path.home() / ".git-personas.yaml"


@dataclass
class Persona:
    """A git identity configuration."""

    name: str
    email: str
    ssh_key: str | None = None
    gpg_key: str | None = None
    signing: bool = False
    rules: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {"name": self.name, "email": self.email}
        if self.ssh_key:
            d["ssh_key"] = self.ssh_key
        if self.gpg_key:
            d["gpg_key"] = self.gpg_key
        if self.signing:
            d["signing"] = True
        if self.rules:
            d["rules"] = self.rules
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Persona:
        return cls(
            name=data["name"],
            email=data["email"],
            ssh_key=data.get("ssh_key"),
            gpg_key=data.get("gpg_key"),
            signing=data.get("signing", False),
            rules=data.get("rules", []),
        )

    @property
    def resolved_ssh_key(self) -> str | None:
        if self.ssh_key:
            return os.path.expanduser(self.ssh_key)
        return None


class PersonaStore:
    """Manages personas stored in ~/.git-personas.yaml."""

    def __init__(self, config_path: Path | None = None) -> None:
        self._path = config_path or CONFIG_PATH
        self._personas: dict[str, Persona] = {}
        self._load()

    def _load(self) -> None:
        """Load personas from YAML file."""
        if not self._path.exists():
            return
        try:
            with open(self._path) as f:
                data = yaml.safe_load(f) or {}
            personas_data = data.get("personas", {})
            for key, pdata in personas_data.items():
                self._personas[key] = Persona.from_dict(pdata)
        except Exception:
            pass

    def _save(self) -> None:
        """Save personas to YAML file."""
        data = {
            "personas": {k: v.to_dict() for k, v in self._personas.items()}
        }
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with open(self._path, "w") as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False)

    def get(self, key: str) -> Persona | None:
        """Get a persona by key."""
        return self._personas.get(key)

    def add(self, key: str, persona: Persona) -> None:
        """Add or update a persona."""
        self._personas[key] = persona
        self._save()

    def remove(self, key: str) -> bool:
        """Remove a persona. Returns True if found."""
        if key in self._personas:
            del self._personas[key]
            self._save()
            return True
        return False

    def list_all(self) -> dict[str, Persona]:
        """Get all personas."""
        return dict(self._personas)

    def find_by_url(self, url: str) -> tuple[str, Persona] | None:
        """Find a persona matching a remote URL.

        Rules use glob-like patterns:
          - "github.com/company/*" matches "github.com/company/repo"
          - "gitlab.company.com/*" matches any repo on that host

        Returns:
            Tuple of (key, persona) or None.
        """
        import fnmatch

        # Normalize URL: strip protocol and .git suffix
        normalized = _normalize_url(url)

        for key, persona in self._personas.items():
            for rule in persona.rules:
                rule_norm = _normalize_url(rule)
                if fnmatch.fnmatch(normalized, rule_norm):
                    return (key, persona)

        return None


def _normalize_url(url: str) -> str:
    """Normalize a git URL for matching.

    Handles:
      - https://github.com/org/repo.git
      - git@github.com:org/repo.git
      - github.com/org/repo
    """
    url = url.strip()

    # Remove protocol
    for prefix in ("https://", "http://", "ssh://", "git://"):
        if url.startswith(prefix):
            url = url[len(prefix):]
            break

    # Handle user@host:path format (e.g., git@github.com:org/repo.git)
    if "@" in url and ":" in url:
        after_at = url.split("@", 1)[1]
        url = after_at.replace(":", "/", 1)
    elif "@" in url:
        # Handle user@host/path (e.g., after ssh:// strip: git@gitlab.com/org/repo)
        url = url.split("@", 1)[1]

    # Remove trailing .git
    if url.endswith(".git"):
        url = url[:-4]

    # Remove trailing slash
    url = url.rstrip("/")

    return url
