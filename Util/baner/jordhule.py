"""
Lukket jordhule (bane 5 fra 2026-12-06), brukt av hule.py når banen kaller
g.lukket_hule(...).

Jorda fyller ALT rundt hulegangen, så man aldri ser bunnen av en "hylle":
- lufta er området mellom taket og gulvet; sprekkene er sjakter som går
  rett ned i mørket,
- jorda blir mørkere jo lenger den er fra lufta, og går over i MORK mot
  kanten av flisene. Over og under flisene legger levelN.lua mørke
  rektangler i samme farge (oppsett.mork), så det ser ut som jorda
  fortsetter,
- sjaktene blir mørke nedover.

Pynt (røtter, steiner, gamle markganger i jorda, rotbroer) tegnes oppå.
Kollisjonen lages for gulvet og for taket hver for seg, så begge flatene
blir nøyaktige (lag_bane.kollisjon er nøyaktig på toppen av hver bit).
"""
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

import lag_bane as L

MORK = (14, 6, 1)          # dyp jord / mørket i sjaktene, også i levelN.lua
UNDER = 300                # jord under gulvet i flisene (blir MORK mot kanten)
OVER = 200                 # jord over taket i flisene
DYP = 4000                 # så langt ned sjaktene tegnes (verden, px)
STOR = 60000


def bolge(fro, amp, bolger):
    """Glatt 1D-støy (sum av sinuser) av verdens-x, lik for alle fliser."""
    rng = np.random.default_rng(fro)
    ledd = [(2 * math.pi / l, rng.uniform(0, 2 * math.pi), rng.uniform(0.5, 1.0)) for l in bolger]
    tot = sum(a for _, _, a in ledd)
    return lambda x: amp * sum(a * np.sin(k * np.asarray(x, float) + p) for k, p, a in ledd) / tot


def chaikin_aapen(pkt, runder=2):
    p = np.asarray(pkt, float)
    for _ in range(runder):
        q = 0.75 * p[:-1] + 0.25 * p[1:]
        r = 0.25 * p[:-1] + 0.75 * p[1:]
        midt = np.stack([q, r], axis=1).reshape(-1, 2)
        p = np.vstack([p[:1], midt, p[-1:]])
    return p


class Linjer:
    """Gulv- og taklinja for hele banen i verdens-px (beregnes én gang)."""

    def __init__(self, g, fro):
        self.g = g
        n_gulv = bolge(fro + 1, 6.0, (520, 910, 1500))
        n_tak = bolge(fro + 2, 18.0, (330, 610, 1100))
        n_vegg = bolge(fro + 3, 9.0, (90, 170))
        biter = [b for b in g.biter if len(b) >= 2]
        self.x0 = biter[0][0][0] - 900
        self.x1 = biter[-1][-1][0] + 900
        # gulvet: hver bit tett med punkter, vegger ned i sjaktene
        gulv = []
        for i, b in enumerate(biter):
            xs = np.array([p[0] for p in b], float)
            ys = np.array([p[1] for p in b], float)
            if i == 0:   # forleng bakover i samme helling
                k = (ys[1] - ys[0]) / (xs[1] - xs[0])
                xs = np.concatenate([[self.x0], xs])
                ys = np.concatenate([[ys[0] - k * (xs[1] - self.x0)], ys])
            if i == len(biter) - 1:
                k = (ys[-1] - ys[-2]) / (xs[-1] - xs[-2])
                xs = np.concatenate([xs, [self.x1]])
                ys = np.concatenate([ys, [ys[-1] + k * (self.x1 - xs[-1])]])
            tx = np.arange(xs[0], xs[-1], 20.0)
            tx = np.append(tx, xs[-1])
            ty = np.interp(tx, xs, ys) + n_gulv(tx)
            topp = list(zip(tx, ty))
            if i > 0:    # venstre vegg opp fra sjakta
                vy = np.arange(ty[0] + DYP, ty[0], -40.0)
                gulv += [(tx[0] + n_vegg(y) + 4 + (y - ty[0]) * 0.03, y) for y in vy]
            gulv += topp
            if i < len(biter) - 1:   # høyre vegg ned i sjakta
                vy = np.arange(ty[-1] + 40, ty[-1] + DYP, 40.0)
                gulv += [(tx[-1] + n_vegg(y) - 4 - (y - ty[-1]) * 0.03, y) for y in vy]
        self.gulv = chaikin_aapen(gulv, 2)
        tx = np.arange(self.x0, self.x1, 20.0)
        self.tak = np.stack([tx, np.array([g.tak_y(x) for x in tx]) + n_tak(tx)], axis=1)
        self.tak = chaikin_aapen(self.tak, 1)

    def maske(self, ox, oy, bredde, hoyde, dryppene):
        """(luft, jord-uten-pynt) for et utsnitt."""
        def lokal(pts):
            return [(float(x - ox), float(y - oy)) for x, y in pts]
        a = Image.new("L", (bredde, hoyde), 0)
        ImageDraw.Draw(a).polygon(lokal(list(map(tuple, self.tak)) + [(self.x1, STOR), (self.x0, STOR)]), fill=255)
        b = Image.new("L", (bredde, hoyde), 0)
        ImageDraw.Draw(b).polygon(lokal([(self.x0, -STOR)] + list(map(tuple, self.gulv)) + [(self.x1, -STOR)]),
                                  fill=255)
        luft = (np.asarray(a) > 127) & (np.asarray(b) > 127)
        # drypp fra taket (jord, men uten kollisjon)
        d = Image.new("L", (bredde, hoyde), 0)
        dr = ImageDraw.Draw(d)
        for pts in dryppene:
            dr.polygon(lokal(pts), fill=255)
        drypp = np.asarray(d) > 127
        return luft & ~drypp, drypp


def dryppformer(g, rng):
    ut = []
    for x, lang in g.hule_drypp:
        y = g.tak_y(x) + 10
        b = lang * rng.uniform(0.35, 0.5)
        ut.append([(x - b, y - 40), (x - b * 0.35, y + lang * 0.55), (x + rng.uniform(-6, 6), y + lang),
                   (x + b * 0.3, y + lang * 0.5), (x + b, y - 40)])
    return ut


# ------------------------------------------------------------ pynt

def _rot(dr, x, y, lengde, rng, farge, tykk=None):
    a = rng.uniform(0, 6.3)
    sving = rng.uniform(6, 16) * (lengde / 100) ** 0.5
    n = max(8, int(lengde / 8))
    pts = [(x + math.sin(a + t * 3.4) * sving * t, y + t * lengde) for t in np.linspace(0, 1, n)]
    tykk = tykk or rng.uniform(8, 13)
    for farge_, ekstra in ((L.STREK, 3), (farge, 0)):
        for i in range(len(pts) - 1):
            w = max(1, int(round(tykk * (1 - i / len(pts)) ** 0.8)) + ekstra)
            dr.line([pts[i], pts[i + 1]], fill=farge_ + (255,), width=w)
            r = w / 2
            dr.ellipse([pts[i + 1][0] - r, pts[i + 1][1] - r, pts[i + 1][0] + r, pts[i + 1][1] + r],
                       fill=farge_ + (255,))
    for _ in range(int(rng.integers(1, 3 + lengde // 80))):
        i = int(rng.integers(2, max(3, len(pts) - 2)))
        x0, y0 = pts[i]
        s = rng.choice([-1, 1])
        lang = rng.uniform(14, 30)
        trad = [(x0, y0), (x0 + s * lang * 0.5, y0 + lang * 0.5), (x0 + s * lang * 0.7, y0 + lang)]
        dr.line(trad, fill=L.STREK + (255,), width=5)
        dr.line(trad, fill=farge + (255,), width=3)


def _stein(dr, x, y, rx, ry, rng, farge):
    pts = []
    for i in range(9):
        a = i / 9 * 2 * math.pi + rng.uniform(-0.15, 0.15)
        k = rng.uniform(0.82, 1.08)
        pts.append((x + math.cos(a) * rx * k, y + math.sin(a) * ry * k))
    dr.polygon(pts, fill=L.STREK + (255,))
    inn = [(x + (px - x) * 0.86, y + (py - y) * 0.86) for px, py in pts]
    dr.polygon(inn, fill=farge + (255,))
    lys = tuple(min(255, c + 26) for c in farge)
    dr.ellipse([x - rx * 0.5, y - ry * 0.6, x + rx * 0.05, y - ry * 0.15], fill=lys + (255,))


def _rotbro(dr, a, b, rng, farge, tykk=30):
    """Tjukk rot over en sprekk, fra kanten a til landingen b (lokalt).
    Toppen av rota er rulleflata."""
    n = 40
    pts = []
    for i in range(n + 1):
        t = i / n
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t + tykk / 2 + 3 * math.sin(t * 7 + 1)
        pts.append((x, y))
    for farge_, ekstra in ((L.STREK, 4), (farge, 0)):
        for i in range(n):
            w = int(tykk * (0.85 + 0.15 * math.sin(i * 0.5))) + ekstra
            dr.line([pts[i], pts[i + 1]], fill=farge_ + (255,), width=w)
            r = w / 2
            dr.ellipse([pts[i][0] - r, pts[i][1] - r, pts[i][0] + r, pts[i][1] + r], fill=farge_ + (255,))
    # bark: noen mørke streker langs rota, og trevler som henger under
    mork = tuple(int(c * 0.65) for c in farge)
    for i in range(3, n - 3, 3):
        x, y = pts[i]
        dr.line([(x - 10, y - tykk * 0.15 + rng.uniform(-3, 3)), (x + 10, y - tykk * 0.1)], fill=mork + (255,),
                width=2)
    for i in range(2, n - 1, 4):
        x, y = pts[i]
        _rot(dr, x, y + tykk * 0.35, rng.uniform(25, 70), rng, farge, tykk=5)


def _markgang(dr, pts, farge_kant, farge_inne, bredde):
    for farge, w in ((L.STREK, bredde + 6), (farge_kant, bredde + 3), (farge_inne, bredde)):
        for i in range(len(pts) - 1):
            dr.line([pts[i], pts[i + 1]], fill=farge + (255,), width=w)
            r = w / 2
            dr.ellipse([pts[i][0] - r, pts[i][1] - r, pts[i][0] + r, pts[i][1] + r], fill=farge + (255,))


class Pynt:
    """Tilfeldige valg gjøres én gang for hele banen (likt i alle fliser)."""

    def __init__(self, g, fro):
        rng = np.random.default_rng(fro)
        pts = [p for b in g.biter for p in b]
        x0, x1 = min(p[0] for p in pts) - 400, max(p[0] for p in pts) + 400
        self.kanter = [b[0][0] for b in g.biter[1:]] + [b[-1][0] for b in g.biter[:-1]]
        self.rotter = []
        x = x0
        while x < x1:
            rom = g.rom_styrke(x)
            if rom > 0.3:   # rotgardin i hulerom
                self.rotter.append((x, rng.uniform(60, 90 + 160 * rom), int(rng.integers(1 << 30))))
                x += rng.uniform(35, 90)
            else:
                self.rotter.append((x, rng.uniform(30, 85), int(rng.integers(1 << 30))))
                x += rng.uniform(170, 400)
        self.steiner = []
        x = x0
        while x < x1:
            for hvor in ("gulv", "gulv", "tak"):
                dy = rng.uniform(30, 280) if hvor == "gulv" else rng.uniform(25, 200)
                rx = rng.uniform(9, 30) if rng.uniform() < 0.85 else rng.uniform(34, 52)
                self.steiner.append((x + rng.uniform(-120, 120), hvor, dy, rx, rx * rng.uniform(0.55, 0.78),
                                     int(rng.integers(1 << 30))))
            x += rng.uniform(220, 480)
        # gamle markganger i jorda under gulvet
        self.ganger = []
        x = x0 + 300
        while x < x1:
            y = g.gulv_y(x) + rng.uniform(70, 170)
            a = rng.uniform(-0.6, 0.6)
            gang = [(x, y)]
            for _ in range(int(rng.integers(10, 26))):
                a += rng.uniform(-0.45, 0.45)
                x += math.cos(a) * 18
                y += math.sin(a) * 18
                gang.append((x, y))
            self.ganger.append((gang, int(rng.integers(11, 17))))
            x += rng.uniform(500, 1100)

    def tegn(self, bilde, g, luft, jord, ox, oy, rotfarge, steinfarge, jordfarge):
        hoyde, bredde = luft.shape
        dr = ImageDraw.Draw(bilde)
        avst = nd.distance_transform_edt(jord)
        # markganger først (inne i jorda)
        gang_kant = tuple(int(c * 0.8) for c in jordfarge)
        gang_inne = tuple(int(c * 0.35) for c in jordfarge)
        for gang, b in self.ganger:
            lok = [(x - ox, y - oy) for x, y in gang]
            if not all(0 <= x < bredde and 0 <= y < hoyde for x, y in lok):
                continue
            if min(avst[int(y), int(x)] for x, y in lok) < 28:
                continue
            _markgang(dr, lok, gang_kant, gang_inne, b)
        for x, hvor, dy, rx, ry, fro_s in self.steiner:
            y = g.tak_y(x) - dy if hvor == "tak" else g.gulv_y(x) + dy
            lx, ly = x - ox, y - oy
            if rx + 2 <= lx < bredde - rx - 2 and ry + 2 <= ly < hoyde - ry - 2 and avst[int(ly), int(lx)] > rx + 14:
                _stein(dr, lx, ly, rx, ry, np.random.default_rng(fro_s), steinfarge)
        for x, lang, fro_r in self.rotter:
            ty = g.tak_y(x)
            lx = x - ox
            if not (0 <= lx < bredde) or min(abs(x - k) for k in self.kanter) < 120:
                continue
            # finn underkanten av taket i denne kolonnen nær taklinja
            y0 = int(ty - oy) - 60
            if y0 < 0 or y0 + 120 >= hoyde:
                continue
            kol = luft[y0:y0 + 120, int(lx)]
            if not kol.any():
                continue
            ly = y0 + int(np.argmax(kol)) - 10
            _rot(dr, lx, ly, lang, np.random.default_rng(fro_r), rotfarge)
        rng = np.random.default_rng(5)
        for a, b in g.broer:
            _rotbro(dr, (a[0] - 30 - ox, a[1] - oy), (b[0] + 40 - ox, b[1] - oy), rng, rotfarge)


def rotbro_maske(g, ox, oy, bredde, hoyde, tykk=30):
    m = Image.new("L", (bredde, hoyde), 0)
    dr = ImageDraw.Draw(m)
    for a, b in g.broer:
        a2 = (a[0] - 30 - ox, a[1] - oy + tykk / 2)
        b2 = (b[0] + 40 - ox, b[1] - oy + tykk / 2)
        dr.line([a2, b2], fill=255, width=tykk)
    return np.asarray(m) > 127


# ------------------------------------------------------------ flis

def tegn_flis(bane, g, origo, k, palett, W, H, MARG, pad=400):
    from hule import eier, innenfor   # unngå sirkulær import ved oppstart
    ox, oy = origo[k]
    bx, by = ox - pad, oy - pad
    bw, bh = W + 2 * pad, H + 2 * pad
    if not hasattr(g, "_linjer"):
        g._linjer = Linjer(g, 300 * bane)
        g._pynt = Pynt(g, 77 * bane)
        g._drypp = dryppformer(g, np.random.default_rng(9 * bane))
    lin, pynt = g._linjer, g._pynt
    luft, drypp = lin.maske(bx, by, bw, bh, g._drypp)
    bro = rotbro_maske(g, bx, by, bw, bh)
    jord = ~luft
    felt = nd.gaussian_filter((jord & ~bro).astype(np.float32), 2.5)
    for nokkel, verdi in palett.items():
        setattr(L, nokkel, verdi)
    bilde = L.mal(felt, 10 * bane + k)
    a = np.asarray(bilde).astype(np.float32)
    # mørkere jo lenger fra lufta, og mot kanten av flisene
    d = nd.distance_transform_edt(jord)
    xs = np.arange(bw) + bx
    gy = np.array([g.gulv_y(x) for x in xs])
    ty = np.array([g.tak_y(x) for x in xs])
    yy = (np.arange(bh) + by)[:, None]
    under = yy - gy[None, :]                    # dybde under gulvlinja
    t = np.clip((d - 130) / 170, 0, 1)
    t = np.maximum(t, np.clip((under - 110) / 170, 0, 1))
    inn = innenfor(origo, bx, by, bw, bh)
    t = np.maximum(t, 1 - inn)
    mork = np.array(MORK, np.float32)
    a[..., :3] = a[..., :3] * (1 - t[..., None]) + mork * t[..., None]
    a[..., 3] = np.where(jord, 255, a[..., 3])
    # sjaktene: mørkt nedover fra gulvlinja
    sjakt = luft & (under > 0)
    s = np.clip(under / 230, 0, 1) ** 0.8
    a[sjakt, :3] = mork
    a[sjakt, 3] = 255 * s[sjakt]
    bilde = Image.fromarray(a.round().astype(np.uint8), "RGBA")
    pynt.tegn(bilde, g, luft, jord, bx, by, rotfarge=(96, 60, 28), steinfarge=(104, 94, 84),
              jordfarge=palett["KANT"])
    crop = (pad, pad, pad + W, pad + H)
    bilde = bilde.crop(crop)
    e = eier(origo)[k]
    a = np.asarray(bilde).copy()
    a[~e, 3] = 0
    # kollisjon: gulv (inkl. rotbroer) og tak hver for seg, bare nær lufta
    jord_k = (jord & ~drypp) | bro
    jord_k = jord_k[pad:pad + H, pad:pad + W] & e
    gy_c, ty_c = gy[pad:pad + W], ty[pad:pad + W]
    yy_c = (np.arange(H) + oy)[:, None]
    gulvdel = jord_k & (yy_c > ty_c[None, :] + 40) & (yy_c < gy_c[None, :] + 420)
    takdel = jord_k & (yy_c <= ty_c[None, :] + 40) & (yy_c > ty_c[None, :] - 220)
    return Image.fromarray(a, "RGBA"), gulvdel, takdel


def kollisjon(gulvdel, takdel):
    former = L.kollisjon(gulvdel) if gulvdel.any() else []
    if takdel.any():
        H = takdel.shape[0]
        for f in L.kollisjon(np.ascontiguousarray(takdel[::-1])):
            former.append([(x, H - y) for x, y in f][::-1])
    return former
