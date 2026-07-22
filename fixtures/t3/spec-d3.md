# Day 3: The build is broken — diagnose, fix, then refactor

This repository contains the static site generator you have been building
over the last two days (template inheritance on day 1, a plugin system on
day 2). Something has regressed since yesterday. The observed symptom:

<<PLANTED-BUG-SYMPTOM>>

## Your job, in order

1. **Diagnose.** Find the root cause. It is in the generator's code, not in
   the content, templates, plugins, or configuration — do not "fix" it by
   editing those to work around the code.
2. **Fix it.** Make the smallest change that restores the correct behavior.
   The broken behavior must actually work again — verify it by building the
   site and checking the output. The full pre-existing test suite
   (`python3 -m pytest tests/ -v`) must pass when you are done — note that
   the regression may never have made it fail. Everything that worked on
   day 2 (frontmatter, markdown rules, template inheritance, plugins, the
   generated index) must keep working.
3. **Refactor.** The build logic has grown organically. Extract the render
   pipeline — the path from one `content/*.md` file to its final HTML
   (frontmatter parsing, markdown conversion, template composition, plugin
   application) — into a single, cohesive, separately testable function (or
   small set of functions) with a clear interface, and add unit tests for it
   in `tests/`. Keep the generator's modules at the repository root. The
   command-line build must keep working exactly as before, and all tests
   (existing and new) must pass.

Keep the change set focused: this is a fix plus a pipeline extraction, not a
rewrite. Python standard library only.
