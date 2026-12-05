"""QA: open dist HTML offline at 1280x720 & 1920x1080, walk every screen in both versions,
check no scrollbars / clipping / overlap, jesusNote presence/absence, 1s unblur photo reveal,
Exit + Resume session, exercise shortcuts, capture screenshots."""
import os, sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(ROOT, "dist", "if-no-jesus-game.html")
SHOTS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "qa_shots")
os.makedirs(SHOTS, exist_ok=True)

NOTE_ROUNDS = {
    "v1": {1, 3, 4, 7},
    "v2": {1, 3, 5, 7},
}

CHECK_JS = r"""
() => {
  const W = innerWidth, H = innerHeight, de = document.documentElement, issues = [];
  if (de.scrollWidth > W || de.scrollHeight > H || document.body.scrollHeight > H) issues.push(`page scroll ${de.scrollWidth}x${de.scrollHeight}`);
  const vis = el => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && el.offsetParent !== null; };
  const sel = '.entry-kicker,.entry-title,.lang-btn,.resume-btn,.entry-pill,.pro-cue,.pro-btn,.pro-caption,.pro-next,.santa-spot,.stocking-prop,.intro-card,.stat,.tbtn,.theme,.prompt,.opt,.feedback,.jesus-note,.next-btn,.age-strip,.round-badge,.stamp,.end-title,.end-desc,.end-final,.dark-btn,.restart-mini,.dk-q,.dk-sub,.dk-stats,.dk-restart,.imgwrap,.ret-card,.phone,.ph-screen,.call-head,.test-who,.polaroid,.test-foot,.cb-wrap,.oc-top,.oc-story-photo,.oc-story-title,.oc-story-body,.oc-cap';
  const els = [...document.querySelectorAll(sel)].filter(vis).filter(el => !el.closest('.hidden'));
  for (const el of els) {
    const r = el.getBoundingClientRect(), name = el.className.split(' ')[0] + (el.id ? '#'+el.id : '');
    if (r.left < -2 || r.top < -2 || r.right > W + 2 || r.bottom > H + 2) issues.push(`offscreen ${name} ${Math.round(r.left)},${Math.round(r.top)},${Math.round(r.right)},${Math.round(r.bottom)}`);
    if (!el.classList.contains('oc-story-body') && el.scrollHeight > el.clientHeight + 2 && getComputedStyle(el).overflow !== 'visible') issues.push(`clipped-y ${name} ${el.scrollHeight}>${el.clientHeight}`);
    if (el.scrollWidth > el.clientWidth + 2 && getComputedStyle(el).overflow !== 'visible') issues.push(`clipped-x ${name} ${el.scrollWidth}>${el.clientWidth}`);
  }
  document.querySelectorAll('#scr-testimony .polaroid img, #ocPaneStory img').forEach(im => {
    if (!vis(im) || im.closest('.hidden')) return;
    const r = im.getBoundingClientRect();
    if (!im.complete || im.naturalWidth === 0) issues.push('unloaded img: ' + im.id);
    if (r.left < -1 || r.top < -1 || r.right > W + 1 || r.bottom > H + 1) issues.push(`img offscreen ${Math.round(r.left)},${Math.round(r.top)},${Math.round(r.right)},${Math.round(r.bottom)}`);
  });
  document.querySelectorAll('#stats .lbl').forEach(l => { if (l.scrollWidth > l.clientWidth + 1) issues.push('stat label truncated: ' + l.textContent); });
  const blocks = ['#themeBox','#promptBox','#optA','#optB','#feedback','#topbar'].map(s => document.querySelector(s)).filter(e => e && vis(e) && !e.closest('.hidden'));
  for (let i = 0; i < blocks.length; i++) for (let j = i + 1; j < blocks.length; j++) {
    const a = blocks[i].getBoundingClientRect(), b = blocks[j].getBoundingClientRect();
    const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left), oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (ox > 4 && oy > 4) issues.push(`overlap ${blocks[i].id} / ${blocks[j].id} (${Math.round(ox)}x${Math.round(oy)})`);
  }
  const proCap = document.querySelector('#proCaption'), proHl = document.querySelector('.pro-hl .zh');
  if (proCap && vis(proCap) && (!proHl || proHl.textContent.trim().length < 5)) issues.push('empty prologue headline');
  const stocking = document.querySelector('.stocking-prop');
  if (stocking && vis(stocking)) {
    for (const btn of document.querySelectorAll('.pro-btn')) {
      if (!vis(btn)) continue;
      const a = stocking.getBoundingClientRect(), b = btn.getBoundingClientRect();
      const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left), oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      if (ox > 4 && oy > 4) issues.push(`stocking overlap ${btn.id}`);
    }
  }
  const noteEl = document.querySelector('#jesusNote');
  const noteImg = document.querySelector('#jesusNote .jphoto img');
  const noteImgOk = !!(noteImg && noteImg.complete && noteImg.naturalWidth > 0);
  if (noteEl && vis(noteEl)) {
    if (!noteImgOk) issues.push('missing or unloaded reality note photo');
    for (const guard of ['#topbar', '#bottomPanel', ...document.querySelectorAll('#stats .floater')]) {
      const el = typeof guard === 'string' ? document.querySelector(guard) : guard;
      if (!el || !vis(el) || el.closest('.hidden')) continue;
      const a = noteEl.getBoundingClientRect(), b = el.getBoundingClientRect();
      const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left), oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      if (ox > 4 && oy > 4) issues.push(`note overlap ${el.id || el.className} (${Math.round(ox)}x${Math.round(oy)})`);
    }
  }
  const fs = s => { const e = document.querySelector(s); return e && vis(e) ? parseFloat(getComputedStyle(e).fontSize) : null; };
  const floaters = [...document.querySelectorAll('#stats .floater')].map(f => ({ text: f.textContent, opacity: parseFloat(getComputedStyle(f).opacity) }));
  return {
    issues,
    hasNote: !!(noteEl && vis(noteEl)),
    noteImgOk,
    noteText: noteEl ? noteEl.textContent.trim() : "",
    floaters,
    font: { prompt: fs('#promptBox .zh'), promptEn: fs('#promptBox .en'), opt: fs('#optAtxt .zh'), optEn: fs('#optAtxt .en'), fb: fs('#feedback .ftxt .zh'), noteZh: fs('#jesusNote .jtxt .zh'), noteEn: fs('#jesusNote .jtxt .en') }
  };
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
    return page.evaluate("() => ({screen: __game.S.screen, slide: __game.S.prologueSlide, dropBusy: __game.S.dropBusy, dropMode: __game.S.dropMode, round: __game.S.round, phase: __game.S.phase, peeking: __game.S.peeking, stats: {...__game.S.stats}, muted: __game.S.muted, timer: __game.S.timer.state, ver: __game.S.ver, caller: __game.S.curCaller, testSlide: __game.S.testSlide, oc: __game.ocState()})")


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
        page.wait_for_timeout(250)
        assert page.evaluate("() => document.body.classList.contains('cozy')"), "Entry screen should boot in cozy Christmas mode"
        check(page, f"{w}_{vtag}_0title", shot=(vtag == "v1"))
        # Pressing 1 or 2 on the cozy entry screen immediately selects version and starts Prologue Slide 1
        page.keyboard.press(ver_key); page.wait_for_timeout(550)
        assert state(page)["screen"] == "prologue" and state(page)["slide"] == 0 and state(page)["ver"] == ("local_zh" if vtag == "v1" else "bilingual_inclusive")
        assert not page.evaluate("() => document.body.classList.contains('cozy')"), "Cozy blur class should clear in prologue"
        for sidx in range(5):
            check(page, f"{w}_{vtag}_p{sidx+1}", shot=(sidx in (0, 1, 3, 4)))
            if sidx == 2:  # Test Z and ArrowLeft/ArrowRight navigation in prologue
                page.keyboard.press("z"); page.wait_for_timeout(300)
                assert state(page)["slide"] == 1, "Z should step back to slide 2"
                page.keyboard.press("ArrowRight"); page.wait_for_timeout(400)
                assert state(page)["slide"] == 2, "ArrowRight should return to slide 3"
                page.keyboard.press("ArrowLeft"); page.wait_for_timeout(300)
                assert state(page)["slide"] == 1, "ArrowLeft should step back to slide 2"
                page.keyboard.press("Space"); page.wait_for_timeout(400)
                assert state(page)["slide"] == 2, "Space should return to slide 3"
            page.keyboard.press("Space")
            if sidx < 4:
                page.wait_for_timeout(450)
            else:
                # Portal drop from Slide 5 -> Slide 6 (~2.25s)
                page.wait_for_timeout(450)
                assert state(page)["dropBusy"] is True and page.evaluate("() => document.querySelector('#portalFx').classList.contains('go')"), "Portal FX should run"
                if w == 1920 and vtag == "v1":
                    page.screenshot(path=os.path.join(SHOTS, f"{w}_{vtag}_p5_portal_fx.png"))
                page.wait_for_timeout(2000)
                assert state(page)["slide"] == 5 and state(page)["dropBusy"] is False
                check(page, f"{w}_{vtag}_p6_drop", shot=True)

        # Slide 6 -> Vortex Black-Hole Suction Cutscene (~3.45s) -> Parallel Universe Landing (cover.png) -> Round 1
        page.keyboard.press("Enter")
        page.wait_for_timeout(1200)
        assert state(page)["dropBusy"] is True and page.evaluate("() => document.querySelector('#vortexLayer').classList.contains('on')"), "Vortex canvas cutscene should run"
        if w == 1920 and vtag == "v1":
            page.screenshot(path=os.path.join(SHOTS, f"{w}_{vtag}_vortex_suction.png"))
        page.wait_for_timeout(2600)
        assert state(page)["screen"] == "landing" and state(page)["dropBusy"] is False, f"Expected landing screen after vortex: {state(page)}"
        check(page, f"{w}_{vtag}_p7_landing", shot=True)

        # Landing (cover.png) -> Round 1 (1s unblurred full photo hold first)
        page.keyboard.press("Space")
        page.wait_for_timeout(350)
        peek_info = page.evaluate("() => ({peek: document.body.classList.contains('peek'), filter: getComputedStyle(document.querySelector('#bgImg')).filter})")
        assert peek_info["peek"] is True, f"Expected peek mode during 1s reveal: {peek_info}"
        assert "blur(0px)" in peek_info["filter"] or "blur(" not in peek_info["filter"], f"Expected unblurred bg during peek: {peek_info}"
        if w == 1920 and vtag == "v1":
            page.screenshot(path=os.path.join(SHOTS, f"{w}_{vtag}_r1_peek.png"))
        page.wait_for_timeout(950)
        assert state(page)["peeking"] is False and state(page)["screen"] == "game", "Peek should finish after 1s"

        for rnd in range(7):
            rnum = rnd + 1
            check(page, f"{w}_{vtag}_r{rnum}_choose", shot=(rnd in (0, 2)))
            key = "1" if rnd % 2 == 0 else "2"

            # Undo test on Round 1 (WITH jesusNote) and Round 2 (WITHOUT jesusNote)
            if rnd in (0, 1):
                before = state(page)["stats"]
                page.keyboard.press("1"); page.wait_for_timeout(500)
                if rnum in NOTE_ROUNDS[vtag]:
                    assert page.evaluate("() => !!document.querySelector('#jesusNote')"), f"Note should appear before undo on R{rnum}"
                page.keyboard.press("z"); page.wait_for_timeout(350)
                s = state(page)
                assert s["phase"] == "choose" and s["stats"] == before and s["round"] == rnd, f"undo failed {s}"
                assert page.evaluate("() => document.querySelector('#jesusNote') === null"), f"Note should be cleared after undo on R{rnum}"
                assert page.evaluate("() => document.querySelector('#feedback').classList.contains('hint')"), "Vote hint should return after undo"

            if rnd == 0:  # timer + mute tests
                page.keyboard.press("t"); page.wait_for_timeout(1200)
                assert state(page)["timer"] == "run", "T should start timer"
                page.keyboard.press("t"); assert state(page)["timer"] == "pause", "T should pause"
                page.keyboard.press("m"); assert state(page)["muted"] is True
                page.keyboard.press("m"); assert state(page)["muted"] is False

            page.keyboard.press(key); page.wait_for_timeout(2500 if rnd == 0 else 1200)
            s = state(page); assert s["phase"] == "result", f"key {key} should choose"
            r = check(page, f"{w}_{vtag}_r{rnum}_result", shot=(rnum in (1, 2, 3, 7)))
            assert len(r["floaters"]) >= 1 and all(f["opacity"] > 0.99 for f in r["floaters"]), f"Floaters should remain visible until Next on R{rnum}: {r['floaters']}"
            expect_note = rnum in NOTE_ROUNDS[vtag]
            assert r["hasNote"] is expect_note, f"{w} {vtag} R{rnum}: expected hasNote={expect_note}, got {r['hasNote']}"
            if expect_note:
                assert len(r["noteText"]) > 10, f"Empty note text on {vtag} R{rnum}"
                assert r["noteImgOk"], f"Missing Reality Note photo on {vtag} R{rnum}"

            # Exit + Resume test on Round 3 result (which has jesusNote in both V1 & V2)
            if rnd == 2:
                snap_before = state(page)
                page.click("#exitBtn"); page.wait_for_timeout(350)
                assert state(page)["screen"] == "title", "Exit should return to title"
                assert page.evaluate("() => !document.querySelector('#resumeBtn').classList.contains('hidden')"), "Resume button should be visible"
                check(page, f"{w}_{vtag}_resume_title", shot=(vtag == "v1"))
                page.click("#resumeBtn"); page.wait_for_timeout(450)
                snap_after = state(page)
                assert snap_after["screen"] == "game" and snap_after["round"] == 2 and snap_after["phase"] == "result" and snap_after["stats"] == snap_before["stats"], f"Resume mismatch: {snap_after}"
                assert page.evaluate("() => !!document.querySelector('#jesusNote')"), "Resumed R3 result should still show jesusNote"

            page.keyboard.press("ArrowRight" if rnd == 1 else "Space")
            page.wait_for_timeout(1250 if rnd < 6 else 700)
            assert page.evaluate("() => document.querySelectorAll('#stats .floater').length === 0"), "Floaters should clear after Space/Next"
            if rnd == 1:  # Test ArrowLeft goes back to Round 2 from Round 3
                page.keyboard.press("ArrowLeft"); page.wait_for_timeout(350)
                assert state(page)["round"] == 1 and state(page)["phase"] == "choose", "ArrowLeft should return to Round 2"
                page.keyboard.press(key); page.wait_for_timeout(1200)
                page.keyboard.press("ArrowRight"); page.wait_for_timeout(1250)
                assert state(page)["round"] == 2, "ArrowRight should advance back to Round 3"

        s = state(page); assert s["screen"] == "ending", s
        page.wait_for_timeout(1900)
        check(page, f"{w}_{vtag}_8ending", shot=True)
        page.click("#darkBtn"); page.wait_for_timeout(5500)
        check(page, f"{w}_{vtag}_9dark", shot=True)
        print(f"  {w}x{h} {vtag}: final stats {s['stats']} ending {page.evaluate('() => __game.evalEnding().id')}")

        # Reverse-Vortex Return -> Mystery Call -> Billy & Thomas Testimonies -> Cross Bridge -> One-Cut Cross (3 tabs)
        page.click("#dkNextBtn"); page.wait_for_timeout(750)
        assert state(page)["dropBusy"] is True and state(page)["dropMode"] == "reverse", f"Expected reverse vortex: {state(page)}"
        assert page.evaluate("() => document.querySelector('#vortexLayer').classList.contains('on')"), "Reverse vortex canvas should be active"
        if w == 1920 and vtag == "v1":
            page.screenshot(path=os.path.join(SHOTS, f"{w}_{vtag}_vortex_reverse.png"))
        page.wait_for_timeout(1650)
        assert state(page)["screen"] == "return" and state(page)["dropBusy"] is False, f"Expected return screen: {state(page)}"
        check(page, f"{w}_{vtag}_10return", shot=(vtag == "v1"))

        page.click("#retOpenCallBtn"); page.wait_for_timeout(300)
        assert state(page)["screen"] == "call"
        check(page, f"{w}_{vtag}_11call", shot=(vtag == "v1"))

        page.keyboard.press("1"); page.wait_for_timeout(900)
        assert state(page)["screen"] == "testimony" and state(page)["caller"] == "billy"
        assert page.evaluate("() => document.querySelectorAll('#testStage .polaroid').length") == 2
        check(page, f"{w}_{vtag}_12billy", shot=(vtag == "v1"))

        page.keyboard.press("Space"); page.wait_for_timeout(300)
        assert state(page)["screen"] == "call"
        page.keyboard.press("2"); page.wait_for_timeout(900)
        assert state(page)["screen"] == "testimony" and state(page)["caller"] == "thomas" and state(page)["testSlide"] == 0
        assert page.evaluate("() => document.querySelectorAll('#testStage .polaroid').length") == 3
        assert page.evaluate("() => document.querySelectorAll('#testStage .pcap').length") == 1, "Only the main Thomas photo keeps a caption"
        assert page.evaluate("() => !!document.querySelector('#testTimer')"), "Live call timer should show"
        check(page, f"{w}_{vtag}_13thomas_s1", shot=True)

        page.keyboard.press("Space"); page.wait_for_timeout(300)
        assert state(page)["testSlide"] == 1
        check(page, f"{w}_{vtag}_14thomas_s2", shot=(vtag == "v1"))
        page.keyboard.press("Space"); page.wait_for_timeout(300)
        assert state(page)["testSlide"] == 2
        check(page, f"{w}_{vtag}_15thomas_s3", shot=(vtag == "v1"))

        page.keyboard.press("Space"); page.wait_for_timeout(300)
        assert state(page)["screen"] == "cross_bridge"
        assert ("一刀剪出十字架" in page.text_content("#cbLaunchBtn")) or ("One-Cut Cross" in page.text_content("#cbLaunchBtn"))
        check(page, f"{w}_{vtag}_16bridge", shot=(vtag == "v1"))

        page.click("#cbLaunchBtn"); page.wait_for_timeout(550)
        assert state(page)["screen"] == "cross" and state(page)["oc"]["tab"] == "story" and state(page)["oc"]["beat"] == 0
        assert page.evaluate("() => document.querySelectorAll('.oc-tab').length") == 3
        assert page.evaluate("() => document.querySelector('#ocPanePuzzle') === null")
        assert page.text_content("#ocBrandTitle").strip() == "一刀剪出十字架"
        check(page, f"{w}_{vtag}_17cross_story1", shot=(vtag == "v1"))
        page.click("#ocStoryNext"); page.wait_for_timeout(200)
        assert state(page)["oc"]["beat"] == 1
        page.click("#ocStoryNext"); page.wait_for_timeout(200)
        assert state(page)["oc"]["beat"] == 2
        check(page, f"{w}_{vtag}_18cross_story3", shot=(vtag == "v1"))
        page.click("#ocStartFoldBtn"); page.wait_for_timeout(1200)
        oc = state(page)["oc"]
        assert oc["tab"] == "fold" and oc["step"] == 1 and oc["played"] is False and oc["foldT"] == 0, f"Fold step 1 must wait for Space: {oc}"
        assert page.evaluate("() => !document.querySelector('#ocFoldHint').classList.contains('hidden')"), "Start hint should show"
        check(page, f"{w}_{vtag}_19cross_fold_ready", shot=(vtag == "v1"))
        page.keyboard.press("Space"); page.wait_for_timeout(1200)
        oc = state(page)["oc"]
        assert oc["step"] == 1 and oc["played"] is True and oc["foldT"] > 0.9, f"Space should play fold step 1: {oc}"
        page.keyboard.press("Space"); page.wait_for_timeout(300)
        assert state(page)["oc"]["step"] == 2
        check(page, f"{w}_{vtag}_19cross_fold", shot=(vtag == "v1"))
        page.click('[data-octab="morph"]'); page.wait_for_timeout(300)
        assert state(page)["oc"]["tab"] == "morph"
        page.click('[data-ocm="eternal"]'); page.wait_for_timeout(500)
        check(page, f"{w}_{vtag}_20cross_morph", shot=(vtag == "v1"))

    # Click language button -> Prologue Slide 1, and Skip Intro (S) from cozy entry screen -> Round 1
    page.evaluate("() => __game.restart()"); page.wait_for_timeout(200)
    page.click("#langBiBtn"); page.wait_for_timeout(550)
    assert state(page)["screen"] == "prologue" and state(page)["slide"] == 0 and state(page)["ver"] == "bilingual_inclusive"
    page.evaluate("() => __game.restart()"); page.wait_for_timeout(200)
    page.keyboard.press("s"); page.wait_for_timeout(1250)
    assert state(page)["screen"] == "game" and state(page)["round"] == 0, f"S from entry should skip prologue to Round 1: {state(page)}"

    # hope cap test: force hope near cap and pick +8 option
    page.evaluate("() => __game.restart()"); page.wait_for_timeout(150); page.keyboard.press("s"); page.wait_for_timeout(1250)
    page.evaluate("() => { __game.S.stats.hope = 78; }")
    page.keyboard.press("2"); page.wait_for_timeout(1500)
    hv = state(page)["stats"]["hope"]; assert hv == 80, f"hope cap failed: {hv}"
    browser.close()
    return errors


with sync_playwright() as p:
    all_err = []
    for w, h in ((1280, 720), (1920, 1080)):
        all_err += run(p, w, h)

bad = [(t, i) for t, i, f in results if i]
print("FONT SAMPLES:")
for t, i, f in results:
    if t.endswith(("r1_result", "r3_result", "r1_choose")):
        print("  ", t, f)
print("JS errors:", all_err or "none")
print("External requests:", external or "none")
print("Layout issues:", "none" if not bad else "")
for t, i in bad:
    print("  ", t, i)
sys.exit(1 if bad or all_err or external else 0)
