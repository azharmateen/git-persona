"""Audit: check for mismatched emails in recent commits."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass

from .persona import PersonaStore
from .switcher import get_current_identity, get_remote_url


@dataclass
class AuditFinding:
    """A commit with potentially wrong identity."""

    commit_hash: str
    author_name: str
    author_email: str
    subject: str
    expected_email: str | None


@dataclass
class AuditResult:
    """Result of an identity audit."""

    repo_path: str
    current_name: str | None
    current_email: str | None
    remote_url: str | None
    matched_persona: str | None
    expected_email: str | None
    mismatched_commits: list[AuditFinding]
    total_checked: int

    @property
    def is_clean(self) -> bool:
        return len(self.mismatched_commits) == 0


def audit_repo(
    repo_path: str | None = None,
    max_commits: int = 50,
    store: PersonaStore | None = None,
) -> AuditResult:
    """Audit a repository for identity mismatches.

    Checks recent commits against the expected persona for this repo's remote URL.

    Args:
        repo_path: Path to the git repository.
        max_commits: Number of recent commits to check.
        store: PersonaStore instance.

    Returns:
        AuditResult.
    """
    store = store or PersonaStore()
    identity = get_current_identity(repo_path)
    remote = get_remote_url(repo_path)

    matched_key = None
    expected_email = None
    if remote:
        match = store.find_by_url(remote)
        if match:
            matched_key, persona = match
            expected_email = persona.email

    # Get recent commits
    commits = _get_recent_commits(repo_path, max_commits)
    mismatched: list[AuditFinding] = []

    for commit in commits:
        if expected_email and commit["email"].lower() != expected_email.lower():
            mismatched.append(AuditFinding(
                commit_hash=commit["hash"],
                author_name=commit["name"],
                author_email=commit["email"],
                subject=commit["subject"],
                expected_email=expected_email,
            ))

    return AuditResult(
        repo_path=repo_path or ".",
        current_name=identity.get("name"),
        current_email=identity.get("email"),
        remote_url=remote,
        matched_persona=matched_key,
        expected_email=expected_email,
        mismatched_commits=mismatched,
        total_checked=len(commits),
    )


def _get_recent_commits(repo_path: str | None, max_commits: int) -> list[dict[str, str]]:
    """Get recent commits with author info."""
    try:
        result = subprocess.run(
            [
                "git", "log", f"--max-count={max_commits}",
                "--format=%H|%an|%ae|%s",
            ],
            capture_output=True,
            text=True,
            cwd=repo_path,
            timeout=10,
        )
        if result.returncode != 0:
            return []
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return []

    commits: list[dict[str, str]] = []
    for line in result.stdout.strip().split("\n"):
        if not line:
            continue
        parts = line.split("|", 3)
        if len(parts) == 4:
            commits.append({
                "hash": parts[0][:8],
                "name": parts[1],
                "email": parts[2],
                "subject": parts[3],
            })
    return commits


def format_audit(result: AuditResult) -> str:
    """Format audit result for display."""
    lines: list[str] = []

    lines.append(f"Repository: {result.repo_path}")
    lines.append(f"Remote:     {result.remote_url or 'N/A'}")
    lines.append(f"Current:    {result.current_name} <{result.current_email}>")

    if result.matched_persona:
        lines.append(f"Persona:    {result.matched_persona} (expected: {result.expected_email})")
    else:
        lines.append("Persona:    No matching persona for this remote")

    lines.append(f"Checked:    {result.total_checked} commits")
    lines.append("")

    if result.is_clean:
        lines.append("All commits match the expected identity.")
    else:
        lines.append(f"Found {len(result.mismatched_commits)} commit(s) with wrong identity:")
        for f in result.mismatched_commits[:20]:
            lines.append(f"  {f.commit_hash}  {f.author_name} <{f.author_email}>  {f.subject[:50]}")
        if len(result.mismatched_commits) > 20:
            lines.append(f"  ... and {len(result.mismatched_commits) - 20} more")

    return "\n".join(lines)
