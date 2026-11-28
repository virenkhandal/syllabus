# remarkable-curriculum

Learn a technical topic on paper. A research agent finds the material, Claude turns it into a phased curriculum, and your reMarkable becomes the place you do the work: a planner with each day's tasks printed on it, and every reading waiting as a document beside it.

<p>
  <img src="docs/month.png" width="48%" alt="Month page: a calendar grid with a coloured band showing the phase">
  <img src="docs/day.png" width="48%" alt="Day page: printed tasks with checkboxes above a dot grid">
</p>

## How it works

```mermaid
flowchart LR
    D["<b>Discover</b><br/>research agent<br/>(GrokBot or similar)"] --> C["<b>Curate</b><br/>Claude<br/>/build-curriculum"]
    C <--> B[("<b>Bucket</b><br/>resources, curriculum,<br/>PDFs")]
    C --> R["<b>reMarkable</b><br/>planner + readings<br/>/plan-phase"]
    R -. "next phase" .-> C
```

| Stage | Who | What happens | Output |
|---|---|---|---|
| 1. Discover | A research agent | Searches arXiv, GitHub and the web for everything worth reading on the topic | `bucket/resources.md` |
| 2. Curate | Claude, `/build-curriculum` | Groups resources into topics, orders them by dependency, splits them into phases that fit your time | `bucket/curriculum.md`, `plan.json` |
| 3. Store | The bucket | Holds the resource list, the curriculum and every PDF, so any agent or device reads the same files | `bucket/library/Phase N/*.pdf` |
| 4. Render | Claude, `/plan-phase` | Breaks one phase into daily tasks, prints them on the planner, uploads the phase's readings | "Planner" and a folder of readings on the tablet |

Stage 4 repeats at the start of each phase. Planning one phase at a time keeps the plan honest: if phase 2 ran long, phase 3 is planned from where you really are.

## What you get on the tablet

- **A planner PDF.** A year page, a page per month and a page per day, all linked. Tap a date on a month page to jump to that day; the rest of each box stays free to write in.
- **Tasks printed on the day pages**, each with a checkbox, colour-coded by category to match the pen colours you use. Under a task is the name of the document it needs.
- **Phases shown as thin bands** on the month and year pages, so you can see how the curriculum is spread out.
- **A folder per phase** with every paper, article and blog post as its own document, plus a titled dot-grid page for each project write-up.
- **Your handwriting survives updates.** Each push swaps the PDF underneath your ink instead of replacing the document.

## Requirements

- A reMarkable Paper Pro or reMarkable 2 with cloud sync turned on
- [Claude Code](https://claude.com/claude-code)
- [uv](https://docs.astral.sh/uv/) (runs the Python scripts; no other Python setup needed)
- [rmapi](https://github.com/ddvk/rmapi/releases) (ddvk's fork), an unofficial command-line client for the reMarkable cloud
- Google Chrome, for turning web articles into PDFs
- macOS or Linux. The planner uses Baskerville and Avenir Next on macOS and falls back to Times and Helvetica elsewhere.

## Setup

```sh
git clone https://github.com/virenkhandal/remarkable-curriculum
cd remarkable-curriculum
rmapi ls        # first run asks for a one-time code from my.remarkable.com/device/browser/connect
```

To see the output before committing to anything, build the example:

```sh
./planner.py --plan examples/plan.json -o example.pdf
```

## Use

**1. Discover.** Give the prompt in [`docs/discovery-prompt.md`](docs/discovery-prompt.md) to your research agent and save its answer as `bucket/resources.md`.

**2. Curate.** Start Claude Code in this folder and run:

```
/build-curriculum
```

Claude asks for your start date, weekly hours, tablet model and colours, proposes a phased curriculum, and waits for your approval. It then writes the curriculum and puts an empty planner on your tablet.

**3 and 4. Store and render.** At the start of each phase, run:

```
/plan-phase
```

Claude drafts the phase day by day, shows you the draft, then prints the tasks on the planner, saves the readings to the bucket and uploads them to the tablet.

## The bucket

The bucket is a folder. By default it is `bucket/` in this repo. Point `"bucket"` in `library.json` at a Google Drive, Dropbox or iCloud folder to have it synced, or add a `"sync"` command that runs after each build:

```json
{
  "bucket": "~/Library/CloudStorage/Dropbox/Study",
  "sync": "rclone sync {bucket} s3:my-bucket/study",
  "remote_root": "/Study/Distributed Systems"
}
```

Keeping `resources.md` and `curriculum.md` there means every agent you use works from the same list.

## Files

| File | What it is |
|---|---|
| `planner.py` | Renders `plan.json` to `Planner.pdf` |
| `library.py` | Builds a phase's PDFs into the bucket and uploads them |
| `push.sh` | Regenerates the planner, backs up the tablet copy, swaps the PDF in place |
| `.claude/skills/` | The two skills, `build-curriculum` and `plan-phase` |
| `examples/` | A small worked example of `curriculum.md`, `plan.json` and `library.json` |
| `plan.json`, `library.json`, `bucket/` | Yours. Created by the skills and ignored by git |

## Things to know

- **The planner's date range is fixed once you start writing in it.** Ink is stored per page, so pages can never move. `/build-curriculum` sets the range with spare months at the end.
- **Never run `rmapi put --force` on the planner.** It deletes your handwriting. `push.sh` uses `--content-only` and takes a backup to `backups/` first.
- **Tasks cannot link to readings.** The tablet only follows links inside one document, so each task prints the name of the document to open.
- **Web articles are printed copies** of the live page. Most read well; pages with heavy scripts or paywalls may not.
- **rmapi is unofficial** and can break when reMarkable changes its cloud. Your documents stay on the tablet either way.
- Readings are downloaded for your own study. Respect the licences of what you fetch.

## License

MIT
