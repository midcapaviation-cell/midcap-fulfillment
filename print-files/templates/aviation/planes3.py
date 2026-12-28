# Concept-03 side profiles, traced from public-domain / freely licensed line drawings (sources: work/profiles/SOURCES.md, private).
# Profiles are addressed by generic ID only. Since 2026-12-15 only the NASA redraws are available (see NASA-only registry below).
# No names, logos or liveries. Coordinates: 10 units = overall length, x=0 at tail-most point,
# x grows toward the nose (right), y=0 at ground, y up.
import json, os
_here=os.path.dirname(os.path.abspath(__file__))
def _load(p):
    # paths may be strings or {'d': ...} dicts (high-wing formats); normalise to strings
    return [x['d'] if isinstance(x,dict) else x for x in json.load(open(os.path.join(_here,p)))['paths']]
# 2026-12-15: NASA-only registry. The old profiles high-wing-1 and low-wing-1..5 have weak public-domain
# provenance (work/PROVENANCE.md) and must never ship. Their data files were moved out of data/ to
# archive/old-profiles-2026-12-15/ (copies also in archive/pre-plane-tooling-2026-12-15/). Only the two NASA redraws
# (high-wing-nasa: NASA TP-1927 Fig. 1, modified 2026-12-15; low-wing-nasa: NASA TP-2644 Fig. 3) are loaded here.
#
# RETIRED (2026-12-15): the old buyer-facing IDs high-wing-1 and low-wing-1..5 are no longer selectable. They are NOT
# aliased to anything: asking for one raises RetiredProfileError (a ValueError) that names the two current profiles.
#   legacy wing-type aliases still accepted: high -> high-wing-nasa, low -> low-wing-nasa
# Buyer choice is two silhouettes (high-wing-nasa, low-wing-nasa).
NASA_IDS=('high-wing-nasa','low-wing-nasa')
_EXT_NASA={'high-wing-nasa':2.946,'low-wing-nasa':3.346}
# id -> dict(line=paths, solid=paths, stroke=True if the line art is open centre-lines drawn with stroke-width,
#            ext=ink height in units (solid bbox, used to centre badges), source=(line file, solid file))
PROFILES={}
for _id in NASA_IDS:
    _lf,_sf=f'data/{_id}_line_units.json',f'data/{_id}_solid_units.json'
    PROFILES[_id]=dict(line=_load(_lf),solid=_load(_sf),stroke=False,ext=_EXT_NASA[_id],source=(_lf,_sf))
RETIRED_IDS=('high-wing-1',)+tuple(f'low-wing-{_n}' for _n in (1,2,3,4,5))
ALIASES={'high':'high-wing-nasa','low':'low-wing-nasa'}
PROFILE_IDS=list(PROFILES)          # canonical (NASA) profile IDs
ACCEPTED_IDS=PROFILE_IDS+list(ALIASES)   # everything resolve() accepts
class RetiredProfileError(ValueError):
    """Raised when a retired profile ID (high-wing-1, low-wing-1..5) is requested."""
def _choices():
    return 'high-wing-nasa (alias: high) or low-wing-nasa (alias: low)'
def resolve(kind):
    """Accept a NASA profile ID or the legacy 'high'/'low' wing-type alias; return the canonical NASA profile ID.
    Retired IDs (high-wing-1, low-wing-1..5) and unknown IDs raise ValueError."""
    k=str(kind).strip() if kind is not None else ''
    if k in RETIRED_IDS:
        raise RetiredProfileError(f'profile "{k}" was retired on 2026-12-15 and is no longer available. Choose '+_choices()+'.')
    k=ALIASES.get(k,k)
    if k not in PROFILES: raise ValueError(f'unknown profile "{kind}". Choose '+_choices()+'.')
    return k
def source_files(kind): return PROFILES[resolve(kind)]['source']
def solid_paths(kind): return PROFILES[resolve(kind)]['solid']
def extent(kind): return PROFILES[resolve(kind)]['ext']
def is_high(kind): return resolve(kind).startswith('high-wing')


def _g(inner,x,y,s):
    return f'<g transform="translate({x},{y}) scale({s},{-s})">{inner}</g>'

def side(kind,x,y,s,ink,mode='line',paper=None,sw=0.045,win_knock=False,emb=False,halo=0.0,fairings=True,detail=True):
    prof=PROFILES[resolve(kind)]
    if mode=='solid':
        d=" ".join(prof["solid"])
        if halo:
            inner=f'<path d="{d}" fill="{ink}" stroke="{ink}" stroke-width="{2*halo:.3f}" stroke-linejoin="round" fill-rule="evenodd"/>'
        else:
            inner=f'<path d="{d}" fill="{ink}" fill-rule="evenodd"/>'
    elif prof['stroke']:
        inner=(f'<g fill="none" stroke="{ink}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">'
               +''.join(f'<path d="{d}"/>' for d in prof['line'])+'</g>')
    else:
        inner=f'<path d="{" ".join(prof["line"])}" fill="{ink}" fill-rule="evenodd"/>'
    return _g(inner,x,y,s)
