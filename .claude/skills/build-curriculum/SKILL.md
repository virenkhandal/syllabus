---
name: build-curriculum
description: Turn a list of discovered learning resources into a phased curriculum and set up the reMarkable planner for it. Use once per topic, when the user has resources from a research agent (a file, a pasted list or a URL) and wants a curriculum, or asks to set up the planner.
---

# Build a curriculum from discovered resources

This is the one-time setup. `/plan-phase` then runs once per phase.

Everything lives in the repository root (the folder holding `planner.py`):

- `plan.json` — the planner's source of truth: `settings`, `categories`, `phases`, `days`.
- `library.json` — where documents go (`bucket`, `remote_root`) and each phase's reading list.
- The bucket (default `bucket/`) — `resources.md`, `curriculum.md` and the built PDFs under `library/`.
- `examples/` — a small worked example of all three files. Read it for the exact formats.

If `plan.json` already exists, stop and ask: a planner is already set up, and replacing its date range would misalign handwriting on the tablet.

## Steps

1. **Find the resources.** Use what the user gives (file, paste or URL). Otherwise look for `resources.md` in the bucket. If there is nothing, point the user at `docs/discovery-prompt.md` and stop. Save pasted or fetched resources to `<bucket>/resources.md` so later sessions and other agents read the same list.
2. **Ask for the constraints** you cannot infer, in one go:
   - start date, and hours available on weekdays and weekends
   - the goal: what they want to be able to do at the end
   - which tablet (`paper-pro` or `rm2`) and which tablet folder documents go in (for example `/Study/<Topic>`)
   - where the bucket lives: the default `bucket/`, or a folder synced by Google Drive, Dropbox or iCloud
   - task categories and colours, if they colour-code (default: one category, `study`, in blue)
   - what to prepare as tablet documents (default: papers, PDFs, articles and blog posts; not docs sites, repos, videos or books)
3. **Design the curriculum.**
   - Group the resources into topics. Drop duplicates and anything weaker than another resource covering the same ground; say what was dropped.
   - Work out which topics depend on which, and order them so nothing is used before it is taught.
   - Split the order into phases sized to the time budget (four weeks is a good default), each with 3–6 numbered sections (`1.1`, `1.2`, …). Leave a buffer week after every two or three phases.
   - Give every section a small build-something project with a "done when" test, and every phase a larger project that uses the whole phase.
   - Check the total: estimated hours per phase must fit the budget. Cut scope rather than squeeze.
4. **Show the outline and get approval**: phases with dates, sections, and what was cut. Revise until the user agrees.
5. **Write `<bucket>/curriculum.md`** in the format of `examples/curriculum.md`: per phase a title and date range; per section its week(s), resources (type, title, URL), tasks, and the mini-project's build / done-when text; then the phase project.
6. **Write `plan.json`** with `settings`, `categories`, `phases` and an empty `days`. Set `settings.start` to the month the curriculum begins and `settings.months` to cover the whole curriculum plus two spare months. These two values can never change afterwards, so confirm them with the user.
7. **Write `library.json`** with `bucket`, `remote_root` and an empty `phases` object.
8. **Check the tools**: `uv --version` and `rmapi version`. If `rmapi` is missing, send the user to https://github.com/ddvk/rmapi/releases. If it is not authorised, ask them to run `rmapi ls` in a terminal and enter a one-time code from https://my.remarkable.com/device/browser/connect.
9. **Push the planner** with `./push.sh` and tell the user to look for "Planner" on the tablet.
10. **Hand over** to `/plan-phase` for the first phase.

## Rules

- The curriculum is the user's. Present the design and wait for a yes before writing files; never push to the tablet before step 9.
- Keep every resource's URL exactly as discovered. If a link is dead, say so; do not substitute a guess.
- `curriculum.md` is the single description of the curriculum. `/plan-phase` reads it, so anything not written there is lost.
