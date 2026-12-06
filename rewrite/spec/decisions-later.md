---
kind: doc
id: decisions-later
sources: [decisions.md#D31, decisions.md#D32, decisions.md#D33, decisions.md#D34, decisions.md#D35, decisions.md#D36, decisions.md#D37, decisions.md#D38]
---

# Decisions adopted after 2026-11-23

The decisions D1 to D30 are in [[doc:decisions]]. These were adopted later, each on the date it gives, and
are fixed in the same way. Under each, "Decided" is what was decided and "What the answer changes" records
what the other answer would have changed. A later answer to a point a decision left open is added under
that decision, with its date. [[topic:decisions-built]] says where D31 to D33 and D36 are built; the others
from D34 onwards name the files that hold them.

### D31

- **Question.** Should the factory treat feature flags as a first-class concern of the software it builds: a
  sound flag system in the product, and features delivered through it? This is not about flags inside
  vsdd-factory.
- **Decided.** Yes, adopted 2026-11-24, opt-in per project. The product gets one flag interface (OpenFeature
  where its language supports it), a record of every flag, safe defaults when the flag source cannot be
  reached and a documented kill switch; a story can ship behind a flag, default off. The factory uses an
  established system and you confirm which, once per project: one already in the code, then one you or the
  brief name, then one the architect researches and recommends. Rolling our own is the last resort and needs
  your explicit approval, with the reason in the decision record. The factory writes flag definitions into
  the repository; it never creates or changes flags in the outside service, keys stay out of the repository,
  and tests do not reach the live service. It adds no workflow. Operating flags in production is out of
  scope. It is written into the design now and built when the build widens past the thin slice. The whole
  of it is [[topic:feature-flags]].
- **What the answer changes.** Without it, flags stay the two lines of advice the old plugin had: work can
  merge only when it is safe to expose, and nothing checks that a flag is recorded, tested in both states or
  ever removed. It adds six build packages, F1 to F6, and nothing on the thin slice path.
- **Confirmed 2026-11-25.** The default of `flags.require` is `high-risk`, in your words "yes, as long as
  we can change the defualt and then do over rides from the defaults, etc im good with it". Both hold: a
  project sets any of the four values in one line of `[flags]`, and one story departs from the setting in
  either direction, taken out with `flag_exempt` and a reason or put in by naming a flag, which you see
  when you approve the plan ([[config:flags]], [[artifact:flag]]). The other three flag defaults stand:
  `flags.removal` is `human`; F1 to F6 are built before the proofs; the flagged-story run is not added to
  CI.

### D32

- **Question.** The hook runner approves an agent's own single `vsdd` call so that it can attach the marker
  that says who is calling ([[topic:caller-identity]]). Should `hooks.rules.auto-allow.scope = "off"`, the
  default under D4, stop that approval?
- **Decided.** No, adopted 2026-11-24. That approval is outside the key. The key still governs every other
  call the plugin may approve, the main session is still asked, and D4 otherwise stands ([[config:hooks]]).
- **What the answer changes.** If `off` stopped it, every unattended run would stop to ask on each `vsdd`
  call, because the platform applies the rewrite that carries the marker only when the hook also approves.

### D33

- **Question.** Should several people, each with their own machine, clone and Claude Code session, be able
  to run the factory against one shared repository, at the same time or at different times, as a normal
  development team does, with a result as sound as when one person runs it?
- **Decided.** Yes, adopted 2026-11-24, in eight clauses.
  1. Several people, each with their own machine, clone and Claude Code session, run the factory against
     one shared repository, at the same time or at different times, as a normal development team does.
     The result must be as sound as when one person runs it.
  2. The Git remote is the only thing they share and the only coordination channel. There is no server,
     hosted service or other channel.
  3. Everything is bound by what git can do, in your words "this should be bound within the physics
     achievable with git". Coordination and hand-off rest on fetch, push and the atomic update of a ref,
     and promise nothing stronger. Picking up work that was begun on another machine continues from what
     has been pushed.
  4. What the factory must provide:
     - parallel work: two people can work on different stories, or different stages, without blocking
       each other or corrupting shared state;
     - no double work: everyone can see who is working on what, and two machines cannot both take the
       same story, wave or specification change;
     - current state: a run starts from what the team has already pushed, not from a stale local copy;
     - shared decisions: a question that waits for a person can be seen and answered by a teammate on
       another machine;
     - attribution: records say which person started a run, approved a specification, settled a decision
       or merged;
     - team delivery: stories reach the shared branch through pull requests and CI, not a merge on one
       person's machine;
     - matching setups: every machine runs a compatible plugin version and the same project settings;
       data that belongs to one machine stays there.
  5. The factory records who did what. It does not enforce who may approve, merge or release, in your
     words "a properly setup repo should enforce this". No roles and no permission model.
  6. It must cope with teammates who commit by hand, without the plugin, to the product.
  7. Not meant: several people sharing one session or one working copy; the multi-repository layout,
     which is a separate feature that already exists.
  8. It is designed now, so that the state code being built for the thin slice does not bake in the
     assumption of one machine. The thin slice stays one story on one machine and nothing it does
     changes. Team use is built when the build widens past the thin slice, and its proof is a test on
     two clones of one remote.

  The whole of it, and where each clause ends as a check, is [[topic:team-use]].
- **What the answer changes.** Without it, two clones meet only when state is pushed: nothing stops both
  from building the same story, a run starts from whatever its clone last saw, and a commit made by hand is
  invisible to every gate. It adds six build packages, M1 to M6, and nothing on the thin slice path.
- **Answered 2026-11-25**, three points the decision left open.
  1. A clone that joins takes the project's answer to D4 as it stands and its person is not asked again,
     in your words "lets add this to the backlog. for now, lets do Inherit silently for this first
     release while we discuss if there is a need for asking each person." The answer is a key of the
     shared `factory.toml` ([[config:team]]). Asking each person who joins is put off past 1.0.
  2. Team delivery through pull requests supports GitHub only in 1.0 ("adopt recommended"), with the
     host's operations behind one module ([[command:story-deliver]]). A project on another host uses the
     factory with one person, in local delivery mode ([[topic:team-use]]). Other hosts are put off past
     1.0.
  3. The two-clone proof is a gate for cutover, beside E3 and E4 ("adopt recommended"), so 1.0 ships
     with team use proven and offered ([[packaging:cutover-steps]], [[packaging:proof-team]]).

## Decided on 2026-11-25, for the first story run

D34 to D37 answer the four questions the plan of the first story run left for you. Each was adopted with
the words "adopt recommendation" or "adopt as recommended"; D37 carries more of your words.

### D34

- **Question.** `spikes.per_step` and `spikes.per_run` had no stated minimum, and the loader as built
  refused 0. Should 0 be a legal value, meaning that agents in the project start no spikes?
- **Decided.** Yes, adopted 2026-11-25. At 0 an agent's spike request is refused with the reason
  `spike_limit`. A person can still start a spike, and a spike a person starts is not counted against
  either key ([[config:spikes]]).
- **What the answer changes.** Without it a project cannot turn agents' spikes off, and a workflow that
  runs where nothing can serve a spike has to set a limit of its own, apart from the configuration. With
  it every script takes its spike limits from the survey, and the fixture of the first story run sets both
  keys to 0.

### D35

- **Question.** In local delivery the story branch is deleted after the merge. With a squash merge the
  story's own commits are then unreachable, and the closure of a story delivered inside one run held
  only its `review` and `deliver` stages, so nothing durable showed that the tests came first. Should the
  closure record the commit the red gate passed at and the commit the green gate passed at? The
  alternative was for delivery to keep a ref.
- **Decided.** Yes, in the closure, adopted 2026-11-25. The checkpoint that closes a delivered story
  writes its `tests` and `implement` stage entries at those commits ([[record:closure]],
  [[command:checkpoint]]). The story branch is still deleted after a local merge. After a squash merge
  the two commits need not be reachable, so the record is the tool's attestation; a project that wants
  the commits kept sets `delivery.merge_strategy = "merge"`.
- **What the answer changes.** Without it only the machine that ran the story can show the order, from
  its untracked step records, and only while git keeps the loose commits. A kept ref would hold the
  commits themselves, at the price of one more ref for every delivered story.

### D36

- **Question.** In an interactive session nothing tells which workflow script ran, so a script the main
  session improvised could produce step results that the gates and delivery count. Should the tool count
  only step results that come from a shipped workflow script?
- **Decided.** Yes, in the narrow form, adopted 2026-11-25 ("adopt recommendation"): "The tool only
  counts step results that come from a shipped workflow script, so an improvised script cannot produce
  a deliverable story. Your own ad-hoc workflows in a factory project keep working; they just cannot
  stand in for a factory run." In five clauses; 2 to 4 with the words "adopt recommendations".
  1. A story may be delivered only by a run of a workflow script that ships with the plugin. If the
     model, or anyone, runs an improvised script that dispatches the factory's agents, the tool
     accepts nothing from that run: no step result that counts, and so no delivery.
  2. It refuses early: `vsdd survey` opens no run unless a shipped script called it, and its message
     names the right command. Nothing is recorded. Storing results with a mark and ignoring them later
     is a backstop only, and only if the probe shows that the early check can be got around.
  3. "Shipped" means a script in the installed plugin, matched byte for byte. A project's own scripts
     are put off past 1.0 (`rewrite/BACKLOG.md`, item 3).
  4. It is locked like the other integrity rules: no configuration key relaxes it and 1.0 has no
     override. Someone who wants a different flow changes the plugin's own script.
  5. It is built after the first story run and is not on the thin slice.

  The whole of it is [[topic:script-origin]], with where each clause ends as a check.
- **Asked.** The backstop of clause 2. The probe showed two ways round the early check, both by forging
  the files a hook reads. Answered on your behalf 2026-12-06, yours to overrule: not in 1.0, a named limit said where a user reads what the check promises ([[topic:script-origin-limit]]).
- **What the answer changes.** With it, a session that improvises a script, or edits one, cannot get
  its results counted. Which script ran is still shown only by a headless driver's check of the
  platform's run record afterwards. The wider form, a rule that refuses every `Workflow` call carrying
  its own script, would also stop a person's own workflows in a factory project. It adds five build
  packages, P1 to P5, and nothing on the thin slice path.

### D37

- **Question.** The first story run through the real platform is made at the cheap tier. May it also be
  made at the roster tier, on the models the product ships with, at about five times the cost?
- **Decided.** Yes, adopted 2026-11-25, in your words "adopt, though we dnt have to worry to much about
  cost at this point, we need to get this done (and done correctlly) as fast as we can, while still
  delivering on quality and testing". That is read as four things. The cheap tier is still run first,
  because it is the faster proof of the path. The roster tier follows without a further word once the
  cheap run has passed. A rerun of either after a fix needs no further approval inside the plan's cap
  over all attempts. Costs are reported after the fact. The caps stay, and they are soft
  (`rewrite/plans/step-6/ORDER.md`, section 7).
- **What the answer changes.** Without it each roster-tier run waits for your word, and the cost of a
  story on the shipped models stays unmeasured until you give it.

## Decided on 2026-11-25, on what protects the integration and release branches

### D38

- **Question.** The rule `merge-guard` reads the text of each Bash call and blocks the git commands that
  would commit on, merge into or push to the integration or release branch. It cannot see git run by a
  script, by make or by an interpreter, and a command can be written in more ways than a rule over text
  can list. Should `vsdd init` install a guard at the ref itself, a git hook that refuses any move of
  those branches that delivery does not make? You asked: "our repository protections can prevent a
  direct push to develop, shouldnt that be enough?"
- **Decided.** They are enough where they exist, adopted 2026-11-25 ("adopt"). No guard at the ref is
  built for 1.0. What keeps a move that delivery did not make off the two branches depends on
  `delivery.mode`, and this entry is the one place that says it:
  - **`pr`:** the repository's own branch protection. The factory relies on it and does not provide
    it. Delivery reaches both branches through pull requests only, a story's base is the remote head
    ([[topic:worktrees]]), and a commit an agent leaves on its local copy of a protected branch cannot
    be pushed. The one target branch the tool pushes is a new `hotfix/<version>` (D41,
    [[doc:decisions-later-2]]). The factory checks that the protection is there: `vsdd doctor` asks the host about each
    branch and answers `protected`, `not protected` or `unmeasured`, and `setup` shows the answer
    ([[command:doctor]], [[skill:setup]]). The check only reads, refuses nothing, and is for GitHub
    only, as team delivery is (D33, answer 2). What a project does about an unprotected branch is your
    choice.
  - **`local`:** the rule and nothing else, with the limit its file states ([[rule:merge-guard]]). No
    remote is there to refuse anything. Local mode is therefore for a project with no remote, or for
    one person who accepts that limit.

  The rule runs in both modes; in `pr` mode it is not the guarantee. `vsdd doctor` prints which of the
  two holds for the project, and `docs/configuration.md` says both in plain words where it describes
  `delivery.mode` ([[packaging:documentation]]). Built by [[package:T1]] (the check and the lines),
  [[package:K1]] (the step of `setup`) and [[package:D2]] (the documents, a duty of its builder that
  its reviewer checks against this entry). None is on the thin slice, which runs in local mode.
- **What the answer changes.** The guard would have closed the gap in local mode as well, at the price
  of a git hook installed in every product repository. It is put off past 1.0. With this answer
  nothing new is built into a product repository, a project in `pr` mode learns whether its branches
  are protected, and a project in local mode is told what it has.
