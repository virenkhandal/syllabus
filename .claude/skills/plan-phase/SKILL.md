---
name: plan-phase
description: Break one curriculum phase into daily tasks, print them on the reMarkable planner's day pages, prepare the phase's readings as tablet documents and push everything to the tablet. Use when a phase is starting or close, or when the user asks to plan a phase, update planner tasks, or push the planner.
---

# Plan a curriculum phase into the reMarkable planner

Everything lives in the repository root (the folder holding `planner.py`):

- `plan.json` — source of truth: `settings`, `categories`, `phases`, and `days` (date → `{note, tasks}`).
- `planner.py` — renders `plan.json` to `Planner.pdf`.
- `push.sh` — regenerates, backs up the tablet copy to `backups/`, then replaces the PDF on the tablet in place.
- `library.json` + `library.py` — per-phase readings and write-up pages, built into the bucket and uploaded to the tablet.
- `<bucket>/curriculum.md` — the curriculum (the bucket path is `bucket` in `library.json`, default `bucket/`).
- `examples/` — the exact file formats.

If `plan.json` is missing, the planner has not been set up: use `/build-curriculum` first.

## Steps

1. **Pick the phase.** Use the one the user names. Otherwise run `date`, read `phases` in `plan.json`, and take the phase that starts within the next ~10 days or is under way with no tasks in `days`.
2. **Read that phase in `curriculum.md`**: sections, resources, tasks, mini-projects, phase project.
3. **Draft the daily breakdown.**
   - Size each day to the time budget stated in `curriculum.md`. Short days get 1–2 tasks, long days 2–3.
   - Keep one light catch-up day per week. The final week closes out the phase project.
   - Every resource, mini-project and the phase project must land on some day.
   - Each task: `text` (one concrete action), `cat` (a key of `categories`), `tag` (the section id such as `2.3`, or `Project`), and `"optional": true` for stretch items.
   - Each day's `note` says what kind of day it is, for example `45–90 min`, `3–5 hours`, `Light catch-up`, `Holiday`.
   - If earlier phases exist in `days`, follow their conventions.
4. **Show the draft and get approval** before writing anything. Present it as a per-day list.
5. **Write the approved days into `plan.json`.** Do not change days before today: handwriting already sits on those pages.
6. **Build the phase's reading library.** Add the phase to `library.json` and run `./library.py <phase> --upload`. It stores PDFs in the bucket, uploads them to `<remote_root>/<folder>` on the tablet, and never overwrites documents already there.
   - Include only what the user asked to have as documents (default: papers, PDFs, articles and blog posts; not docs sites, repos, videos or books).
   - Add a `writeup` item for each mini-project and the phase project, with the curriculum's build / done-when text.
   - Name documents `<section id> <short title>` (for example `2.2 FlashAttention paper`, `2.2 Note - ...`) so they sort by section. Avoid `/` and `:` in names.
   - Look at a rendered page of each article before uploading. Fix overlays or tiny text in `library.py` rather than uploading a bad render.
   - Give each task that uses a document a `"ref": ["<document name>", ...]` list in `plan.json`. The names print under the task. The tablet cannot link from one document to another, so the printed name is how the user finds it.
7. **Push** with `./push.sh`. If `rmapi` is not authorised, ask the user to run `rmapi ls` in a terminal and enter a one-time code from https://my.remarkable.com/device/browser/connect.
8. **Report** what was added, what was left out of the library and why, and whether the push succeeded.

## Rules that protect the user's handwriting

- Never change `settings.start`, `settings.months` or `settings.device`, and never add or remove pages in `planner.py`. The in-place replace keeps ink aligned only while every page stays where it is.
- Never use `rmapi put --force`; it deletes all annotations. Only `--content-only`, which `push.sh` already does.
- Never put readings inside the Planner PDF. They are separate documents.
- The tablet document is named `Planner`; the PDF must be `Planner.pdf`.

## Colours

Printed task colours come from `categories` in `plan.json`. They are meant to match the pen colours the user writes each kind of task in, so do not add, rename or recolour a category without asking. If the user reserves a pen colour for ticking off or for notes, never print tasks in it. Phase bands on the month and year views use their own muted palette.
