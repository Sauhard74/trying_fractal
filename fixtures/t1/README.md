# Fixture T1 — `devkit` CLI (separable build)

This is the evaluation's T1 task: build a `devkit` CLI package with four
subcommand groups (slugify, mdstats, diffsummary, csv2json/json2csv) — a
cleanly separable build (one module per subcommand + dispatcher + README),
the case fractal's tree-spawning is designed for. Both run arms (fractal tree
/ single `claude -p` session) receive the exact text of `spec.md`, verbatim,
and nothing else; they start from a copy of `seed/` (a bare README stub — no
`.git`; each run git-inits its own copy). `acceptance/` is hidden from the
agents: at scoring time it is copied INTO the finished run repo and run as
`pip install -e . && pytest acceptance/ -v` (the suite is self-contained —
sample inputs are embedded literals, and it invokes the installed `devkit`
console script via subprocess). `reference/` exists only to prove the
acceptance suite is achievable; it must never be copied into a run repo or
shown to an agent.
