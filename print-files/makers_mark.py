"""MIDCAP AVIATION maker's-mark line (added 2026-12-09).
One small letterspaced line, styled like an FAA chart footer line, placed under the existing art
of a single-placement print file (same canvas size, same position of the existing art).

Style: IBM Plex Mono SemiBold (SIL OFL), all caps, tracking 0.20 em, cap height 0.20 in at print size.
Colour: dark-garment files Khaki #B3AB8B; light-garment files #6F6847 (the darker khaki already used for
small captions in the approved light-garment art).

Placement: horizontally centred on the canvas; the cap top sits GAP (0.30 in) below the lowest ink of the
existing art. If that would leave less than MIN_BOTTOM (0.25 in) under the baseline, the line is moved up
just enough to keep MIN_BOTTOM (never overlapping the art).

Text is converted to outlines (fontTools), so SVG masters carry no font dependency.
02 Turf Strip is skipped on purpose (plane swap in progress); see apply functions.
"""
import os, sys, io, re
import numpy as np
from PIL import Image, ImageCms

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'templates', 'aviation'))
from lib import T, adv, cap_h  # noqa: E402

TEXT = 'MIDCAP AVIATION'
FONT = 'pm_s'          # IBM Plex Mono SemiBold
TRACK = 0.20           # em
CAP = 0.20             # in, cap height
GAP = 0.30             # in, lowest existing ink -> cap top of mark
MIN_BOTTOM = 0.25      # in, baseline -> canvas bottom edge
DPI = 300
COLOR = {'dark': '#B3AB8B', 'light': '#6F6847'}
SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()


def mode_of(path):
    return 'dark' if 'dark-garment' in os.path.basename(path) else 'light'


def mark_width(cap=CAP):
    size = cap / cap_h(FONT)
    return adv(FONT, TEXT, size, TRACK)


def mark_svg(cx, baseline, color, cap=CAP):
    """SVG fragment (inch units): mark centred at x=cx, baseline at y=baseline."""
    size = cap / cap_h(FONT)
    return (f'<g id="makers-mark" data-text="{TEXT}">'
            + T(FONT, TEXT, size, cx, baseline, color, anchor='m', track=TRACK) + '</g>')


def lowest_ink_in(png_path, alpha_thresh=8):
    a = np.array(Image.open(png_path).convert('RGBA'))[..., 3]
    rows = np.where((a > alpha_thresh).any(1))[0]
    return (rows[-1] + 1) / DPI


def plan(png_path, cap=CAP, gap=GAP):
    im = Image.open(png_path)
    cw, ch = im.size[0] / DPI, im.size[1] / DPI
    art_bottom = lowest_ink_in(png_path)
    baseline = art_bottom + gap + cap
    moved = False
    if ch - baseline < MIN_BOTTOM:
        baseline = ch - MIN_BOTTOM
        moved = True
    gap_actual = baseline - cap - art_bottom
    return dict(cw=cw, ch=ch, cx=cw / 2, art_bottom=art_bottom, baseline=baseline,
                cap_top=baseline - cap, gap=gap_actual, bottom_margin=ch - baseline,
                width=mark_width(cap), clamped=moved, color=COLOR[mode_of(png_path)])


def _render_mark_png(p):
    from export import rasterize
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{round(p["cw"]*DPI)}" height="{round(p["ch"]*DPI)}" '
           f'viewBox="0 0 {p["cw"]} {p["ch"]}">{mark_svg(p["cx"], p["baseline"], p["color"])}</svg>')
    tmp = '/tmp/_makers_mark_layer.png'
    rasterize(svg, tmp, round(p['cw'] * DPI))
    return Image.open(tmp).convert('RGBA')


def apply_png(png_path, dry=False, p=None):
    p = p or plan(png_path)
    if p['gap'] < 0.12:
        raise RuntimeError(f'not enough room under the art in {png_path}: gap {p["gap"]:.3f} in')
    if dry:
        return p
    base = Image.open(png_path)
    dpi = base.info.get('dpi', (DPI, DPI))
    icc = base.info.get('icc_profile') or SRGB
    base = base.convert('RGBA')
    layer = _render_mark_png(p)
    assert layer.size == base.size, (layer.size, base.size)
    base.alpha_composite(layer)
    base.save(png_path, dpi=dpi, icc_profile=icc, optimize=True)
    return p


def apply_svg(svg_path, p):
    s = open(svg_path).read()
    if 'id="makers-mark"' in s:
        raise RuntimeError(f'{svg_path} already has a makers-mark')
    m = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', s)
    vw, vh = float(m.group(1)), float(m.group(2))
    assert abs(vw - p['cw']) < 1e-6 and abs(vh - p['ch']) < 1e-6, (vw, vh, p['cw'], p['ch'])
    i = s.rstrip().rfind('</svg>')
    s = s[:i] + mark_svg(p['cx'], p['baseline'], p['color']) + s[i:]
    open(svg_path, 'w').write(s)


BACKUP = os.path.normpath(os.path.join(HERE, '..', 'archive', 'pre-makersmark-2026-12-09'))


def differs_from_backup(path):
    rel = os.path.relpath(os.path.abspath(path), os.path.dirname(HERE))
    bk = os.path.join(BACKUP, rel)
    if not os.path.exists(bk):
        return False
    if path.endswith('.svg'):
        return open(path).read() != open(bk).read()
    a = np.array(Image.open(path).convert('RGBA')).astype(int)
    b = np.array(Image.open(bk).convert('RGBA')).astype(int)
    return a.shape != b.shape or bool((np.abs(a - b).sum(2) > 0).any())


def targets():
    import glob
    out = []
    for pat in ('dtg-single/*/*.png', 'dtg-front-only/*/*.png', 'dtg-front-only/*/*.svg'):
        out += sorted(glob.glob(os.path.join(HERE, pat)))
    return out


def main(argv):
    """python3 makers_mark.py [--dry] [files...]
    Adds the MIDCAP AVIATION line under the art of the given print files (PNG, or SVG companion whose
    position is taken from the PNG of the same name). With no files: every PNG/SVG in dtg-single/ and
    dtg-front-only/ (01 Home Field, 02 Turf Strip, 03 Your Plane).
    Skips a file whose PNG already differs from archive/pre-makersmark-2026-12-09/ (already marked)."""
    dry = '--dry' in argv
    files = [f for f in argv if f != '--dry'] or targets()
    plans = {}
    for f in files:
        f = os.path.abspath(f)
        png = f[:-4] + '.png' if f.endswith('.svg') else f
        root = os.path.dirname(HERE)
        if differs_from_backup(f):
            print('SKIP (already differs from pre-mark backup):', os.path.relpath(f, root)); continue
        if png not in plans:
            # plan from the pre-mark backup PNG, so an SVG handled after its PNG is not measured
            # against the newly added mark
            bk = os.path.join(BACKUP, os.path.relpath(png, root))
            plans[png] = plan(bk if os.path.exists(bk) else png)
        p = plans[png]
        if p['gap'] < 0.12:
            print(f'SKIP (no room, gap {p["gap"]:.2f} in):', os.path.relpath(f, root)); continue
        if not dry:
            if f.endswith('.svg'):
                apply_svg(f, p)
            else:
                apply_png(png, p=p)
        print(f'{"PLAN" if dry else "MARK"} {os.path.relpath(f, root)}: art_bottom={p["art_bottom"]:.2f} '
              f'cap_top={p["cap_top"]:.2f} baseline={p["baseline"]:.2f} gap={p["gap"]:.2f} bottom_margin={p["bottom_margin"]:.2f} '
              f'width={p["width"]:.2f} colour={p["color"]}{" (clamped)" if p["clamped"] else ""}')


if __name__ == '__main__':
    main(sys.argv[1:])
