#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["reportlab>=4", "playwright>=1.45"]
# ///
"""Build a phase's readings and write-up pages as PDFs, store them in the
bucket and upload them to the reMarkable.

    ./library.py 1            # build <bucket>/library/Phase 1/*.pdf
    ./library.py 1 --upload   # ...and upload any that are not on the tablet yet

Items come from library.json. Kinds: "pdf" (downloaded as is), "article" (web
page printed to PDF at the tablet's page size, needs Google Chrome) and
"writeup" (a titled dot-grid page to write on). Documents already on the
tablet are never overwritten, so anything already annotated is safe.

The bucket is any folder: a local directory, or one synced by Google Drive,
Dropbox or iCloud. Set "bucket" in library.json. An optional "sync" command
(for example "rclone sync {bucket} remote:study") runs after each build.
"""
import argparse
import json
import shlex
import subprocess
import urllib.request
from pathlib import Path

from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

import planner as P

HERE = Path(__file__).parent

HIDE = """
nav, footer, aside, [role=navigation], [role=banner] nav, .sidebar, .toc, #toc,
[class*=cookie], [id*=cookie], [class*=newsletter], [class*=share], [class*=related] { display: none !important; }
html, body { background: #fff !important; }
"""


def fetch_pdf(url, out):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    data = urllib.request.urlopen(req, timeout=90).read()
    if not data.startswith(b"%PDF"):
        raise RuntimeError(f"not a PDF ({len(data)} bytes)")
    out.write_bytes(data)


def render_article(url, out, px_w, px_h, ppi):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        # Lay the page out as a narrow screen (not the site's print stylesheet,
        # which is often tiny) so text stays readable at the tablet's page size.
        # bypass_csp: some sites forbid the injected clean-up stylesheet otherwise.
        page = browser.new_page(viewport={"width": 620, "height": 1040}, bypass_csp=True)
        page.emulate_media(media="screen")
        page.goto(url, wait_until="networkidle", timeout=90000)
        page.evaluate("""async () => {
            for (let y = 0; y < document.body.scrollHeight; y += 700) {
                window.scrollTo(0, y); await new Promise(r => setTimeout(r, 60));
            }
            window.scrollTo(0, 0);
        }""")
        page.add_style_tag(content=HIDE)
        # Drop cookie banners, sticky headers and other overlays that would repeat on every page.
        page.evaluate("""() => {
            for (const el of document.querySelectorAll('body *')) {
                const pos = getComputedStyle(el).position;
                if (pos === 'fixed' || pos === 'sticky') el.remove();
            }
            document.documentElement.style.overflow = 'visible';
            document.body.style.overflow = 'visible';
        }""")
        page.wait_for_timeout(500)
        page.pdf(path=str(out), width=f"{px_w / ppi}in", height=f"{px_h / ppi}in", print_background=True,
                 margin={"top": "0.45in", "bottom": "0.45in", "left": "0.5in", "right": "0.4in"})
        browser.close()


def dot_grid(c, top, u, ml, cw, mb):
    step = 14.2 * u
    cols = int(cw // step)
    x0 = ml + (cw - cols * step) / 2
    c.setLineCap(1)
    c.setLineWidth(1.0 * u)
    c.setStrokeColor(P.MUTED)
    y = top
    while y >= mb:
        for i in range(cols + 1):
            c.line(x0 + i * step, y, x0 + i * step, y)
        y -= step


def make_writeup(item, out, w, h):
    """A titled first page with the curriculum prompt, then plain dot-grid pages."""
    u = w / 509.35
    ml, mr, mb = 38 * u, 22 * u, 20 * u
    cw = w - ml - mr
    c = canvas.Canvas(str(out), pagesize=(w, h), pageCompression=1)
    c.setTitle(item["name"])
    y = h - 40 * u
    P.text(c, item.get("tag", "").upper(), ml, y, P.F.demi, 7.5 * u, P.SOFT, 2 * u)
    for line in simpleSplit(item["title"], P.F.serif, 28 * u, cw):
        y -= 32 * u
        P.text(c, line, ml, y, P.F.serif, 28 * u)
    y -= 8 * u
    for label, key in (("BUILD", "build"), ("DONE WHEN", "done")):
        if not item.get(key):
            continue
        y -= 14 * u
        P.text(c, label, ml, y, P.F.demi, 5.8 * u, P.MUTED, 1.2 * u)
        for line in simpleSplit(item[key], P.F.sans, 8 * u, cw - 58 * u):
            P.text(c, line, ml + 58 * u, y, P.F.sans, 8 * u, P.SOFT)
            y -= 11.5 * u
        y += 11.5 * u
    y -= 14 * u
    P.rule(c, ml, ml + cw, y, P.MUTED, 0.45)
    P.rule(c, ml, ml + 30 * u, y, P.INK, 1.5 * u)
    dot_grid(c, y - 18 * u, u, ml, cw, mb)
    c.showPage()
    for _ in range(item.get("pages", 1) - 1):
        dot_grid(c, h - 30 * u, u, ml, cw, mb)
        c.showPage()
    c.save()


def rmapi(*args):
    return subprocess.run(["rmapi", *args], capture_output=True, text=True)


def ensure_remote_folder(path):
    """Create each missing level of a tablet folder path such as /Study/Topic/Phase 1."""
    current = ""
    for part in [p for p in path.split("/") if p]:
        current += "/" + part
        if rmapi("ls", current).returncode != 0:
            r = rmapi("mkdir", current)
            if r.returncode != 0:
                raise SystemExit(f"could not create {current} on the tablet: {(r.stdout + r.stderr).strip()[-200:]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("phase")
    ap.add_argument("--upload", action="store_true", help="upload new documents to the tablet")
    ap.add_argument("--rebuild", action="store_true", help="rebuild files that already exist in the bucket")
    ap.add_argument("--plan", default=str(HERE / "plan.json"))
    ap.add_argument("--library", default=str(HERE / "library.json"))
    a = ap.parse_args()

    device = json.loads(Path(a.plan).read_text())["settings"].get("device", "paper-pro")
    px_w, px_h, ppi = P.DEVICES[device]
    w, h = px_w / ppi * 72, px_h / ppi * 72

    lib = json.loads(Path(a.library).read_text())
    phase = lib["phases"][a.phase]
    bucket = Path(lib.get("bucket", "bucket")).expanduser()
    if not bucket.is_absolute():
        bucket = HERE / bucket
    out_dir = bucket / "library" / phase["folder"]
    out_dir.mkdir(parents=True, exist_ok=True)
    P.register_fonts()

    built, failed = [], []
    for item in phase["items"]:
        out = out_dir / f"{item['name']}.pdf"
        try:
            if a.rebuild or not out.exists():
                if item["kind"] == "pdf":
                    fetch_pdf(item["url"], out)
                elif item["kind"] == "article":
                    render_article(item["url"], out, px_w, px_h, ppi)
                elif item["kind"] == "writeup":
                    make_writeup(item, out, w, h)
                else:
                    raise RuntimeError(f"unknown kind {item['kind']!r}")
            built.append(out)
            print(f"ok      {out.name}  ({out.stat().st_size / 1e6:.1f} MB)")
        except Exception as e:  # keep going; report at the end
            failed.append((item["name"], str(e)[:160]))
            print(f"FAILED  {item['name']}: {str(e)[:160]}")

    if lib.get("sync"):
        cmd = [part.replace("{bucket}", str(bucket)) for part in shlex.split(lib["sync"])]
        print(f"sync    {shlex.join(cmd)}")
        if subprocess.run(cmd).returncode != 0:
            failed.append(("sync", "sync command failed"))

    if a.upload:
        remote = f"{lib['remote_root'].rstrip('/')}/{phase['folder']}"
        ensure_remote_folder(remote)
        on_tablet = {line.split("\t", 1)[1] for line in rmapi("ls", remote).stdout.splitlines() if "\t" in line}
        for out in built:
            if out.stem in on_tablet:
                print(f"skip    {out.stem} (already on tablet)")
                continue
            r = rmapi("put", str(out), remote)
            if r.returncode == 0:
                print(f"upload  {out.stem}")
            else:
                print(f"FAILED  {out.stem}: {(r.stdout + r.stderr).strip()[-160:]}")
                failed.append((out.stem, "upload failed"))
    if failed:
        raise SystemExit(f"{len(failed)} item(s) failed: {[n for n, _ in failed]}")


if __name__ == "__main__":
    main()
