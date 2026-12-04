"""QA: open dist HTML offline at 1280x720 & 1920x1080, walk every screen in both versions,
check no scrollbars / clipping / overlap, exercise shortcuts, capture screenshots."""
import json, os, sys, time
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(ROOT, "dist", "if-no-jesus-game.html")
SHOTS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "qa_shots")
os.makedirs(SHOTS, exist_ok=True)

CHECK_JS = r"""
() => {
  const W = innerWidth, H = innerHeight, de = document.documentElement, issues = [];
  if (de.scrollWidth > W || de.scrollHeight > H || document.body.scrollHeight > H) issues.push(`page scroll ${de.scrollWidth}x${de.scrollHeight}`);
  const vis = el => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && el.offsetParent !== null; };
  const sel = '.t-line,.ver-card,.start-btn,.intro-card,.stat,.tbtn,.theme,.prompt,.opt,.feedback,.next-btn,.age-strip,.round-badge,.stamp,.end-title,.end-desc,.end-final,.dark-btn,.restart-mini,.dk-q,.dk-sub,.dk-stats,.dk-restart,.imgwrap';
  const els = [...document.querySelectorAll(sel)].filter(vis).filter(el => !el.closest('.hidden'));
  for (const el of els) {
    const r = el.getBoundingClientRect(), name = el.className.split(' ')[0] + (el.id ? '#'+el.id : '');
    if (r.left < -2 || r.top < -2 || r.right > W + 2 || r.bottom > H + 2) issues.push(`offscreen ${name} ${Math.round(r.left)},${Math.round(r.top)},${Math.round(r.right)},${Math.round(r.bottom)}`);
    if (el.scrollHeight > el.clientHeight + 2 && getComputedStyle(el).overflow !== 'visible') issues.push(`clipped-y ${name} ${el.scrollHeight}>${el.clientHeight}`);
    if (el.scrollWidth > el.clientWidth + 2 && getComputedStyle(el).overflow !== 'visible') issues.push(`clipped-x ${name} ${el.scrollWidth}>${el.clientWidth}`);
  }
  // text ellipsis in stat labels
  document.querySelectorAll('#stats .lbl').forEach(l => { if (l.scrollWidth > l.clientWidth + 1) issues.push('stat label truncated: ' + l.textContent); });
  // overlap between main blocks (game screen)
  const blocks = ['#themeBox','#promptBox','#optA','#optB','#feedback','#topbar'].map(s => document.querySelector(s)).filter(e => e && vis(e) && !e.closest('.hidden'));
  for (let i = 0; i < blocks.length; i++) for (let j = i + 1; j < blocks.length; j++) {
    const a = blocks[i].getBoundingClientRect(), b = blocks[j].getBoundingClientRect();
    const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left), oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (ox > 4 && oy > 4) issues.push(`overlap ${blocks[i].id} / ${blocks[j].id} (${Math.round(ox)}x${Math.round(oy)})`);
  }
  const fs = s => { const e = document.querySelector(s); return e && vis(e) ? parseFloat(getComputedStyle(e).fontSize) : null; };
  return { issues, font: { prompt: fs('#promptBox .zh'), promptEn: fs('#promptBox .en'), opt: fs('#optAtxt .zh'), optEn: fs('#optAtxt .en'), fb: fs('#feedback .ftxt .zh') } };
}
"""

results, external = [], []


def check(page, tag, shot=False):
    page.wait_for_timeout(80)
    r = page.evaluate(CHECK_JS)
    results.append((tag, r["issues"], r["font"]))
    if shot:
        page.screenshot(path=os.path.join(SHOTS, tag + ".png"))
    return r


def state(page):
    return page.evaluate("() => ({screen: __game.S.screen, round: __game.S.round, phase: __game.S.phase, stats: {...__game.S.stats}, muted: __game.S.muted, timer: __game.S.timer.state, ver: __game.S.ver})")


def run(p, w, h):
    browser = p.chromium.launch(channel="chrome", headless=True)
    ctx = browser.new_context(viewport={"width": w, "height": h}, offline=True)
    page = ctx.new_page()
    page.route("**/*", lambda route: (route.continue_() if route.request.url.startswith(("file:", "data:")) else (external.append(route.request.url), route.abort())))
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    page.goto(URL)
    page.wait_for_timeout(400)
    for ver_key, vtag in (("1", "v1"), ("2", "v2")):
        page.evaluate("() => __game.restart()")
        page.wait_for_timeout(200)
        page.keyboard.press(ver_key)
        page.wait_for_timeout(300)
        check(page, f"{w}_{vtag}_0title", shot=True)
        page.keyboard.press("Space"); page.wait_for_timeout(700)
        check(page, f"{w}_{vtag}_1intro", shot=True)
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        assert state(page)["screen"] == "game", "Enter should enter round 1"
        for rnd in range(7):
            check(page, f"{w}_{vtag}_r{rnd+1}_choose", shot=(rnd in (0, 2)))
            key = "1" if rnd % 2 == 0 else "2"
            if rnd == 1:  # undo test: choose, Z, then re-choose
                before = state(page)["stats"]
                page.keyboard.press("1"); page.wait_for_timeout(500)
                page.keyboard.press("z"); page.wait_for_timeout(300)
                s = state(page); assert s["phase"] == "choose" and s["stats"] == before and s["round"] == 1, f"undo failed {s}"
            if rnd == 0:  # timer + mute tests
                page.keyboard.press("t"); page.wait_for_timeout(1200)
                assert state(page)["timer"] == "run", "T should start timer"
                page.keyboard.press("t"); assert state(page)["timer"] == "pause", "T should pause"
                page.keyboard.press("m"); assert state(page)["muted"] is True
                page.keyboard.press("m"); assert state(page)["muted"] is False
            page.keyboard.press(key); page.wait_for_timeout(1500)
            s = state(page); assert s["phase"] == "result", f"key {key} should choose"
            check(page, f"{w}_{vtag}_r{rnd+1}_result", shot=(rnd in (0, 2, 6)))
            page.keyboard.press("Space"); page.wait_for_timeout(700)
        s = state(page); assert s["screen"] == "ending", s
        page.wait_for_timeout(1900)
        check(page, f"{w}_{vtag}_8ending", shot=True)
        page.click("#darkBtn"); page.wait_for_timeout(1000)
        page.screenshot(path=os.path.join(SHOTS, f"{w}_{vtag}_9dark_mid.png"))
        page.wait_for_timeout(4500)
        check(page, f"{w}_{vtag}_9dark", shot=True)
        print(f"  {w}x{h} {vtag}: final stats {s['stats']} ending {page.evaluate('() => __game.evalEnding().id')}")
    # hope cap test: force hope near cap and pick +8 option
    page.evaluate("() => __game.restart()"); page.keyboard.press("1"); page.keyboard.press("Space"); page.wait_for_timeout(300); page.keyboard.press("Space"); page.wait_for_timeout(300)
    page.evaluate("() => { __game.S.stats.hope = 78; }")
    page.keyboard.press("2"); page.wait_for_timeout(1500)
    hv = state(page)["stats"]["hope"]; assert hv == 80, f"hope cap failed: {hv}"
    page.screenshot(path=os.path.join(SHOTS, f"{w}_hopecap.png"))
    browser.close()
    return errors


with sync_playwright() as p:
    all_err = []
    for w, h in ((1280, 720), (1920, 1080)):
        all_err += run(p, w, h)

bad = [(t, i) for t, i, f in results if i]
for t, i, f in results:
    if "choose" in t or "result" in t:
        pass
print("FONT SAMPLES:")
for t, i, f in results:
    if t.endswith(("r1_choose", "r3_result")):
        print("  ", t, f)
print("JS errors:", all_err or "none")
print("External requests:", external or "none")
print("Layout issues:", "none" if not bad else "")
for t, i in bad:
    print("  ", t, i)
sys.exit(1 if bad or all_err or external else 0)
