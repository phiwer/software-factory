# Reference

The design and close sessions, and what surrounds them. The factory has its own reference in
[factory/README.md](../factory/README.md), and the guardrails in
[factory/references/guardrails.md](../factory/references/guardrails.md). Upgrading is in
[upgrading.md](upgrading.md).

- [The design session](#the-design-session)
- [Project agents](#project-agents)
- [What to commit](#what-to-commit)
- [Tiers](#tiers)
- [Critic lenses](#critic-lenses)
- [Project config](#project-config)
- [Specs](#specs)
- [Discovery](#discovery)
- [Jira](#jira)
- [Token usage](#token-usage)
- [Session cost](#session-cost)

## The design session

The session of `factory design` is the **Elephant**: it proposes a tier (small / medium / large), creates the
spec early and keeps it current while you plan, argues the design with you toward six gates, dispatches
**researchers**, tests the spec with a **goldfish** (fresh subagent given only its path), runs a **critic**
for large tier (optional for medium), plus opt-in [lens critics](#critic-lenses) when the design has such
risks. It checks the spec with `factory check --run-checks`, asks whether you agree, and prints the next two
commands. It never runs them. After a [stopped build](../factory/README.md#after-a-stopped-build) it helps you
choose how to go on, and writes version 2 if the plan was wrong.

The session runs on Opus. The `design` key of `.factory/config.json` can set another model, see
[Workers](../factory/README.md#3-workers). Its prompt is
[factory/prompts/designer.md](../factory/prompts/designer.md). How it and the `factory` commands
work together is in [factory/README.md](../factory/README.md#from-spec-to-build).

**A ticket in several repos.** When a ticket changes more than one repo, design it in a workspace: a git
repo beside the code repos with `.factory/repos.json`, the list of repos, which `factory repo add` fills.
`factory design <ID>` there starts one session with access to every repo of the list. It keeps the
shared decisions, the contracts and the order of the work in `notes.md` of the ticket's folder in the
workspace, writes a spec only in the repos that need one, each in a worktree of its own, and never writes in
your own checkouts. `factory status <ID>` in the workspace shows each repo's home. See
[A ticket in several repos](../factory/README.md#a-ticket-in-several-repos).

The **researcher**, the **goldfish**, the **critic** and the **code reviewer** of the close session are fresh
subagents with a prompt file of the factory, in [factory/references/](../factory/references).

Small-tier tickets have no spec and no build: the design session makes the change itself.

## Project agents

`factory init` sets up a project, see [Set up a project](../README.md#set-up-a-project). Agents of the project's own,
in `.claude/agents/`, are optional: the design session can use them for research or as a lens critic, going by their
descriptions. If there are excerpts of the rule files for them in `.claude/context/`, the close session refreshes
those when it updates the project's rules.

## What to commit

- **Commit** `.claude/agents/` and `.claude/context/`, if the project has them, so the whole team gets the same specialists.
- **Commit** `.factory/guardrails.json`, which a build needs, and `.factory/config.json` and the [lens file](#critic-lenses) if the project has them.
- **Ignore** `.claude/workflow/` — it holds machine-local config (`project-config.json`) and transient per-feature state (`{FEATURE-ID}-context.json`) that should not be shared. `factory init` adds this to your project's `.gitignore`:

  ```gitignore
  .claude/workflow/
  ```

  Because `project-config.json` is ignored, each fresh checkout needs it written again, see [Project config](#project-config).
  A project that keeps the defaults needs none.

## Tiers

| Tier | Typical | Ceremony |
|---|---|---|
| Small | Clear bug fix, config change, local refactor | No spec; state the files and proceed |
| Medium | A feature within one module, an internal interface change | Spec, goldfish (≤ 2 rounds), critic and lens critics optional |
| Large | Public/cross-team APIs, migrations, security or money paths | Spec, goldfish (≤ 3 rounds), critic plus optional lens critics (≤ 2 rounds) |

Size by risk and blast radius, not lines of code. Review loops are capped; when a cap is hit,
the residue goes to you instead of looping again.

## Critic lenses

A lens critic checks a design for one kind of risk, from a checklist. The factory bundles six:

| Lens | For designs with |
|------|------------------|
| `security` | authentication, authorization, secrets, personal data, money, untrusted input |
| `data` | schema changes, migrations, deletes, backfills |
| `api` | a public, cross-team or externally consumed interface |
| `concurrency` | shared state, parallel workers, retries, scheduled jobs |
| `ddd-hexagonal` | a domain model, aggregates, ports or messaging, in a backend with DDD and ports and adapters |
| `frontend` | screens, components or client state |

The design session proposes up to two of them, for medium and large tickets, and adds only those you confirm.

A project can add lenses of its own: name a file in `lensFile` (see [Project config](#project-config)), with
one `## <name>` heading per lens, a "Use when:" line and a checklist, like the bundled
[critic-lenses.md](../factory/references/critic-lenses.md). These do not count against the
limit of two. Commit the file, so that a ticket's worktree has it too. Project conventions belong in `AGENTS.md`,
or `CLAUDE.md` where that folder has no `AGENTS.md`, and in `.claude/rules/`, which every phase already follows.

## Project config

`.claude/workflow/project-config.json` is optional, and written by hand:

```json
{
  "specDir": "docs/specs"
}
```

`roadmapFile` is optional and unset by default. Set it (e.g. `"roadmapFile": "ROADMAP.md"`)
only if the project keeps its tickets in a file rather than an issue tracker: the design session then
reads a ticket's entry from it, and the close session of `factory close` marks the ticket complete.

`discoveryDir` is optional and defaults to `docs/discovery`: the folder of the
[discoveries](#discovery), one subfolder per feature slug. The design session reads a discovery from there
when a ticket's description or roadmap entry references it. Set
`"discoveryDir": "docs/ideas"` to use another folder.

`lensFile` is optional and unset by default: a path from the repo root to the project's own
[critic lenses](#critic-lenses), for example `"lensFile": ".claude/critic-lenses.md"`. If the file is
missing, the design session says so and uses the bundled lenses.

`jira` is optional, see [Jira](#jira).

The factory has a config of its own, `.factory/config.json`, which is committed; see
[Config keys](../factory/README.md#config-keys). If the project's `specDir` is not `docs/specs`, it has to
be in both files.

## Specs

A spec is what the design session writes and `factory build` builds. Specs are grouped by ticket prefix, so
each team's specs share a folder, and the files that belong to a spec are beside it:

```
docs/specs/
  token-ledger/
    TRA-1544.csv
  tra/
    tra-1544-schedule-without-file-proxy.v1.md               the spec
    tra-1544-schedule-without-file-proxy.v1.approval.json    who approved which text, from factory approve
    tra-1544-schedule-without-file-proxy.v1.close.md         the close record, from factory close
    tra-1544-assets/                                         only when the ticket had images
docs/builds/
  tra-1544-v1-<run>.md                                       one build report per run
```

All of these are committed, so developers can review them and later sessions can read why the code is
the way it is: a commit's ticket prefix leads straight to its spec. The design session reads earlier
specs for the area it is changing and lists them under Earlier specs in Context. The format is in
[factory/spec-template.md](../factory/spec-template.md), and `factory template` prints it.

**A spec has no status and is never edited once it is approved**, not by the build, not by the close and
not by a later ticket. What happened is in the other files:

- It is approved when its approval file exists. The approval holds the hash of the text, and the build
  refuses a text that differs.
- It is built when a build report says `result: passed`.
- **A correction is a new version**, a file of its own ending in `.v2.md`, which says under its title what
  changed from version 1 and is approved again. The highest version counts, and the earlier ones stay beside it.
- Its **close record** holds what people judged afterwards: the manual criteria, what was done with
  review findings and later commits, the retrospective, and which earlier specs this ticket `supersedes`
  or `changes`. `factory close` checks those parts and adds the facts: hashes, commits, cost, tokens.

So whether an earlier spec still holds is in the close records of later tickets, and the code wins when
they disagree. Specs are never moved to an archive, because moving them breaks every link to them.

**Docs from before 3.0.0** have another format, with a `status` and an As-built section. They stay as
history, and the design session reads them. They can no longer be built or closed; see
[From older versions](upgrading.md#from-older-versions). Before 2.5, they went into a flat `designDir` (default
`docs/design`). They are still found there.
`docs/specs/archive` from the pre-2.0 pipeline stays where it is and is still scanned for rule
citations.

## Discovery

A discovery is for the step before a ticket exists: an idea that has to be understood and explained before it can be
split into tickets. The factory writes none, but the design session reads one: when the ticket's description or roadmap
entry names a path under `discoveryDir`, it reads the latest `<date>-discovery.md` in that folder, and the sources of
the diagrams in it, as input on intent and scope. The skill `/phiwer:wf-discover` of the plugin in
[claude-workflow](https://github.com/phiwer/claude-workflow) writes them in that form.

## Jira

Optional. A `jira` block in `project-config.json` turns it on, for a Jira MCP server that your agent sessions have. It is
described in [factory/references/jira.md](../factory/references/jira.md#config-schema), and an agent session can fill it in
from there.

`statuses` maps the two workflow states to your Jira status names (for example `"inReview": "Code Review"`); on a
mismatch the session asks once and remembers the answer. To stop a prompt on every call, allow `mcp__<server>` in
`.claude/settings.local.json`, and have git ignore that file. With `jira` absent or `enabled: false`, nothing about
Jira happens.

The flow, with the Jira key as the ticket ID:

| Phase | In Jira |
|---|---|
| The design session | Fetches the ticket. Offers a before/after refresh of a vague title or description (updated only on your confirmation). Moves it to In Progress and comments at the milestones: started, design chosen, review rounds that changed the design, and the design agreed in the session, with `factory approve` and the build to follow. |
| `factory approve`, `factory build` | Nothing: the factory does not know about Jira. |
| `factory close` | The close session posts a comment on the build (who approved the spec and when, the result, chunks and attempts, the review), then a closing comment (what was delivered, whether every criterion holds, any skipped updates). Moves the ticket to In Review. |

Comments are kept short for people watching the ticket: a headline and two or three short lines on the problem, the decision or what was delivered, and the outcome. No file lists, shas or process narration.

Small-tier tickets get a files-to-touch comment and a summary, and move to In Review after the
implementation, since no `factory close` runs for them.

Only the orchestrating session calls Jira; subagents never do. The failure policy is stop and
ask: when a call fails, the session shows the error and asks whether to retry, skip that update
(it is listed by the close session) or stop using Jira for the ticket. Comments already posted are recorded in the ticket's context file, so a resumed
session does not repost them. The shared rules live in `factory/references/jira.md`.

## Token usage

Each session (design, close, and any resumed `-s2`, `-s3` sessions) records its token
usage — main session **plus every subagent it spawned** — into the context file and a row in
`{specDir}/token-ledger/{TICKET}.csv`. Every `factory build` run adds its own row, under the phase
`wf-build`. Next to that `scope=phase` row, the ledger gets one
`main` row per model and effort the session ran on and one `subagent` row per agent type,
model and effort (dispatch count, outcomes, tokens by type), so models can be compared per
role. `factory close` sums the ledger per phase in the close record; ledgers from before 3.0.0 end with
an `ALL_PHASES_TOTAL` row instead. The ledger is one file per ticket so that branches working on different tickets
never edit the same file; read it all by globbing the directory. Versions before 2.10 kept a
single `{specDir}/TOKEN_LEDGER.csv`, which is no longer written; convert it with
`record-token-usage.py --mode split --ledger {specDir}/TOKEN_LEDGER.csv --ledger-dir
{specDir}/token-ledger` and delete it. Commit the ledger: it is the only durable, cross-feature record
of what each ticket cost and who ran it.

## Session cost

The build runs outside the design session, with a fresh builder per chunk, so the design's context
never pays for diffs and test output. A build has cost limits, per LLM call and per run, in
`.factory/config.json`. Two habits handle the rest, because **cache-read on a large accumulated context
is the dominant cost driver** (far more than generation):

- **Close with `factory close TRA-1`** in a terminal: it starts a fresh session, not the one that made the
  design, which has all it needs in the spec, the build report and git. A long design can also go on in a fresh session, started with
  `factory design TRA-1`: the design session resumes from the spec.
- **`/clear` between unrelated ad-hoc tasks**, so you're not re-reading the previous task's
  transcript.

Run `/usage` to see this directly.
