---
description: Document a feature for developers and end users
argument-hint: <feature name>
allowed-tools: Read, Glob, Grep, Write, Bash(mkdir:*), Bash(ls:*), Bash(grep:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git rev-list:*), Bash(grep -c:*)
---

Document the feature named: **$ARGUMENTS**

If `$ARGUMENTS` is empty, stop and ask for a feature name. Write nothing.

## 1. Discovery

Build an inventory of files related to the feature.

1. Derive four spellings of the feature name: the literal phrase, camelCase, snake_case and kebab-case (`password reset` → `password reset`, `passwordReset`, `password_reset`, `password-reset`).
2. Derive the two or three most distinctive single words from the feature name (drop generic words such as `user`, `data`, `page`, `new`, `the`, `manager`). Search each of those words too, case-insensitively and on word boundaries where practical.
3. Search all of: source, routes, tests, migrations and config. Exclude `node_modules/`, `dist/`, `build/`, `.git/`, `graphify-out/`, `__pycache__/`, `docs/`, lockfiles and binary files. Also exclude generated or bundled outputs when their source is present (for example a compiled `app.js` or `app.html` built from `src/`); mention them in the report but do not count them as candidates.
   Prefer the Grep tool over shell `grep` (BSD `grep --exclude-dir` silently ignores nested paths). Also exclude data corpora and bulk text (`*.csv`, `*.txt` under data/library directories, `archive/` and other superseded copies) — they match ordinary words by accident.
   **What counts as a candidate:** a file matches the full phrase or one of its spellings, OR contains two or more *distinct* distinctive words. A file that matches a single distinctive word alone is only a weak hit: list it as "weak" in the report and never count it toward zero-match or the 25-file limit. Single-word hits do not rescue a zero-match run.
   **Snowball on symbols.** Open the strong candidates and pick the two to five most distinctive identifiers they define or use for this feature (constants, functions, state keys, route names, table names, for example `LYMPH`, `moveK`, `moveList`). Grep for those identifiers as whole words. Files that use them are candidates too, and this is how you find code whose naming never mentions the feature. Skip identifiers so common that they would pull in unrelated files.
4. Recency ranking. Run `git log --oneline -30`, and `git diff --stat HEAD~5..HEAD` (if the history is shorter than five commits, use `git diff --stat $(git rev-list --max-parents=0 HEAD)..HEAD`, or skip if there is no history). Rank matching files that were touched recently highest, so a just-merged feature is found even when its naming is inconsistent. A file matched on the full phrase or a spelling still outranks a file matched on a single word alone.
5. Read enough of each candidate to decide its role (one short phrase). Drop files that matched only incidentally. What remains is the candidate list.

## 1b. Stopping rules (non-negotiable)

Evaluate these before writing anything. If any fires, **write no files**, create no directories, and end with a report. These rules are not to be relaxed, worked around, or "best-efforted".

- **Zero matches: stop.** Report every search term tried (all spellings and single words) and ask the user for a file path or a PR number. Do not write documentation for a feature that was not found.
- **More than 25 candidate files: stop.** The name is too broad. List the top directory clusters with their file counts and ask the user to narrow the feature name.
- **Matches spread across unrelated modules: stop.** If the candidates fall into two or more groups with no import, call, route or data relationship between them, present the groups (one line each, with sample files) and ask which one is meant.

A run that passes all three rules continues to section 2.

## 2. Slugs

- `<feature-slug>`: the feature name lowercased, every run of non-alphanumeric characters collapsed to a single hyphen, no leading or trailing hyphen. `Password Reset` → `password-reset`.
- `<action-slug>`: the verb-phrase form of the same feature, lowercased and hyphenated: `password reset` → `reset-password`, `email verification` → `verify-email`, `csv export` → `export-csv`. If the name is already a verb phrase (`export data`), keep it. Use judgement; the result must read as "how to ___".

## 2b. Evidence discipline (non-negotiable)

This rule governs every sentence you write in sections 3 and 4. It is not a style preference; break it and the documentation is worse than none.

- **Cite every behavioural claim.** Any statement about what the code does, defaults, stores, sends, shows or computes ends with an inline citation in the form `` `path/file.ext:42` `` (a single line; use `:42-48` only when one line truly cannot carry it). Open the file and confirm the line number before you write it. Citations point at source files, never at built or bundled copies.
- **Flag what you inferred.** Anything inferred rather than read (an assumed limit, an error the code does not raise, a default you did not see in source, a behaviour you believe but did not trace) is either omitted, or tagged on the line immediately above it with `<!-- UNVERIFIED: reason -->`. Prefer omitting.
- **No evidence, no content.** A required section with no supporting code gets exactly `_Not documented — no supporting code found._` and nothing else.
- **Never invent** endpoint paths, config keys, error codes, CLI flags, env var names, storage keys, function names or file paths. If you have not seen the exact string in a file, it does not go in.
- **Empty is better than plausible.**
- **UI strings (user doc).** Button labels, field names, headings and messages are copied verbatim from source or locale files and shown in bold, for example **Begin**. A label you cannot find in code is not guessed: write the step in neutral words and tag it `<!-- UNVERIFIED: label not found in source -->`.
- Derived figures (sums, counts) must show their working with citations, or be tagged UNVERIFIED.

## 3. Write the developer doc

Create `docs/dev/` if missing, then write `docs/dev/<feature-slug>-implementation.md` with exactly two sections and no others:

```markdown
# <Feature name>: implementation

## Overview
<2-4 sentences: what the feature does and where it lives. Every behavioural claim cited per section 2b.>

## Key Files
| Path | Role |
|------|------|
| `path/to/file` | one-phrase role, with a `path/to/file:42` citation to the defining line |
```

## 4. Write the user doc

Create `docs/user/` if missing, then write `docs/user/how-to-<action-slug>.md` with exactly two sections and no others:

```markdown
# How to <action phrase>

## What this lets you do
<1-2 sentences in plain language, no jargon. Claims are cited to source, in an HTML comment on the same line if a visible citation would clutter the prose: `<!-- src: path/file.ext:42 -->`.>

## Steps
1. ...
2. ... (UI strings verbatim in bold, each step carrying a source citation comment)
```

## 5. Closing report

Print:

- Feature name, `<feature-slug>` and `<action-slug>`
- Files analysed (the inventory, one per line)
- The two files written, with paths
- **UNVERIFIED count per file**, printed prominently on its own lines, for example `UNVERIFIED: docs/dev/x.md = 3, docs/user/y.md = 1`. Count with `grep -c "UNVERIFIED" <file>`. If a count is zero, say so plainly and confirm you checked that every claim really is cited; zero is suspicious, not a badge.
- Citations: how many were written, and confirmation that each was re-opened and checked

## Scope of this version

Still thin on structure. Do not add API tables, classification, screenshots, cross-links or any section beyond those specified above. Section 2b applies to everything.
