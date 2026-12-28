# Concept-03 side profiles, traced from public-domain / freely licensed line drawings (sources: work/profiles/SOURCES.md, private).
# Profiles are addressed by generic ID only. Since 2026-12-28 nine generic profiles are available (see registry below).
# No names, logos or liveries. Coordinates: 10 units = overall length, x=0 at tail-most point,
# x grows toward the nose (right), y=0 at ground, y up.
import json, os, re
_here=os.path.dirname(os.path.abspath(__file__))
def _load(p):
    # paths may be strings or {'d': ...} dicts (high-wing formats); normalise to strings
    return [x['d'] if isinstance(x,dict) else x for x in json.load(open(os.path.join(_here,p)))['paths']]
# Profile registry (generic IDs only, no make/model anywhere).
# 2026-12-15: only the two NASA redraws were offered (high-wing-nasa, low-wing-nasa = buyer label "Low-wing 2").
# 2026-12-28 (Jeremy approved): nine generic side profiles are offered, chosen by the buyer in a separate
# "Plane profile" field: High-wing, Low-wing 1, Low-wing 2, Low-wing 3, Low-wing 4, Low-wing 5,
# Taildragger 1, Taildragger 2, Taildragger 3. The redrawn data for low-wing-1/3/4/5 and taildragger-1/2/3 is in data/.
# Still retired: high-wing-1 and the ID low-wing-2 (there is no low-wing-2 data file; the buyer label "Low-wing 2"
# is the alias for low-wing-nasa and is handled by ALIASES before the retired check).
PROFILE_IDS_9=('high-wing-nasa','low-wing-1','low-wing-nasa','low-wing-3','low-wing-4','low-wing-5',
               'taildragger-1','taildragger-2','taildragger-3')
NASA_IDS=('high-wing-nasa','low-wing-nasa')
# ext = ink height in units (solid bbox height, used to centre the trucker badge plane)
_EXT={'high-wing-nasa':2.946,'low-wing-nasa':3.346,
      'low-wing-1':3.013,'low-wing-3':2.911,'low-wing-4':3.469,'low-wing-5':3.161,
      'taildragger-1':3.170,'taildragger-2':3.078,'taildragger-3':3.129}
# id -> dict(line=paths, solid=paths, stroke=True if the line art is open centre-lines drawn with stroke-width,
#            ext=ink height in units (solid bbox, used to centre badges), source=(line file, solid file))
# All nine profiles are filled outline art (stroke=False).
PROFILES={}
for _id in PROFILE_IDS_9:
    _lf,_sf=f'data/{_id}_line_units.json',f'data/{_id}_solid_units.json'
    PROFILES[_id]=dict(line=_load(_lf),solid=_load(_sf),stroke=False,ext=_EXT[_id],source=(_lf,_sf))
RETIRED_IDS=('high-wing-1','low-wing-2')
# Buyer-facing labels (normalised: lower case, spaces/underscores -> hyphens) and legacy wing-type aliases.
ALIASES={'high':'high-wing-nasa','low':'low-wing-nasa',
         'high-wing':'high-wing-nasa','highwing':'high-wing-nasa',
         'low-wing':'low-wing-nasa','lowwing':'low-wing-nasa',
         'low-wing-2':'low-wing-nasa','lowwing-2':'low-wing-nasa',
         'taildragger-1':'taildragger-1','taildragger-2':'taildragger-2','taildragger-3':'taildragger-3'}
LABELS={'high-wing-nasa':'High-wing','low-wing-1':'Low-wing 1','low-wing-nasa':'Low-wing 2','low-wing-3':'Low-wing 3',
        'low-wing-4':'Low-wing 4','low-wing-5':'Low-wing 5','taildragger-1':'Taildragger 1','taildragger-2':'Taildragger 2',
        'taildragger-3':'Taildragger 3'}
PROFILE_IDS=list(PROFILES)          # canonical profile IDs (all nine)
ACCEPTED_IDS=PROFILE_IDS+list(ALIASES)   # everything resolve() accepts
class RetiredProfileError(ValueError):
    """Raised when a retired profile ID (high-wing-1, low-wing-2) is requested."""
def _choices():
    return ', '.join(PROFILE_IDS)
def _norm(kind):
    k=str(kind).strip().lower() if kind is not None else ''
    k=re.sub(r'[\s_]+','-',k)
    return re.sub(r'-+','-',k)
def resolve(kind):
    """Accept one of the nine profile IDs, a legacy 'high'/'low' alias, or a buyer label such as
    'High-wing', 'Low-wing', 'Low-wing 3' or 'Taildragger 2' (case-insensitive, hyphen or space);
    return the canonical profile ID. Retired IDs and unknown IDs raise ValueError."""
    k=_norm(kind)
    if k in ALIASES: return ALIASES[k]
    if k in RETIRED_IDS:
        raise RetiredProfileError(f'profile "{k}" is retired and is no longer available. Choose '+_choices()+'.')
    if k not in PROFILES: raise ValueError(f'unknown profile "{kind}". Choose '+_choices()+'.')
    return k
def label(kind): return LABELS[resolve(kind)]
def is_taildragger(kind): return resolve(kind).startswith('taildragger')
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
