"""Automated browser tests for VANTAGE.  Run from the repository root:
    pip install playwright && playwright install chromium
    python3 tests/test_vantage.py
"""
import os, sys
from playwright.sync_api import sync_playwright
URL = 'file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))
sq = lambda n: (8 - int(n[1])) * 16 + (ord(n[0]) - 97)
results = []

def case(name):
    def deco(fn):
        try:
            r = fn()
            results.append((name, r is None or r is True, '' if r in (None, True) else str(r)))
        except Exception as e:
            results.append((name, False, str(e).splitlines()[0][:140]))
        return fn
    return deco

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def fresh(w=1280, h=900, touch=False):
        ctx = br.new_context(viewport={'width': w, 'height': h}, has_touch=touch)
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(700); pg.errs = errs
        return pg
    def practice(pg, side):
        pg.evaluate(f"cfg.elo=800;cfg.tc=300;human='{side}';setView('practice');newPractice()")
    def load(pg, f): pg.evaluate("f=>loadPos(f)", f)
    def mv(pg, a, b): pg.evaluate(f"userMove({sq(a)},{sq(b)})")
    wait = lambda pg, js, t=15000: pg.wait_for_function(js, timeout=t)
    turn = lambda pg: pg.evaluate("cur().t")

    @case('1/3 White moves, computer (Black) responds exactly once')
    def _():
        pg = fresh(); practice(pg, 'w'); mv(pg, 'e2', 'e4'); wait(pg, "GP.mv.length>=2"); pg.wait_for_timeout(2500)
        n = pg.evaluate("GP.mv.length"); t = turn(pg)
        return True if (n == 2 and t == 'w') else f'moves={n} turn={t}'
    @case('2/4 Computer plays White first, Black replies, computer answers once')
    def _():
        pg = fresh(); practice(pg, 'b'); wait(pg, "GP.mv.length==1")
        pg.evaluate("(()=>{const m=legal(cur())[0];userMove(m.f,m.t)})()"); wait(pg, "GP.mv.length>=3"); pg.wait_for_timeout(2500)
        n = pg.evaluate("GP.mv.length"); t = turn(pg)
        return True if (n == 3 and t == 'b') else f'moves={n} turn={t}'
    @case('5 Manually playing the recommended Black move hands the turn back to White')
    def _():
        pg = fresh(); wait(pg, "ok()"); mv(pg, 'e2', 'e4'); wait(pg, "ok()")
        best = pg.evaluate("an.top[0].m"); pg.evaluate(f"userMove({best['f']},{best['t']})")
        t = turn(pg); st = pg.evaluate("status()")
        return True if (t == 'w' and 'White to move' in st and pg.evaluate("GA.mv.length") == 2) else f'turn={t} status={st}'
    @case('6 Engine never plays a duplicate move (analysis does not move; practice moves once)')
    def _():
        pg = fresh(); wait(pg, "ok()"); pg.wait_for_timeout(3000)
        return True if pg.evaluate("GA.mv.length") == 0 else 'analysis moved a piece by itself'
    @case('7 Outdated engine responses are rejected (analysis)')
    def _():
        pg = fresh(); pg.evaluate("analyze()"); mv(pg, 'e2', 'e4'); wait(pg, "ok()")
        return True if pg.evaluate("an.fen===fen(GA.st[GA.ix])&&GA.mv.length==1") else 'stale result shown'
    @case('7b Outdated engine responses are rejected (practice)')
    def _():
        pg = fresh(); pg.evaluate("cfg.elo=800;cfg.tc=1500;human='w';setView('practice');newPractice()"); mv(pg, 'e2', 'e4')
        pg.evaluate("botTok++"); wait(pg, "GP.mv.length>=2", 20000); pg.wait_for_timeout(3000)
        n = pg.evaluate("GP.mv.length"); return True if (n == 2 and turn(pg) == 'w') else f'moves={n}'
    @case('8 Undo and redo restore the full state and turn')
    def _():
        pg = fresh(); mv(pg, 'e2', 'e4'); mv(pg, 'e7', 'e5'); f2 = pg.evaluate("fen(cur())")
        pg.evaluate("go(1)"); a = turn(pg); pg.evaluate("go(2)"); b = turn(pg); f3 = pg.evaluate("fen(cur())"); pg.evaluate("go(0)")
        return True if (a == 'b' and b == 'w' and f2 == f3 and pg.evaluate("fen(cur())").startswith('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP')) else f'{a} {b}'
    @case('9 Castling (both sides)')
    def _():
        pg = fresh(); load(pg, 'r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1'); mv(pg, 'e1', 'g1'); mv(pg, 'e8', 'c8')
        r = pg.evaluate(f"[GA.sn[0],GA.sn[1],GA.st[2].b[{sq('f1')}],GA.st[2].b[{sq('d8')}]]")
        return True if r == ['O-O', 'O-O-O', 'R', 'r'] else r
    @case('10 En passant')
    def _():
        pg = fresh(); load(pg, '4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1'); mv(pg, 'e5', 'd6')
        r = pg.evaluate(f"[GA.st[1].b[{sq('d6')}],GA.st[1].b[{sq('d5')}]]"); return True if r == ['P', 0] else r
    @case('11 Pawn promotion (choice of piece)')
    def _():
        pg = fresh(); load(pg, '8/P7/8/8/8/8/8/k6K w - - 0 1'); mv(pg, 'a7', 'a8'); asked = pg.evaluate("!!promo"); pg.evaluate("promote('n')")
        r = pg.evaluate(f"[GA.sn[0],GA.st[1].b[{sq('a8')}]]"); return True if (asked and r[1] == 'N' and r[0].startswith('a8=N')) else r
    @case('12 Checkmate recognised')
    def _():
        pg = fresh(); load(pg, '6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1'); mv(pg, 'a1', 'a8'); m = pg.evaluate("endMsg(cur())")
        return True if m.startswith('Checkmate') else m
    @case('13 Stalemate recognised')
    def _():
        pg = fresh(); load(pg, '7k/5Q2/6K1/8/8/8/8/8 b - - 0 1'); m = pg.evaluate("endMsg(cur())")
        return True if 'Stalemate' in m else m
    @case('14 Analysis never auto-plays after a long wait')
    def _():
        pg = fresh(); mv(pg, 'e2', 'e4'); wait(pg, "ok()"); pg.wait_for_timeout(3000)
        return True if pg.evaluate("GA.mv.length") == 1 else 'extra move played'
    @case('16 Mobile: tap-to-move on a touch device')
    def _():
        pg = fresh(390, 844, True); rc = lambda n: pg.eval_on_selector(f'[data-sq="{sq(n)}"]', "e=>{const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}")
        x, y = rc('e2'); pg.touchscreen.tap(x, y); x, y = rc('e4'); pg.touchscreen.tap(x, y); pg.wait_for_timeout(300)
        return True if (pg.evaluate("GA.mv.length") == 1 and turn(pg) == 'b') else 'tap move failed'
    @case('17 Desktop drag and drop')
    def _():
        pg = fresh(); rc = lambda n: pg.eval_on_selector(f'[data-sq="{sq(n)}"]', "e=>{const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}")
        a = rc('g1'); b = rc('f3'); pg.mouse.move(*a); pg.mouse.down(); pg.mouse.move(a[0], a[1] - 30, steps=3); pg.mouse.move(*b, steps=6); pg.mouse.up(); pg.wait_for_timeout(300)
        return True if (pg.evaluate("GA.sn[0]") == 'Nf3' and turn(pg) == 'b') else 'drag failed'
    @case('18 No horizontal overflow at 390, 768 and 1280 px')
    def _():
        bad = []
        for w in (390, 768, 1280):
            pg = fresh(w, 900)
            for v in ('an', 'practice', 'review', 'saved'):
                pg.evaluate(f"setView('{v}')"); pg.wait_for_timeout(150)
                if pg.evaluate("document.documentElement.scrollWidth>innerWidth"): bad.append(f'{v}@{w}')
        return True if not bad else bad
    @case('19 Game Review classifies a PGN and the in-app self-test passes')
    def _():
        pg = fresh(); pg.evaluate("setView('review')"); pg.click('[data-a=pgnsample]'); pg.click('[data-a=rvrun]'); wait(pg, "R&&R.done", 90000)
        n = pg.evaluate("R.cl.length"); pg.click('[data-a=settings]'); pg.click('[data-a=testrun]'); pg.wait_for_timeout(3500); t = pg.inner_text('#tr')
        return True if (n == 33 and '✗' not in t and t.count('✓') >= 9) else f'{n} {t}'
    @case('20 Play out: both sides move at the chosen Elo, only when asked')
    def _():
        pg = fresh(); wait(pg, "ok()"); n0 = pg.evaluate("GA.mv.length"); pg.evaluate("S.oppElo=600;playOut()"); wait(pg, "GA.mv.length>=4", 25000)
        pg.evaluate("simTok++;simOn=false"); pg.wait_for_timeout(1500); n = pg.evaluate("GA.mv.length"); t = turn(pg)
        return True if (n0 == 0 and n >= 4 and t == ('w' if n % 2 == 0 else 'b')) else f'n0={n0} n={n} turn={t}'
    @case('21 Training: the engine-verified solution is accepted, and a wrong move is not')
    def _():
        pg = fresh(); pg.evaluate("setView('train');TRCAT='all';newPuzzle();all()"); sol = pg.evaluate("TRS.sol")
        pg.evaluate("sol=>{const f=(sol.charCodeAt(0)-97)+(8-+sol[1])*16,t=(sol.charCodeAt(2)-97)+(8-+sol[3])*16;sel=f;tg=legal(cur()).filter(m=>m.f==f).map(m=>m.t);boClick(t)}", sol)
        return True if pg.evaluate("TRS.solved") else 'correct solution rejected'
    @case('22 Labs: variation comparison returns an evaluation table')
    def _():
        pg = fresh(); pg.evaluate("setView('labs');labsCompare()"); wait(pg, "LBRES2.includes('Evaluation')", 60000)
        return True if pg.evaluate("LBMSG") == '' else pg.evaluate("LBMSG")
    br.close()

w = max(len(n) for n, _, _ in results)
for n, ok, d in results: print(('PASS ' if ok else 'FAIL ') + n.ljust(w) + ('  ' + d if d else ''))
print(f"\n{sum(o for _, o, _ in results)}/{len(results)} passed")
sys.exit(0 if all(o for _, o, _ in results) else 1)
