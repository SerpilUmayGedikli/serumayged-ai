# Public Repository Readiness and Release Decision Gate (Phase 21.9, updated Phase 21.10)

**Status (2026-12-01): public.** All owner decisions REL-01 ... REL-07 are taken and applied (section 10). After the section 8 checks passed on commit `57a61bf` (clean clone: 28 test files and `tests/final_validation.py` PASS; secret scan of the tracked tree and of every commit in history: 0 hits), the owner switched the GitHub repository from private to public on 2026-12-01 (approved in chat; the owner confirmed the GitHub password prompt). Hosting-side settings enabled the same day: private vulnerability reporting, secret scanning, push protection, and the branch ruleset `protect-main` on the default branch (restrict deletions, block force pushes; no pull-request requirement, so direct pushes still work). Sections 1-9 below are the Phase 21.9/21.10/21.13 analysis, kept as written; where they say "no decision", "no `LICENSE`" or "no remote", section 10 supersedes them.

Original status line (Phase 21.10): **NOT READY for a public push - the owner decisions REL-01 ... REL-07 below are open.** This is a governance document: it contains options, trade-offs and recommendations, **not decisions**. No `LICENSE`, `SECURITY.md` or `CONTRIBUTING.md` exists or was created; no file was anonymised; no remote was added; nothing was pushed; the commit history was not touched. It is not legal advice.
Inputs: `docs/testing/phase-21.8-consistency-privacy-audit.md` (findings P1-P8), `architecture/architecture-decisions/architecture-decision-register.md`. This checklist covers **publishing the repository only**; local infrastructure deployment has its own checklist in `docs/project/deployment-readiness-matrix.md` and the two must not be mixed.

## 1. Where the repository stands

| Item | State (checked in Phase 21.10, read-only) |
|---|---|
| Content | about 500 tracked files (design documents, offline tests, configuration, a static portal, a small synthetic ML demo); nothing deployed; documented as a junior portfolio project; no binary, model, dataset or large file is tracked (largest file about 33 KB) |
| Secrets, absolute paths, e-mail addresses, phone numbers, tokens | none found in the tracked files (pattern scan repeated in Phase 21.10) |
| Local identity strings in the tree | computer name in one evidence file (`operations/phase-21/environment-inventory/resource-snapshot.json`); WSL user name in `docs/testing/phase-01-validation.md`; both are also *named* in the Phase 21.8 audit record (`docs/testing/phase-21.8-consistency-privacy-audit.md`), so a later redaction must cover that file too |
| Commit metadata | as of Phase 21.13 (HEAD `49d422f`): 14 commits, one author/committer identity (real name plus a GitHub noreply address); all 14 carry a `Co-Authored-By` trailer with **three different model names**: 10 "Claude Sonnet 5.5", 3 "Claude Fable 5.2" (the three Phase 21.12 commits), 1 "Claude Opus 5.5" (the first commit); no commit message contains the computer or user name. Counts change with every commit: read them from `git log`, not from this table |
| `LICENSE`, `SECURITY.md`, `CONTRIBUTING.md` | none |
| Remote / CI | no remote, no GitHub account or repository is referenced; the two workflows have never run |
| Branch name | local branch is `master`; no document in the repository states a preference (the default for new GitHub repositories is `main`) |
| Working tree | clean at the start of Phase 21.13; Phase 21.8 to 21.12 work is committed |
| Real-clone test | a real `git clone --no-hardlinks` of `49d422f` (Phase 21.12) passed 18 test files and 6 validators (offline, static) |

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
| Author and committer name | all commits (14 as of Phase 21.13) | the real name becomes public with the first push | keep (portfolio use), or use a pseudonym for **future** commits via `git config` |
| GitHub noreply address | all commits (14 as of Phase 21.13) | GitHub's privacy-preserving address; it embeds the numeric account id and login, which are already public on the account | acceptable; no real e-mail is exposed |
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

**Current state (Phase 21.13).** All 14 commits carry `Co-Authored-By` lines naming a Claude model with `noreply@anthropic.com`: 10 "Sonnet 5.5", 3 "Fable 5.2", 1 "Opus 5.5". The name follows the assistant model/attribution setting that was active when each commit was made, so the history now shows three names; the three Phase 21.12 commits carry "Fable 5.2" although the earlier commit plans in this project quoted "Sonnet 5.5". This inconsistency is recorded, **not corrected**: changing it would require rewriting history, and REL-03 is still `NEEDS_USER_APPROVAL`. Every new commit adds another trailer. They are commit-message text; they do not affect code, tests or tooling.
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

## 7. Public release readiness checklist

Labels: `PASS` (verified, with evidence), `FAIL`, `PENDING` (needs an owner decision or an action not yet taken), `NOT_APPLICABLE`. Nothing here was executed against GitHub: there is no remote, so CI has **not** run.

| # | Category | Status | Evidence / what is missing |
|---|---|---|---|
| 1 | Licence decision | PASS | REL-01 decided 2026-12-01: MIT; `LICENSE` added |
| 2 | Privacy scan (secrets, absolute paths, e-mail, phone numbers) | PASS | tracked files scanned; 0 hits |
| 3 | Personal identifiers (computer name, WSL user name, author metadata, other local project names) | PASS | REL-04 decided 2026-12-01: computer name and WSL user name masked in the working tree, `resource-monitor.py` writes a fixed label; old values remain in history (accepted under REL-02); author name and other local project names kept as they are |
| 4 | Git history policy | PASS | REL-02 decided 2026-12-01: history kept as is, no rewrite |
| 5 | `Co-Authored-By` policy and AI-assistance statement | PASS | REL-03 decided 2026-12-01: trailers kept; README "AI assistance" section added |
| 6 | README accuracy | PASS | states junior portfolio, logical servers, static vs runtime validation and current phase; re-check after any decision that changes it (for example an AI-assistance statement) |
| 7 | Architecture decision status | PASS | ADR-P21-010 and ADR-P21-011 APPROVED by the owner on 2026-12-01 (planning only), after `ADR-P21-001...009` (APPROVED and applied 2026-11-16); still true: the real-network collision check for `10.30.80.10` is not done and nothing claims the address is free |
| 8 | Tests pass in a clean clone | PASS | real clone of the last Phase 21.9 commit: 17 test files, 6 validators; repeat on the final commit before publishing |
| 9 | CI readiness | PASS | both workflows (`offline-validation`, `automation-validation`) ran on GitHub for every push since 2026-12-01 and passed, last on `57a61bf` (runs #4); earlier state: plan only, `NOT_RUN` |
| 10 | Secret scan | PASS | same scan as row 2; repeat on the final commit |
| 11 | Source code and artifact check | PASS | no binaries, model weights, datasets or databases tracked; local artifacts (`ai/phase-21-demo/artifacts/`) are ignored; no real `.env` tracked |
| 12 | Supporting documents (`SECURITY.md`, `CONTRIBUTING.md`) | PASS | REL-06 decided 2026-12-01: both added |
| 13 | Repository branch name | PASS | REL-05 decided 2026-11-30: `main` |
| 14 | GitHub remote (private first) | PASS | REL-07 decided 2026-11-30: private remote created and pushed on 2026-12-01 |
| 15 | Hosting-side features (secret scanning, push protection, branch protection) | PASS | enabled 2026-12-01: private vulnerability reporting, secret scanning, push protection, ruleset `protect-main` (no deletion, no force push on `main`); Dependabot and CodeQL left off (no dependency manifest; static repository) |
| 16 | Final owner approval before the first push | PASS | private push approved 2026-11-30; public switch approved in chat and done on 2026-12-01 |

Overall (2026-12-01, after the public switch): 16 of 16 rows `PASS`, none `FAIL`. Phase 21.10 count, kept for reference: 10 `PENDING`, 5 `PASS`, 1 `NOT_APPLICABLE`.

## 8. Verification commands to repeat just before publishing (read-only)

Working-tree status and `git diff --check`; the full offline test loop in a fresh clone of the final commit; the secret and absolute-path scans; the Markdown link check; a search for the identity strings listed in section 3 (including the Phase 21.8 audit record) to confirm that what remains is intentional.

## 9. Decisions requested from the owner (REL-01 ... REL-07)

The table below is the original request (Phase 21.10). The owner's answers are in section 10; none was taken on the owner's behalf.

| Id | Decision | Options (section) | Recommendation | Effect if undecided |
|---|---|---|---|---|
| REL-01 | Licence and copyright name | MIT / Apache-2.0 / GPL-3.0 / none (2) | MIT (Apache-2.0 as alternative) | no reuse rights; `LICENSE` not created |
| REL-02 | History strategy | publish as is / neutral identity for future commits / clean-history new repository / in-place rewrite (3) | keep the local repository as private archive; choose between "as is + neutral future identity" and "clean history" before the first push; in-place rewrite not recommended | nothing is published |
| REL-03 | `Co-Authored-By` trailers and AI-assistance statement | keep / keep and add a README statement / normalise or omit in a clean-history repository (4) | keep and add a short README statement in the owner's words | trailers stay in history |
| REL-04 | Personal identifiers: computer name in the snapshot (and the monitor script), WSL user name, Git author name/e-mail, other local project names | per item in sections 3 and 6 | assess separately; low risk for the tree strings, higher relevance for author metadata; a fixed label for the snapshot host name via a tested source change | strings stay in tree and history |
| REL-05 | Default branch name | keep `master` / `main` | `main` (convention; renaming the local branch before the first push has no history impact; not done) | `master` is used |
| REL-06 | Supporting documents | `LICENSE`, `SECURITY.md`, `CONTRIBUTING.md` (5) | `LICENSE` required; `SECURITY.md` short; `CONTRIBUTING.md` optional | none created |
| REL-07 | Remote and visibility sequence | private first then public / public directly | private first, run section 8, then decide | no remote |

Sequence once all are decided: apply decisions in separate reviewed changes -> repeat section 8 on the final commit -> create the remote as private -> push -> check rendering and CI -> switch to public only with explicit approval.

## 10. Owner decisions (recorded 2026-11-30 and 2026-12-01)

The owner chose each option below in the session; the agent applied them and did not decide anything on the owner's behalf.

| Id | Decision | Applied as | Still open |
|---|---|---|---|
| **REL-01** | MIT; copyright line "Serpil Umay Gedikli" (the project owner named in `CLAUDE.md` and the portal) | `LICENSE` added; README "License" section | separate content licence for `docs/training/` not chosen (optional) |
| **REL-02** | keep the history as is; no rewrite, no clean-history repository | nothing to change | - |
| **REL-03** | keep the `Co-Authored-By` trailers and add a README statement | README "AI assistance" section (agent draft; the owner may reword it) | - |
| **REL-04** | mask the local identifiers in the working tree | computer name in `operations/phase-21/environment-inventory/resource-snapshot.json` replaced by a REDACTED note; `resource-monitor.py` writes `lab-host` unless `--show-hostname` is passed; WSL user name masked in `docs/testing/phase-01-validation.md` and in the Phase 21.8 audit record; test `tests/phase_21/test_release_decisions.py` | the old values stay in Git history (accepted under REL-02); the Git author name and the names of other local projects were not part of this decision and are unchanged |
| **REL-05** | `main` (2026-11-30) | branch pushed as `main` | - |
| **REL-06** | `LICENSE` (2026-12-01); `SECURITY.md` and `CONTRIBUTING.md` (2026-12-01, later the same day) | `LICENSE`, `SECURITY.md` (lab scope, private reporting through GitHub, no support promise), `CONTRIBUTING.md` (pull requests not expected, how to run the offline tests) | - |
| **REL-07** | private remote first (2026-11-30) | private GitHub repository, pushed 2026-12-01 | public switch only with a separate, explicit approval |
