# Public Repository Readiness and Release Decision Plan (Phase 21.9)

**Date:** 2026-11-09 · **Status: NOT READY for a public push - several owner decisions are open.** This is a planning document. No `LICENSE`, `SECURITY.md` or `CONTRIBUTING.md` was created; no file was anonymised; no remote was added; the commit history was not touched. It is not legal advice.
Inputs: `docs/testing/phase-21.8-consistency-privacy-audit.md` (findings P1-P8), `architecture/architecture-decisions/architecture-decision-register.md`.

## 1. Where the repository stands

| Item | State |
|---|---|
| Content | 490 tracked files (design documents, offline tests, configuration, a static portal, a small synthetic ML demo); nothing deployed; documented as a junior portfolio project |
| Secrets, absolute paths, e-mail addresses, phone numbers, tokens | none found (490-file scan, Phase 21.8) |
| Local identity strings in the tree | 2 (computer name in one evidence file; WSL user name in one report) |
| Commit metadata | author/committer name plus a GitHub noreply address; 8 commits with `Co-Authored-By` trailers |
| `LICENSE`, `SECURITY.md`, `CONTRIBUTING.md` | none |
| Remote / CI | no remote; the two workflows have never run |
| Branch name | local branch is `master`; project notes refer to `main` |
| Uncommitted work | Phase 21.8 changes (14 files + 1 report) and this phase's new documents are not committed |

## 2. Licence

A public repository without a licence is not "free to use": by default all rights stay with the author, so others may read it on the hosting platform but have no right to reuse it. The choice is the owner's; the comparison below is a technical orientation only.

| Option | What it allows / requires | Fit for this project |
|---|---|---|
| MIT | very permissive; keep the copyright notice; no patent grant; no warranty | simplest; maximum reuse and visibility; common for portfolios |
| Apache-2.0 | permissive plus an explicit patent grant and a NOTICE mechanism; slightly longer | good if patent clarity matters; a little more formality than a learning repository needs |
| GPL-3.0 | strong copyleft: derivative works must also be GPL | protects openness, but can deter employers and reuse; mismatched with a portfolio whose goal is visibility |
| No licence / all rights reserved | nobody may reuse the content | appropriate only if the aim is "viewable, not reusable" |

**Recommendation (owner decides):** MIT, because the content is configuration, documentation and teaching material with no patent-sensitive novelty, and the goal is a readable portfolio. Apache-2.0 is the sensible alternative. Points to decide with it: (a) whose name appears in the copyright line (a real name or a pseudonym - consistent with section 3); (b) whether the training documents (`docs/training/`, Turkish) should carry a separate content licence such as CC BY 4.0 - optional; (c) the repository mentions third-party tools and images only by name, and vendors no third-party source; keep it that way and do not add copied code without checking its licence; (d) an AI-assisted work disclosure (section 4) is separate from licensing. **No `LICENSE` file is created before the owner chooses.**

## 3. Personal information, anonymisation and history

| Item | Where | Risk | Options |
|---|---|---|---|
| Computer name | `operations/phase-21/environment-inventory/resource-snapshot.json`; written by `resource-monitor.py` | low; identifies a machine, not secret | see section 6 |
| WSL/Linux user name | `docs/testing/phase-01-validation.md` | low; no path, same as the Windows account name in practice | generalise in a later edit, or accept |
| Author and committer name | all 8 commits | the real name becomes public with the first push | keep (portfolio use), or use a pseudonym for **future** commits via `git config` |
| GitHub noreply address | all 8 commits | GitHub's privacy-preserving address; it embeds the numeric account id and login, which are already public on the account | acceptable; no real e-mail is exposed |
| Names of other local projects (Supabase, fitlog) | 20 documents | names only, no data | generalise to "existing non-SERUMAYGED resources" before publishing, or accept |
| `.claude/launch.json` | tracked | tooling metadata, harmless | keep or drop deliberately |

**What a push exposes.** Everything in the history, including values already removed from the working tree. Editing a file now does not remove an old value from earlier commits. Publication cannot be undone in practice (clones, caches), so decide **before the first push**.

| Strategy | Advantages | Disadvantages |
|---|---|---|
| 1. Publish the current history as is | keeps the real commit story (design -> audits -> remediation); documents cite commit ids (`a3e28ff`, `c2a4237`, `27514b2`, `844762d`, `6084448`) and stay valid; no risk of a rewrite error | exposes name, computer name, user name and the Claude trailers in history |
| 2. As 1, but set a pseudonym/neutral identity for **future** commits | future commits carry no real name | past commits keep the old identity; mixed history |
| 3. New repository with a **clean history** (for example one reviewed squash commit, or a few curated commits) | removes author name, computer name, user name from history; trailers appear only if you choose to write them; no old values in any commit | loses the real history; the commit ids cited in the documents no longer exist (they would need rewording); the audit trail is flattened; a squash is irreversible for the new repo unless the old one is kept privately |
| 4. Rewrite the existing history in place (for example with a history-filtering tool) | can remove strings but keep the structure | changes every commit id, needs a forced update, easy to get wrong, still leaves the old objects in any backup or earlier clone; **not recommended** for this project and not performed |

**Recommendation (owner decides):** keep the local repository intact and private as the archive; then choose between 1+2 (accept the current identity strings, they are low-risk) and 3 (if the real name or computer name must not be public). Whichever is chosen, create the remote **private first**, run the checks in section 8, and switch to public only afterwards. No mass search-and-replace of user or computer names is proposed: each occurrence needs a decision (the evidence file is a historical measurement, the report line is an observation).

## 4. `Co-Authored-By` trailers

**Current state.** 8 commits carry `Co-Authored-By` lines naming a Claude model with `noreply@anthropic.com` (7 "Sonnet 5.5", 1 "Opus 5.5"). They are commit-message text; they do not affect code, tests or tooling.
**Public visibility.** Hosting platforms may list co-authors on the commit and associate the address with an account if one exists *(platform behaviour, not verified here)*. The model names differ between commits (an inconsistency, not an error).
**Portfolio effect.** Honest disclosure of AI assistance is generally seen as a strength when the owner can explain and defend the design; hiding it can backfire if asked, and a README that claims sole authorship next to visible trailers would look inconsistent. Technically, removing the trailers is only possible through a history rewrite or a clean new history (section 3).

| Option | Notes |
|---|---|
| Keep as is (history 1) | transparent; model names stay inconsistent |
| Keep and add a short "AI-assisted" statement to the README (recommended, owner's wording) | consistent and honest; a few lines |
| Normalise/omit in a clean-history repo | possible with strategy 3; then state AI assistance in the README instead of the trailers |

**Owner decision required; nothing was changed.**

## 5. Supporting documents

| Document | Needed for a junior portfolio repo? | Suggested content (not created) |
|---|---|---|
| `LICENSE` | **Yes** - without it reuse is not permitted and employers cannot tell the intent | chosen licence text (section 2) |
| `SECURITY.md` | Nice to have; short | states that nothing is deployed, that the project is a lab, how to report an accidentally committed secret (private contact or issue without the secret), and that no support SLA exists |
| `CONTRIBUTING.md` | Optional | one paragraph: portfolio project, pull requests are not expected, issues welcome or not; how to run the offline tests |
| `CODE_OF_CONDUCT.md` | Not needed | - |
| README additions | Recommended | AI-assistance statement if chosen; link to `docs/project/project-status.md`; how to run the offline test loop |

## 6. Resource snapshot and the computer name

`operations/phase-21/resource-monitor.py` stores `socket.gethostname()` in every snapshot. No test or script reads that field (verified: only the monitor writes it). It is not needed for the portfolio value of the snapshot (CPU count, RAM, disk, platform and Docker client version carry the information).

| Option | Effect |
|---|---|
| Keep | simplest; every new snapshot reveals the name |
| Omit the field | smallest and cleanest; needs a source change and a snapshot-schema note |
| Replace with a fixed label (for example `lab-host`) | keeps the field for readers, no identifier |
| Opt-in flag to include the real name | default is private; most flexible |
| Hash the name | not recommended: weak against guessing and gives a false sense of anonymity |

**Recommendation (owner decides):** a fixed label by default, with an opt-in switch; change in a dedicated, tested source change (not in this phase). The existing snapshot file is **not** deleted or edited now (it is a historical measurement already in history); decide whether to replace the value together with the history strategy.

## 7. Technical readiness checklist before the first push

| # | Item | Status |
|---|---|---|
| 1 | Owner decisions: licence, identity/history strategy, trailers policy, branch name (`main` vs `master`), snapshot hostname, Supabase/fitlog wording | **open** |
| 2 | Commit the pending documentation work (Phase 21.8 and this phase) and verify with a real clone | open |
| 3 | Add `LICENSE` (and optionally `SECURITY.md`, `CONTRIBUTING.md`) after decision | open |
| 4 | Final scans: secrets, absolute paths, e-mail, personal strings | passed on 2026-11-09; repeat after the last commit |
| 5 | Resolve or label the open architecture decisions so the README does not promise a finished design (`architecture-decision-register.md`) | open |
| 6 | Create the remote as **private**, push, check rendering of the README and links, then decide on public | open |
| 7 | CI: workflows exist but have never run; enable and fix first-run issues (`docs/project/ci-readiness-plan.md`) | open |
| 8 | Hosting-side features to review after creation: secret scanning/push protection, default branch protection | open |

## 8. Verification commands to repeat just before publishing (read-only)

Working-tree status and `git diff --check`; the full offline test loop in a fresh clone; the secret and absolute-path scans; the Markdown link check; a search for the identity strings listed in section 3 to confirm that what remains is intentional.

## 9. Decisions requested from the owner

1. Licence (MIT recommended; Apache-2.0 alternative) and copyright name.
2. History strategy (1+2 or 3 in section 3).
3. Co-author trailers and AI-assistance statement.
4. Branch name for the public default branch.
5. Resource snapshot hostname handling and whether to generalise the WSL user name and the Supabase/fitlog wording.
6. Which supporting documents to add.
