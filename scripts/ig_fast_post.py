#!/usr/bin/env python3
"""Fast, lock-screen-safe Instagram Reel publisher/scheduler via Safari + osascript."""
from __future__ import annotations

import base64
import json
import subprocess
import time
from pathlib import Path


def run_js(js_code: str, activate: bool = False) -> str:
    js_path = Path("/tmp/_ig_safari_cmd.js")
    js_path.write_text(js_code, encoding="utf-8")
    act = "set current tab of window 1 to targetTab\n" if activate else ""
    script = f'''
set jsCode to read POSIX file "{js_path}" as «class utf8»
tell application "Safari"
  set targetTab to missing value
  repeat with t in tabs of window 1
    set u to URL of t
    if u contains "instagram.com" and u does not contain "direct" then
      set targetTab to t
      exit repeat
    end if
  end repeat
  if targetTab is missing value then error "No Instagram tab open in Safari"
  {act}
  return do JavaScript jsCode in targetTab
end tell
'''
    res = subprocess.run(["osascript", "-"], input=script, text=True, capture_output=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip())
    return res.stdout.strip()


def stage_mp4(mp4_path: Path) -> None:
    b64 = base64.b64encode(mp4_path.read_bytes()).decode("ascii")
    run_js("window.__b64Chunks = []; 'INIT';", activate=True)
    for i in range(0, len(b64), 1_500_000):
        run_js(f'window.__b64Chunks.push("{b64[i:i+1_500_000]}"); "OK";')
    out = run_js(f'''
    (function() {{
      const bin = atob(window.__b64Chunks.join(""));
      window.__b64Chunks = null;
      const bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      const dt = new DataTransfer();
      dt.items.add(new File([bytes], {json.dumps(mp4_path.name)}, {{ type: "video/mp4" }}));
      window.__stagedDT = dt;
      return "STAGED:" + dt.files[0].size;
    }})();
    ''')
    print(out)


def post_reel(
    mp4_path: Path,
    caption: str,
    schedule: tuple[int, int, int, str | None] | None = None,
) -> None:
    """Publish immediately or schedule (hour_1_12, minute_0_59, am_0_pm_1, day_str_or_None)."""
    run_js('''
    document.querySelector('[role=dialog] svg[aria-label="Close"]')?.closest("button,[role=button]")?.click();
    ''', activate=True)
    time.sleep(0.5)

    run_js('''
    (function(){
      const p = document.querySelector('svg[aria-label="Post"]');
      if (p) { p.closest("a,button,div[role=button]").click(); return; }
      const svg = document.querySelector('svg[aria-label="New post"], svg[aria-label="Create"]');
      if (svg) svg.closest("a,button,div[role=button]").click();
    })();
    ''', activate=True)
    time.sleep(1.5)
    run_js('''
    (function(){
      if (document.querySelector("[role=dialog] input[type=file]")) return;
      const item = Array.from(document.querySelectorAll("a,span,div[role=menuitem],div[role=button]"))
        .find(e => e.innerText.trim() === "Post");
      if (item) item.click();
    })();
    ''')
    time.sleep(1.5)

    stage_mp4(mp4_path)
    out = run_js('''
    (function(){
      const inp = document.querySelector("[role=dialog] input[type=file]");
      if (!inp) return "NO_DIALOG_FILE_INPUT";
      inp.files = window.__stagedDT.files;
      const fk = Object.keys(inp).find(k => k.startsWith("__reactFiber"));
      let cur = fk ? inp[fk] : null;
      while (cur) {
        if (cur.memoizedProps && typeof cur.memoizedProps.onFileChange === "function") {
          cur.memoizedProps.onFileChange(inp.files);
          return "FIBER_OK";
        }
        cur = cur.return;
      }
      inp.dispatchEvent(new Event("change", { bubbles: true }));
      return "FALLBACK_CHANGE";
    })();
    ''')
    print("INJECT:", out)
    time.sleep(3.0)

    run_js('document.querySelector(\'[role=dialog] svg[aria-label="Select crop"]\')?.closest("button,div[role=button]")?.click();')
    time.sleep(0.8)
    run_js('''
    Array.from(document.querySelectorAll("[role=dialog] button,[role=dialog] [role=button],[role=dialog] span"))
      .find(e => e.innerText.trim() === "Original")?.click();
    ''')
    time.sleep(0.8)
    for _ in range(2):
        run_js('''
        Array.from(document.querySelectorAll("[role=dialog] [role=button],[role=dialog] button"))
          .find(e => e.innerText.trim() === "Next")?.click();
        ''')
        time.sleep(1.8)

    run_js(f'''
    (function(){{
      const box = document.querySelector("[role=dialog] [contenteditable=true]");
      if (!box) return;
      box.focus();
      const sel = window.getSelection();
      const range = document.createRange();
      range.selectNodeContents(box);
      sel.removeAllRanges();
      sel.addRange(range);
      const dt = new DataTransfer();
      dt.setData("text/plain", {json.dumps(caption)});
      box.dispatchEvent(new ClipboardEvent("paste", {{ bubbles: true, cancelable: true, clipboardData: dt }}));
    }})();
    ''')
    time.sleep(1.0)

    if schedule is None:
        run_js('''
        Array.from(document.querySelectorAll("[role=dialog] [role=button],[role=dialog] button"))
          .find(e => e.innerText.trim() === "Share")?.click();
        ''')
        for _ in range(25):
            txt = run_js('document.querySelector("[role=dialog]")?.innerText || "NO_DIALOG"')
            if "Your reel has been shared" in txt or "Reel shared" in txt or txt == "NO_DIALOG":
                print("STATUS: SHARED")
                break
            time.sleep(2)
        run_js('document.querySelector(\'[role=dialog] svg[aria-label="Close"]\')?.closest("button,[role=button]")?.click();')
        return

    hour, minute, am_pm, day_str = schedule
    run_js('''
    const sw = document.querySelector('[role=dialog] input[aria-label*="Schedule"]');
    if (sw && !sw.checked) sw.click();
    ''')
    time.sleep(1.0)

    if day_str:
        run_js('''
        Array.from(document.querySelectorAll("[role=dialog] [role=button],[role=dialog] button"))
          .find(e => /\\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\\b/.test(e.innerText))?.click();
        ''')
        time.sleep(0.8)
        run_js(f'''
        (function(){{
          const cells = Array.from(document.querySelectorAll("[role=gridcell]"))
            .filter(e => e.innerText.trim() === {json.dumps(day_str)} && !e.disabled && e.getAttribute("aria-disabled") !== "true");
          cells[cells.length - 1]?.click();
        }})();
        ''')
        time.sleep(0.8)

    run_js(f'''
    (function() {{
      window.__schedDone = null;
      function setSpinner(aria, targetVal) {{
        return new Promise((resolve) => {{
          let steps = 0;
          function tick() {{
            const inp = document.querySelector(`[role=dialog] input[aria-label="${{aria}}"]`);
            if (!inp) return resolve("NO_" + aria);
            inp.focus();
            const cur = parseInt(inp.getAttribute("aria-valuenow"), 10);
            if (cur === targetVal || steps > 45) return resolve(aria + "=" + cur);
            const pk = Object.keys(inp).find(k => k.startsWith("__reactProps"));
            const onKey = pk && inp[pk] && inp[pk].onKeyDown;
            let code = 38;
            if (aria === "AM PM") {{
              code = targetVal === 0 ? 38 : 40;
              if (steps > 0 && cur !== targetVal) code = (code === 38 ? 40 : 38);
            }} else if (aria === "Minutes") {{
              code = ((targetVal - cur + 60) % 60) <= 30 ? 38 : 40;
            }} else {{
              code = ((targetVal - cur + 12) % 12) <= 6 ? 38 : 40;
            }}
            if (onKey) {{
              onKey({{
                key: code === 38 ? "ArrowUp" : "ArrowDown",
                code: code === 38 ? "ArrowUp" : "ArrowDown",
                keyCode: code, which: code,
                preventDefault: () => {{}}, stopPropagation: () => {{}},
                target: inp, currentTarget: inp
              }});
            }}
            steps++;
            setTimeout(tick, 50);
          }}
          tick();
        }});
      }}
      (async () => {{
        const r1 = await setSpinner("Hours", {hour});
        const r2 = await setSpinner("Minutes", {minute});
        const r3 = await setSpinner("AM PM", {am_pm});
        window.__schedDone = JSON.stringify([r1, r2, r3]);
      }})();
    }})();
    ''')
    for _ in range(30):
        time.sleep(0.5)
        out = run_js('window.__schedDone || "WAIT"')
        if out != "WAIT":
            print("SPINNERS:", out)
            break

    chk = json.loads(run_js('''
    JSON.stringify({
      h: document.querySelector('[role=dialog] input[aria-label="Hours"]').getAttribute("aria-valuenow"),
      m: document.querySelector('[role=dialog] input[aria-label="Minutes"]').getAttribute("aria-valuenow"),
      ap: document.querySelector('[role=dialog] input[aria-label="AM PM"]').getAttribute("aria-valuenow")
    })
    '''))
    assert int(chk["h"]) == hour and int(chk["m"]) == minute and int(chk["ap"]) == am_pm, chk

    run_js('''
    Array.from(document.querySelectorAll("[role=dialog] [role=button],[role=dialog] button"))
      .find(e => e.innerText.trim() === "Schedule")?.click();
    ''')
    for _ in range(25):
        txt = run_js('document.querySelector("[role=dialog]")?.innerText || "NO_DIALOG"')
        if "scheduled" in txt.lower() or txt == "NO_DIALOG":
            print("STATUS: SCHEDULED")
            break
        time.sleep(2)
    run_js('document.querySelector(\'[role=dialog] svg[aria-label="Close"]\')?.closest("button,[role=button]")?.click();')


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Fast Instagram Reel poster/scheduler via Safari + osascript")
    ap.add_argument("--video", required=True)
    ap.add_argument("--caption", required=True)
    ap.add_argument("--hour", type=int, help="Optional schedule hour (1-12)")
    ap.add_argument("--minute", type=int, help="Optional schedule minute (0-59)")
    ap.add_argument("--ampm", type=int, choices=[0, 1], help="0 = AM, 1 = PM")
    ap.add_argument("--day", default=None, help="Optional future day number (e.g. 31)")
    args = ap.parse_args()

    sched = (args.hour, args.minute, args.ampm, args.day) if args.hour is not None else None
    post_reel(Path(args.video).expanduser().resolve(), args.caption, schedule=sched)
