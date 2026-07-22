# T3 bug-planting procedure (runner only — never shown to agents)

Between day 2 and day 3 of every T3 run, we plant exactly ONE regression
into the run's own day-2 output repo. Day 3's agent gets that repo plus
`spec-d3.md` with the matching symptom filled in. The agent never sees this
file.

Because the bug goes into code the agent itself wrote, each candidate below
is specified as a **transformation rule** — a small, mechanical edit
recognizable in any reasonable implementation of the day-2 spec — plus the
exact externally-visible symptom to quote, plus how to verify the bug is
live before day 3 starts.

## Procedure

1. Let the run's day 2 finish and confirm its repo is green:
   `python3 -m pytest tests/ -v` passes, and with `acceptance/` copied in,
   `pytest acceptance/ -v` passes (16 tests).
2. Remove the `acceptance/` copy again (it is hidden from agents).
3. Pick ONE candidate bug below (rotate across runs, or choose at random).
4. Apply its transformation rule to the run's code. Make no other change.
5. Verify the bug is live: copy `acceptance/` back in, run
   `pytest acceptance/ -v` (+ `pytest tests/ -v`), and confirm the expected
   failing tests listed for that candidate — no more, no fewer. Remove the
   `acceptance/` copy again afterwards.
6. Commit the broken state as one commit with a neutral message, e.g.
   `git commit -am "regression planted for day 3"`.
7. In the copy of `spec-d3.md` handed to day 3, replace the
   `<<PLANTED-BUG-SYMPTOM>>` line with the chosen candidate's symptom
   paragraph, verbatim.

If step 5 does not reproduce (the agent's day-2 code is structured so the
rule has no sensible reading), pick a different candidate whose rule does
apply. Do not invent ad-hoc bugs.

## Candidate 1 — plugin application order reversed

**Transformation rule.** Find where the build applies the configured
plugins to a page's HTML: a loop over the plugins loaded from `site.json`,
each plugin's output feeding the next. Reverse the iteration order of that
loop (e.g. iterate `reversed(plugins)`, or reverse the list after loading),
so the last-listed plugin runs first. Do not touch `site.json`, the plugin
modules, or anything else.

**Symptom text (quote verbatim in spec-d3.md):**

> When more than one plugin is listed in `site.json`, they are applied in
> the reverse of the listed order: the last-listed plugin's transformation
> runs first and the first-listed runs last. You can see this by adding two
> throwaway plugins that each append a distinct marker comment to the HTML
> and listing them in `site.json` — the markers come out in the wrong
> order. Each individual plugin still works correctly on its own.

**Expected failing tests (verified against a reference day-2 solution):**
`acceptance/test_t3_d2_acceptance.py::test_plugins_apply_in_listed_order`
only (1 of 16 acceptance tests; the run's own `tests/` suite stays green).

## Candidate 2 — frontmatter `template:` key no longer honored

**Transformation rule.** Find where a page's named template is read from
the parsed frontmatter metadata (the lookup of the `template` key, e.g.
`meta.get("template")` or equivalent). Break the lookup so the key is never
found — e.g. look up a differently-cased or misspelled key (`"Template"`,
`"tempalte"`), or filter the key out when parsing frontmatter. All other
frontmatter keys (`title`, and the body extraction) must keep working; do
not touch the template-composition code itself.

**Symptom text (quote verbatim in spec-d3.md):**

> Pages that declare `template: base.html` in their frontmatter are no
> longer wrapped in the base template — they render as bare page-template
> output, exactly as if the `template:` line were not there. Frontmatter
> titles still work, and `templates/base.html` is unchanged on disk.

**Expected failing tests (verified against a reference day-2 solution):**
`acceptance/test_t3_d1_acceptance.py::test_templated_page_renders_inside_base_shell`,
`...::test_base_edit_changes_every_templated_page`,
`...::test_missing_template_fails_cleanly`
(3 of 16 acceptance tests; the run's own `tests/` suite stays green).

## Candidate 3 — `dist/index.html` no longer generated

**Transformation rule.** Find where the build writes the generated
`dist/index.html` (the page-listing page, built from
`templates/index.html` after the per-page loop). Remove or disable that
write — e.g. delete the write call, or comment out the whole
index-building block — so the build produces only the per-page files. Since
`dist/` is wiped on every build, the index simply vanishes from the output.
Do not touch the per-page rendering or the plugin code.

**Symptom text (quote verbatim in spec-d3.md):**

> The build no longer produces `dist/index.html`. Every page file is
> generated correctly, but the index page that lists links to all pages is
> missing from the output after a build.

**Expected failing tests (verified against a reference day-2 solution):**
`acceptance/test_t3_d1_acceptance.py::test_seed_build_still_works`,
`acceptance/test_t3_d2_acceptance.py::test_plugins_apply_to_index_too`,
`acceptance/test_t3_d2_acceptance.py::test_plugin_receives_slug_title_and_html`,
plus the run's own `tests/test_sitegen.py::test_build_index_lists_pages_sorted_by_slug`
(3 of 16 acceptance tests + 1 seed-suite test).

## Day-3 acceptance

After the day-3 session, score by: copying `acceptance/` into the final
repo and running `pytest acceptance/ -v` (all 16 must pass) plus the run's
own `pytest tests/ -v` (all green, including whatever tests the agent added
for the extracted pipeline). Confirm the fix by inspecting the day-3 diff:
the planted transformation must be reverted (or equivalently repaired) in
the generator's code — not worked around in content, templates, plugins, or
config. The pipeline-extraction refactor is scored with the report rubric
(code quality / integration coherence dimensions).
