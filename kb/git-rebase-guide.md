---
title: "Git Rebase Workflow"
description: "How to use git rebase for keeping feature branches up to date with main"
keywords:
  - git
  - rebase
  - workflow
  - branching
read_when: "Working with feature branches that need to stay current with main"
---

# Git Rebase Workflow

## When to Rebase

Use rebase when you have a local feature branch that needs to incorporate
changes from the main branch. This keeps your branch up to date without
creating merge commits.

## How to Rebase

```bash
# Switch to your feature branch
git checkout feature/my-feature

# Fetch latest changes
git fetch origin

# Rebase onto main
git rebase origin/main
```

## Resolving Conflicts

If conflicts arise during rebase:

1. Git will pause at the conflicting commit
2. Resolve the conflicts in the affected files
3. Stage the resolved files: `git add <files>`
4. Continue the rebase: `git rebase --continue`
5. To abort: `git rebase --abort`

## Golden Rule

Never rebase commits that have been pushed to a shared branch. Rebase rewrites
history, which causes problems for collaborators.
