# git-persona

[![Built with Claude Code](https://img.shields.io/badge/Built%20with-Claude%20Code-blue?logo=anthropic&logoColor=white)](https://claude.ai/code)


Manage multiple git identities (work/personal/freelance). Auto-switch based on repo remote URL patterns.

## Installation

```bash
pip install git-persona
```

## Quick Start

```bash
# Add personas
git-persona add work --name "Jane Smith" --email "jane@company.com"
git-persona add personal --name "janedoe" --email "jane@gmail.com" --ssh-key ~/.ssh/id_personal

# Switch manually
git-persona switch work

# Auto-detect from remote URL
git-persona auto

# See current persona
git-persona current

# List all personas
git-persona list

# Audit commits for mismatched emails
git-persona audit

# Install git hook for auto-switching
git-persona hook install
```

## Auto-Detection Rules

Add URL-matching rules so the correct persona is applied automatically:

```yaml
# ~/.git-personas.yaml
personas:
  work:
    name: "Jane Smith"
    email: "jane@company.com"
    ssh_key: "~/.ssh/id_work"
    rules:
      - "github.com/company-org/*"
      - "gitlab.company.com/*"
  personal:
    name: "janedoe"
    email: "jane@gmail.com"
    ssh_key: "~/.ssh/id_personal"
    rules:
      - "github.com/janedoe/*"
      - "github.com/personal-*/*"
  freelance:
    name: "Jane S."
    email: "jane@freelance.io"
    gpg_key: "ABC123"
    rules:
      - "github.com/client-*/*"
```

When you run `git-persona auto` or use the post-checkout hook, the tool matches the repo's remote URL against these patterns and switches automatically.

## Git Hook

Install a post-checkout hook to auto-switch on every `git checkout`/`git clone`:

```bash
# Install in current repo
git-persona hook install

# Install globally (all repos)
git-persona hook install --global
```

## License

MIT
