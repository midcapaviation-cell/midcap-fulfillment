#!/usr/bin/env python3
"""One-command personalized-order processor: Etsy order fields -> print files + proof + ORDER.md in print-files/orders/<order>/.

  python3 process_order.py --order-id 3001 --product "Your Plane tee" --color "Navy" --size L --note "N499GT, low-wing"
  python3 process_order.py order.json          # {"order_id":..., "product":..., "color":..., "size":..., "note":...}

Lineup (Dec 15, 2026, Jeremy): personalized apparel is ONLY the Gildan 5000 tee and the Gildan 18500 hoodie (colours Navy and Sand only; White and Black were removed Dec 15, 2026).
Comfort Colors 1717 and Cotton Heritage M2580 are no longer offered: an order naming them (or their Heavy/Premium options, Khaki, Ivory, Bone,
Navy Blazer) goes to NEEDS REVIEW. Every tee/hoodie gets a back print plus the one-line bold "MIDCAP AVIATION" left-chest front print (ads/front-mark-v2 line-bold mark, about 4.5 in wide).
Nothing is uploaded, listed or sent. Every run ends with a proof for Jeremy to approve (or a NEEDS-REVIEW section with a suggested
buyer message for Jeremy to approve). Ambiguous or invalid input is never guessed.
Exit codes: 0 proof ready for Jeremy's approval, 3 needs review (ORDER.md written), 2 bad command input.
"""
import argparse, os, sys, re, json, csv, subprocess, datetime, glob
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,HERE)
import pfcommon as C
ORDERS=os.path.join(HERE,'orders')
BT=chr(96)   # backtick for Markdown code spans
RESTRICTED_TOKENS={'aopa','eaa','sporty','sportys'}

# ------------------------------------------------------------------ restricted marks (never printed; a mention sends the order to review)
MAKERS=['cessna','piper','beechcraft','beech','cirrus','mooney','grumman','diamond aircraft','robinson','bell helicopter','boeing','airbus',
        'embraer','bombardier','gulfstream','learjet','pilatus','daher','socata','vans aircraft','kitfox','cubcrafters','columbia aircraft',
        'lancair','glassair','maule','champion aircraft','american champion','north american aviation','lockheed','mcdonnell','hawker',
        'extra aircraft','tecnam','icon aircraft','flight design','pipistrel','quest aircraft','epic aircraft','eclipse aviation']
MODELS=[r'skyhawk',r'skylane',r'stationair',r'cutlass',r'\bc[- ]?1[257]2\b',r'\bc[- ]?1[58]2\b',r'\bc[- ]?206\b',r'\bc[- ]?210\b',r'citation',
        r'cherokee',r'warrior',r'\barcher\b',r'saratoga',r'seneca',r'\bseminole\b',r'comanche',r'\bpiper cub\b',r'\bj-?3 cub\b',r'super cub',
        r'\bpa-?\d\d',r'bonanza',r'\bbaron\b',r'sundowner',r'sierra',r'\bv[- ]?tail\b',r'\bsr-?2[02]\b',r'\bda-?[24]0\b',r'\bm-?20[a-z]?\b',r'\baa-?5',
        r'\bcheetah\b',r'\btiger\b',r'\ba-?36\b',r'\bg-?35\b',r'king air',r'\btbm\b',r'\br-?22\b',r'\br-?44\b',r'rv-\d+',r'\bcubs?\b']
ORGS=[r'aopa',r'\beaa\b',r'airventure',r"sporty'?s",r'faa seal',r'nbaa',r'women in aviation',r'civil air patrol']
AIRLINES=['delta','united airlines','american airlines','southwest airlines','southwest','jetblue','alaska airlines','spirit airlines','frontier airlines',
          'allegiant','hawaiian airlines','sun country','lufthansa','air canada','british airways','fedex','emirates','qatar airways']
LIVERY=[r'liver(y|ies)',r'paint scheme',r'colou?r scheme',r'\bairline']
MIL_ABBR={'AFB','NAS','AAF','ARB','MCAS','ANG','JRB'}   # military base abbreviations, not airport codes when a real code is present
LOGO=[r'\blogos?\b',r'\bemblem',r'\binsignia',r'\bcrest\b',r'\bseal\b',r'trademark']
FRONT=[r'left chest',r'chest print',r'front print',r'on the front',r'front side']

def _hits(note, pats, regex=False):
    u=note.lower(); out=[]
    for p in pats:
        rx=p if regex else r'(?<![a-z])'+re.escape(p)+r'(?![a-z])'
        for m in re.finditer(rx,u): out.append(note[m.start():m.end()])
    return sorted(set(out))

# ------------------------------------------------------------------ airport index
_AP=None
def airports():
    """US airports from cached OurAirports data: code -> list of rows (a 3-letter code can be ambiguous)."""
    global _AP
    if _AP is None:
        import faa_data as F
        rows=[r for r in csv.DictReader(open(F.ourairports('airports.csv'),encoding='utf8')) if r['iso_country']=='US']
        idx={}
        for r in rows:
            for k in ('ident','gps_code','local_code','icao_code'):
                c=(r[k] or '').upper()
                if c:
                    idx.setdefault(c,[])
                    if r not in idx[c]: idx[c].append(r)
        _AP=(rows,idx)
    return _AP

def airport_lookup(code):
    """-> (status, info) status: ok | unknown | ambiguous | closed | not-airport"""
    rows,idx=airports()
    code=code.upper()
    hits=idx.get(code,[])
    if not hits: return 'unknown',None
    live=[r for r in hits if r['type']!='closed']
    if not live: return 'closed',hits[0]
    ids={r['ident'] for r in live}
    if len(ids)>1:
        ex=[r for r in live if code in (r['ident'].upper(),r['gps_code'].upper())]
        if len({r['ident'] for r in ex})==1: live=ex
        else: return 'ambiguous',live
    r=live[0]
    if r['type'] in ('heliport','balloonport'): return 'not-airport',r
    return 'ok',r

def canon_code(r):
    return (r['gps_code'] or r['ident']).upper()

# ------------------------------------------------------------------ product / colour
def parse_product(s):
    u=(s or '').lower()
    if not u.strip(): return None
    if 'poster' in u or 'digital' in u: return 'poster'
    if 'hoodie' in u or 'sweatshirt' in u or 'pullover' in u: return 'hoodie'
    if re.search(r'\b(trucker|hat|cap)\b',u): return 'trucker'   # Your Plane trucker (Yupoong 6606), Navy; added Dec 23, 2026
    if 'tee' in u or 'shirt' in u: return 'tee'
    return '?'

# Current lineup colours (Gildan 5000 tee / Gildan 18500 hoodie): Navy and Sand only (Dec 15, 2026).
LINEUP_COLOURS=[
 (r'\bsand\b', 'sand'),
 (r'\bnavy\b', 'navy'),
]
# Removed from the offer on Dec 15, 2026 (were lineup colours earlier that day): orders naming them go to review offering Navy or Sand.
REMOVED_COLOUR=r'\bwhite\b|\bblack\b'
# Dropped blanks / their option names / their colours -> review (never produced).
DROPPED_BLANK=r'comfort\s*colou?rs?|\b1717\b|cotton\s*heritage|\bm-?2580\b|\bheavy\b|\bpremium\b'
DROPPED_COLOUR=r'\bkhaki\b|\bivory\b|\bcream\b|true\s*navy|navy\s*blazer|\bbone\b'
WRONG_BLANK={'tee': r'gildan\s*18500|\bhoodie\b', 'hoodie': r'gildan\s*5000'}

def dropped_blank(product, colour_s, product_s):
    """Return a reason string if the order names a dropped blank/colour, else None."""
    txt=((colour_s or '')+' '+(product_s or '')).lower()
    hits=[m.group(0) for m in re.finditer(DROPPED_BLANK,txt)]+[m.group(0) for m in re.finditer(DROPPED_COLOUR,(colour_s or '').lower())]
    hits+=[m.group(0)+' (no longer offered)' for m in re.finditer(REMOVED_COLOUR,(colour_s or '').lower())]
    if product in WRONG_BLANK:
        hits+=[m.group(0) for m in re.finditer(WRONG_BLANK[product],(colour_s or '').lower())]
    return ', '.join(sorted(set(h.strip() for h in hits))) if hits else None

def parse_colour(product,s):
    u=(s or '').lower().strip()
    if not u: return None, 'missing'
    found=[]
    for rx,k in LINEUP_COLOURS:
        if re.search(rx,u) and k not in found: found.append(k)
    if not found: return None,'unknown'
    if len(found)>1: return found,'ambiguous'
    return found[0],'ok'

# ------------------------------------------------------------------ note parsing
NWORD={'one':'1','two':'2','three':'3','four':'4','five':'5'}
PROF_NUM=r'\b(low|high)\s*-?\s*wing(?:ed)?\s*(?:profile\s*|style\s*|option\s*|#\s*|no\.?\s*|number\s*)?[-:#]?\s*([1-5]|one|two|three|four|five)\b(?![a-z0-9])'
# 2026-12-28: nine generic profiles. "Taildragger 1..3" (optional hyphen/space, case-insensitive); bare "Taildragger" goes to review.
TD_ANY=r'\btail\s*-?\s*draggers?\b'
TD_NUM=r'\btail\s*-?\s*draggers?\s*(?:profile\s*|style\s*|option\s*|#\s*|no\.?\s*|number\s*)?[-:#]?\s*([1-3]|one|two|three)\b(?![a-z0-9])'
BAD_NUM=r'\b(?:(?:low|high)\s*-?\s*wing|tail\s*-?\s*draggers?)\s*(?:profile\s*|style\s*|option\s*|#\s*|no\.?\s*|number\s*)?[-:#]?\s*(?:[06789]|[1-9][0-9]+)\b(?![a-z0-9])'
PROFILE_LIST='High-wing, Low-wing 1, Low-wing 2, Low-wing 3, Low-wing 4, Low-wing 5, Taildragger 1, Taildragger 2 or Taildragger 3'
def parse_note(note):
    raw=note or ''
    t=raw.replace('\u2013','-').replace('\u2014','-').replace('\u2212','-')
    t=re.sub(r'[“”"]',' ',t)
    res=dict(bad_nums=set(),n_cands=[],n_bad=[],wing_high=False,wing_low=False,low_nums=set(),high_nums=set(),td_nums=set(),td_any=False,
             airports=[],design_home=False,design_plane=False,design_poster=False)
    u=t
    if re.search(r'home\s*-?\s*field|homefield',u,re.I): res['design_home']=True
    if re.search(r'your\s*plane|tail\s*(number|no|#)|n-?number|registration',u,re.I): res['design_plane']=True
    if re.search(r'poster|wall\s*art',u,re.I): res['design_poster']=True
    for m in re.finditer(PROF_NUM,u,re.I):
        n=NWORD.get(m.group(2).lower(),m.group(2))
        (res['low_nums'] if m.group(1).lower()=='low' else res['high_nums']).add(n)
    for m in re.finditer(r'\b(low|high)\s*-?\s*wing(?:ed)?\b',u,re.I):
        if m.group(1).lower()=='low': res['wing_low']=True
        else: res['wing_high']=True
    for m in re.finditer(TD_NUM,u,re.I):
        res['td_nums'].add(NWORD.get(m.group(1).lower(),m.group(1)))
    if re.search(TD_ANY,u,re.I): res['td_any']=True
    # a profile number outside the offered range (e.g. "Low-wing 6", "Taildragger 4") is never guessed: review
    for m in re.finditer(BAD_NUM,u,re.I):
        res['bad_nums'].add(' '.join(m.group(0).split()))
    for m in re.finditer(r'\b(lw|hw)\s*-?\s*([1-5])\b',u,re.I):
        if m.group(1).lower()=='lw': res['wing_low']=True; res['low_nums'].add(m.group(2))
        else: res['wing_high']=True; res['high_nums'].add(m.group(2))
    work=re.sub(PROF_NUM,lambda m:m.group(1)+' wing ',u,flags=re.I)
    work=re.sub(r'\b(lw|hw)\s*-?\s*[1-5]\b',' ',work,flags=re.I)
    work=re.sub(TD_NUM,' ',work,flags=re.I)
    work=re.sub(TD_ANY,' ',work,flags=re.I)
    taken=[]
    # with leading N, allowing spaces/dashes between characters: N499GT, n 499 gt, N-499-GT
    for m in re.finditer(r'(?<![A-Za-z0-9])[Nn](?![A-Za-z])',work):
        i=m.end(); body=''
        # digits, allowing separators between characters (N 499, N-12-3)
        while True:
            j=i
            while j<len(work) and work[j] in ' .-': j+=1
            if j<len(work) and work[j].isdigit() and len(body)<6:
                if j>i and body=='' and j-i>3: break
                body+=work[j]; i=j+1
            else: break
        if not body: continue
        # optional 1-2 letter suffix, attached or separated, but not the start of a longer word ("N35BE low-wing" keeps BE)
        j=i
        while j<len(work) and work[j] in ' .-': j+=1
        k=j
        while k<len(work) and work[k].isalpha(): k+=1
        if k>j and (k-j)<=2 and not (k<len(work) and work[k].isdigit()):
            body+=work[j:k].upper(); i=k
        # anything alphanumeric still attached (e.g. N1A2, N0I234) belongs to the same token: keep it so validation rejects it
        k=i
        while k<len(work) and (work[k].isalnum() or (work[k] in '-.' and k+1<len(work) and work[k+1].isalnum() and body)):
            if work[k].isalnum(): body+=work[k].upper()
            k+=1
        i=k
        res['n_cands'].append('N'+body.upper()); taken.append((m.start(),i))
    # labelled tail number without N, or bare tokens containing letters (499GT) when a plane context exists
    plane_ctx=res['wing_low'] or res['wing_high'] or res['td_any'] or res['design_plane']
    for m in re.finditer(r'(?<![A-Za-z0-9-])([0-9][0-9A-Za-z]{0,5})(?![A-Za-z0-9])',work):
        if any(a<=m.start()<b for a,b in taken): continue
        tok=m.group(1).upper()
        ctx=work[max(0,m.start()-25):m.start()].lower()
        labelled=bool(re.search(r'(tail|n-?number|registration|reg\.?)\s*(number|no\.?|#)?\s*[:#-]?\s*$',ctx))
        if labelled or (plane_ctx and re.search(r'[A-Z]',tok)):
            res['n_cands'].append('N'+tok); taken.append(m.span())
    stop={'WING','HIGH','TAIL','HOME','NAVY','SIZE','BLUE','DARK','FONT','LOGO','BACK','YOUR','PLANE','GIFT','LEFT','WITH','PLEASE',
          'LOW','FIELD','SHIRT','HOODIE','POSTER','PRINT','COLOR','COLOUR','WHITE','BONE','IVORY','KHAKI','SMALL','LARGE','LIKE','MAKE',
          'WANT','SAME','THE','AND','FOR','TEE','ONE','TWO'}
    _,idx=airports()
    for m in re.finditer(r'(?<![A-Za-z0-9-])([A-Za-z0-9]{3,4})(?![A-Za-z0-9])',work):
        if any(a<=m.start()<b for a,b in taken): continue
        tok=m.group(1).upper()
        if tok in stop or tok.isdigit() or tok.lower() in RESTRICTED_TOKENS: continue
        before=work[max(0,m.start()-30):m.start()]
        labelled=bool(re.search(r'(home\s*-?\s*field|homefield|home\s*airport|home|airport|field|poster|code|ident(ifier)?)\s*(code|id)?\s*[:#=-]?\s*(is\s*)?$',before,re.I))
        home_labelled=bool(re.search(r'(home\s*-?\s*field|homefield|home\s*airport|home|based(\s*(at|in))?)\s*(code)?\s*[:#=-]?\s*(is\s*)?$',before,re.I))
        known=tok in idx
        codelike=m.group(1).isupper() or bool(re.search(r'\d',tok))
        if known or labelled or codelike:
            res['airports'].append(dict(tok=tok,labelled=labelled,home=home_labelled,known=known,upper=m.group(1).isupper()))
    return res

# ------------------------------------------------------------------ helpers
def slugify(s):
    s=re.sub(r'[^A-Za-z0-9_-]+','-',str(s).strip()).strip('-')
    return s[:60] or 'order'

def run(cmd):
    p=subprocess.run(cmd,cwd=HERE,capture_output=True,text=True)
    return p.returncode,(p.stdout or '')+(p.stderr or '')

def validate_n(n):
    import make_tail as MT
    try: return MT.validate_nnumber(n),None
    except ValueError as e: return None,str(e)

MSG_HEAD="Hi! Thanks so much for your order. "
def suggestion(kind,**k):
    if kind=='bad_n':
        why=(k.get('why') or '').strip()
        return MSG_HEAD+f"Before we make your proof, could you double-check the tail number? We read \"{k['given']}\""+(f", but {why[0].lower()+why[1:]}" if why else ".")+" US tail numbers are N followed by 1 to 5 characters: 1-5 digits, or digits followed by 1-2 letters (for example N172SP). The letters I and O are never used. Could you send the tail number exactly as it appears on your aircraft?"
    if kind=='no_n':
        return MSG_HEAD+"Could you send the tail number (N-number) you'd like on your shirt? It starts with N, for example N172SP."
    if kind=='multi_n':
        return MSG_HEAD+f"We found more than one tail number in your note ({', '.join(k['ns'])}). Which one should we print?"
    if kind=='wing_missing':
        return MSG_HEAD+"Which plane profile would you like? Please choose one of our nine generic side profiles (see the profile chart in the listing photos): "+PROFILE_LIST+"."
    if kind=='taildragger_unnumbered':
        return MSG_HEAD+"Which taildragger profile would you like? Please choose one of our generic taildragger side profiles (see the profile chart in the listing photos): Taildragger 1, Taildragger 2 or Taildragger 3, or any of the other profiles: "+PROFILE_LIST+"."
    if kind=='low_unnumbered':
        return MSG_HEAD+"Which low-wing profile would you like? Please choose one of our generic side profiles (see the profile chart in the listing photos): "+PROFILE_LIST+"."
    if kind=='retired_profile':
        return MSG_HEAD+f"We couldn't match the plane profile ({k['what']}) to one of our options. Please choose one of our nine generic side profiles (see the profile chart in the listing photos): "+PROFILE_LIST+"."
    if kind=='wing_conflict':
        return MSG_HEAD+f"Your note mentions {k['what']}. Could you confirm which single profile you'd like? Please choose one of our nine generic side profiles (see the profile chart in the listing photos): "+PROFILE_LIST+"."
    if kind=='high_numbered':
        return MSG_HEAD+"Which plane profile would you like? Please choose one of our nine generic side profiles (see the profile chart in the listing photos): "+PROFILE_LIST+"."
    if kind=='restricted':
        return MSG_HEAD+"Just so you know, our designs use generic plane side profiles, and we can't add manufacturer or model names, logos, emblems or airline liveries. Would you like to go ahead with a generic profile? If so, please tell us which one (see the profile chart in the listing photos): "+PROFILE_LIST+"."
    if kind=='unknown_airport':
        return MSG_HEAD+f"We couldn't find a US airport with the identifier \"{k['code']}\". Could you check the code and send the 3-letter FAA identifier or 4-letter ICAO code (for example FDK or KFDK), plus the airport name and city?"
    if kind=='no_diagram':
        return MSG_HEAD+f"Unfortunately {k['code']} ({k['name']}) doesn't have a published airport diagram in the current chart cycle, so we can't make this design for that airport. Would you like to choose a different airport, or cancel for a full refund?"
    if kind=='no_airport':
        return MSG_HEAD+"Which airport would you like? Please send the 3-letter FAA identifier or 4-letter ICAO code (for example FDK or KFDK), plus the airport name and city."
    if kind=='multi_airport':
        return MSG_HEAD+f"We found more than one airport in your note ({', '.join(k['codes'])}). Which one should we use?"
    if kind=='ambiguous_airport':
        return MSG_HEAD+f"The identifier \"{k['code']}\" matches more than one airport ({k['names']}). Could you confirm the airport name and city, or send its 4-letter code?"
    if kind=='closed_airport':
        return MSG_HEAD+f"The identifier \"{k['code']}\" belongs to an airport listed as closed ({k['name']}). Could you check the code and send the airport you meant?"
    if kind=='both_designs':
        return MSG_HEAD+"Your note seems to include both a tail number and an airport design. Could you confirm which design this item is for?"
    if kind=='colour':
        return MSG_HEAD+f"Could you confirm the garment colour for your order? We read \"{k['given']}\"."
    if kind=='front':
        return MSG_HEAD+"Every shirt and hoodie comes with the design printed on the back plus a small \"MIDCAP AVIATION\" print on the left chest. Did you want something different on the front? If so, please tell us what you had in mind."
    if kind=='no_chest':
        return MSG_HEAD+"Just to confirm: you would like the small \"MIDCAP AVIATION\" left-chest print left off, with only the back print? Please let us know."
    if kind=='dropped':
        opts='Navy or Sand'
        return MSG_HEAD+f"The garment option we read (\"{k['given']}\") is no longer offered. Our {k['item']} is available in {opts}. Which colour would you like?"
    if kind=='home_bad':
        return MSG_HEAD+f"We couldn't find a US airport with the home airport code \"{k['code']}\". Could you check it, or should we leave the HOME FIELD line off?"
    if kind=='poster_tail':
        return MSG_HEAD+"This listing is for an airport poster. Could you send the airport identifier (for example FDK or KFDK)? If you meant a tail-number shirt, please let us know."
    return MSG_HEAD+"Could you confirm the personalization details for your order: the design (tail number with a plane profile, or Home-field airport diagram), and the tail number or airport identifier?"

# ------------------------------------------------------------------ main
def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('json_file',nargs='?',help='JSON file with the Etsy order fields')
    ap.add_argument('--order-id'); ap.add_argument('--product',help='product type / listing title, e.g. "Your Plane tee", "Home-field hoodie", "poster"')
    ap.add_argument('--color','--colour',dest='color'); ap.add_argument('--size'); ap.add_argument('--note',help='buyer personalization note (free text)')
    ap.add_argument('--profile',help='plane profile chosen in the separate Etsy "Plane profile" field: "High-wing", "Low-wing 1".."Low-wing 5" (plain "Low-wing" = Low-wing 2) or "Taildragger 1".."Taildragger 3"')
    ap.add_argument('--quantity',default=None)
    ap.add_argument('--poster-sizes',default=None,help='poster sizes, e.g. "18x24,8x10" (default 18x24,12x18,11x14,8x10,24x36)')
    ap.add_argument('--out-root',default=ORDERS)
    a=ap.parse_args(argv)
    fields={}
    if a.json_file:
        try: fields=json.load(open(a.json_file,encoding='utf8'))
        except Exception as e: print(f'ERROR: cannot read JSON {a.json_file}: {e}',file=sys.stderr); return 2
        if not isinstance(fields,dict): print('ERROR: JSON must be an object of order fields',file=sys.stderr); return 2
    low={str(k).strip().lower().replace(' ','_').replace('-','_'):v for k,v in fields.items()}
    def pick(*names,cli=None):
        if cli not in (None,''): return str(cli)
        for n in names:
            if n in low and low[n] not in (None,''): return str(low[n])
        return ''
    order_id=pick('order_id','orderid','order','receipt_id','id',cli=a.order_id)
    product_s=pick('product','product_type','listing','item','title',cli=a.product)
    color_s=pick('color','colour','garment_color','garment_colour','style_color','style_colour','style','variation',cli=a.color)
    size_s=pick('size','garment_size',cli=a.size)
    note=pick('note','personalization','personalisation','buyer_note','notes','personalization_note',cli=a.note)
    profile_s=pick('profile','plane_profile','wing','wing_type',cli=a.profile)
    qty=pick('quantity','qty',cli=a.quantity)
    variations=low.get('variations')
    if isinstance(variations,dict):
        for k,v in variations.items():
            kl=k.lower()
            if not color_s and ('color' in kl or 'colour' in kl or 'style' in kl): color_s=str(v)
            if not size_s and 'size' in kl: size_s=str(v)
        if not note:
            for k,v in variations.items():
                if 'personali' in k.lower(): note=str(v)
    if not note and not product_s: print('ERROR: give an Etsy order JSON file or --note/--product',file=sys.stderr); return 2

    review=[]
    info=[]
    parsed={}
    product=parse_product(product_s)
    if product=='?': review.append((f'Product type "{product_s}" not recognised (expected tee, hoodie or poster).',suggestion('design_unclear')))
    full=(note+(' Profile: '+profile_s if profile_s else '')).strip()
    P=parse_note(full)

    hits=[]
    hits+=[('manufacturer name',h) for h in _hits(full,MAKERS)]
    hits+=[('model name',h) for h in _hits(full,MODELS,regex=True)]
    hits+=[('organisation mark',h) for h in _hits(full,ORGS,regex=True)]
    hits+=[('airline name',h) for h in _hits(full,AIRLINES)]
    hits+=[('livery request',h) for h in _hits(full,LIVERY,regex=True)]
    hits+=[('logo/emblem request',h) for h in _hits(full,LOGO,regex=True)]
    if hits:
        review.append(('The note mentions '+', '.join(f'{k} "{h}"' for k,h in hits)+'. These are never added to the art; Jeremy decides how to reply.',suggestion('restricted')))
        info.append('Restricted-mark check: FLAGGED ('+', '.join(sorted(set(h for _,h in hits)))+')')
    else: info.append('Restricted-mark check: none found (manufacturer/model names, logos, liveries, organisation marks)')
    if _hits(full,FRONT,regex=True) and product in ('tee','hoodie'):
        # The left-chest MIDCAP AVIATION print is standard now; a request to put the design / something else on the front or chest goes to review.
        review.append(('The note asks about a front/chest print. The left-chest MIDCAP AVIATION print is included by default; check whether the buyer wants something else on the front.',suggestion('front')))
    if product in ('tee','hoodie') and re.search(r"\b(no|without|skip|remove|omit)\b[^.]{0,30}(chest|front|midcap)", full, re.I):
        review.append(('The note seems to ask for the left-chest print to be left off.',suggestion('no_chest')))
    if product in ('tee','hoodie'):
        db=dropped_blank(product,color_s,product_s)
        if db:
            item='tee (Gildan 5000)' if product=='tee' else 'hoodie (Gildan 18500)'
            review.append((f'The order names a dropped blank or colour ({db}). Personalized apparel is now only the Gildan 5000 tee and the Gildan 18500 hoodie, in Navy or Sand only.',
                           suggestion('dropped',given=(color_s or product_s),item=item)))

    n_ok=[]; n_bad=[]
    for cand in P['n_cands']:
        v,err=validate_n(cand)
        if v: n_ok.append(v)
        else: n_bad.append((cand,err))
    n_ok=list(dict.fromkeys(n_ok)); 

    airc=[]
    for c in P['airports']:
        if c['tok'] in [x['tok'] for x in airc]: continue
        if any(c['tok']==n[1:] for n in n_ok+[b for b,_ in n_bad]): continue
        airc.append(c)
    airc=[c for c in airc if c['known'] or c['labelled'] or c['upper'] or re.search(r'\d',c['tok'])]
    # 'Moody AFB KVAD' -> KVAD: drop military base abbreviations when another token is a real US airport code.
    if any(c['tok'] in MIL_ABBR for c in airc) and any(c['tok'] not in MIL_ABBR and airport_lookup(c['tok'])[0]=='ok' for c in airc):
        dropped=[c['tok'] for c in airc if c['tok'] in MIL_ABBR]
        airc=[c for c in airc if c['tok'] not in MIL_ABBR]
        info.append('Ignored military base abbreviation(s) '+', '.join(dropped)+' (not airport codes; a valid airport code is in the note)')

    design=None
    if product=='poster' or (product is None and P['design_poster']): design='poster'
    elif n_ok or n_bad or P['design_plane'] or P['wing_high'] or P['wing_low'] or P['td_any']: design='tail'
    elif P['design_home']: design='homefield'
    elif airc: design='homefield'
    if design is None and re.search(r'home\s*-?\s*field',product_s or '',re.I) and not note.strip():
        # Home Field listings: the personalization box is optional; left blank, the back shows KFDK.
        design='homefield'; airc=[dict(tok='KFDK',labelled=True,home=False,known=True,upper=True)]
        info.append('Blank Home Field note -> KFDK (listing default: leave the box blank for KFDK)')
    if design is None: review.append(('Could not tell which design the note is for (no tail number, wing type or airport found).',suggestion('design_unclear')))
    if design=='poster' and (n_ok or n_bad) and not airc:
        review.append(('Poster order but the note looks like a tail number, not an airport.',suggestion('poster_tail')))
    parsed['design']=design

    colour=None
    if product=='trucker':
        if design!='tail': review.append(('The trucker hat is only offered with the Your Plane (tail number) design.',suggestion('design_unclear')))
        if color_s.strip() and 'navy' not in color_s.lower():
            review.append((f'Trucker colour "{color_s}" is not offered: the Your Plane trucker is Navy only.',suggestion('colour',given=color_s)))
        else: colour='navy'; info.append('Trucker hat: Navy (Yupoong 6606), front embroidery only')
    elif product in ('tee','hoodie'):
        colour,st=parse_colour(product,color_s)
        if dropped_blank(product,color_s,product_s):
            colour=None   # dropped blank/colour: already sent to review above
        elif st!='ok':
            review.append((f'Garment colour "{color_s}" is {st} for a {product}.',suggestion('colour',given=color_s or '(blank)')))
            colour=None
        else:
            _,(gfill,_,gname,blank)=C.garment_for(product,colour)
            info.append(f'Garment colour "{color_s}" -> {colour} ({gname}, {blank})')
    elif product is None and design in ('tail','homefield'):
        review.append(('Product type (tee/hoodie/poster) not given.',suggestion('design_unclear')))

    cmd=None
    folder_key=order_id or None
    if design=='tail':
        if len(n_ok)>1: review.append((f'More than one valid tail number found: {", ".join(n_ok)}.',suggestion('multi_n',ns=n_ok)))
        elif not n_ok and n_bad:
            why=n_bad[0][1]
            why=why.split(': ',1)[1] if ': ' in why else why
            review.append((f'Tail number "{n_bad[0][0]}" is not valid: {n_bad[0][1]}',suggestion('bad_n',given=n_bad[0][0],why=why)))
        elif not n_ok: review.append(('No tail number found in the note.',suggestion('no_n')))
        elif n_bad: review.append((f'Also found text that looks like an invalid tail number: {", ".join(b for b,_ in n_bad)}.',suggestion('multi_n',ns=n_ok+[b for b,_ in n_bad])))
        n=n_ok[0] if len(n_ok)==1 else None
        if n: info.append(f'Tail number {n}: shape OK (FAA rules; the registry is not checked, the number is printed as given)'); parsed['n_number']=n
        prof=None
        # 2026-12-28: nine generic profiles, chosen in the separate "Plane profile" field (or named in the note):
        #   High-wing -> high-wing-nasa            Low-wing 3 -> low-wing-3        Taildragger 1 -> taildragger-1
        #   Low-wing 1 -> low-wing-1               Low-wing 4 -> low-wing-4        Taildragger 2 -> taildragger-2
        #   Low-wing 2 -> low-wing-nasa            Low-wing 5 -> low-wing-5        Taildragger 3 -> taildragger-3
        #   plain Low-wing -> low-wing-nasa (Low-wing 2)      bare Taildragger (no number) -> review
        # Numbered Low-wing 1..5 are no longer retired.
        chosen=[]   # (canonical id, buyer label)
        if P['high_nums']:
            review.append(('Note names a numbered high-wing profile ('+', '.join('High-wing '+x for x in sorted(P['high_nums']))+'), which is not one of the nine profiles.',
                           suggestion('retired_profile',what=', '.join('High-wing '+x for x in sorted(P['high_nums'])))))
        elif P['wing_high']:
            chosen.append(('high-wing-nasa','High-wing'))
        for x in sorted(P['low_nums']):
            chosen.append(('low-wing-nasa' if x=='2' else f'low-wing-{x}', f'Low-wing {x}'))
        if P['wing_low'] and not P['low_nums']:
            chosen.append(('low-wing-nasa','Low-wing'))
        for x in sorted(P['td_nums']):
            chosen.append((f'taildragger-{x}', f'Taildragger {x}'))
        if P['bad_nums']:
            review.append(('Note names a plane profile number that is not offered ('+', '.join(sorted(P['bad_nums']))+').',
                           suggestion('retired_profile',what=', '.join(sorted(P['bad_nums'])))))
        if P['td_any'] and not P['td_nums']:
            review.append(('Note says "Taildragger" without a profile number (Taildragger 1, 2 or 3).',suggestion('taildragger_unnumbered')))
        ids=list(dict.fromkeys(c[0] for c in chosen))
        if len(ids)>1:
            review.append(('Note mentions more than one plane profile: '+', '.join(dict.fromkeys(c[1] for c in chosen))+'.',
                           suggestion('wing_conflict',what=', '.join(dict.fromkeys(c[1] for c in chosen)))))
        elif len(ids)==1 and not P['high_nums'] and not P['bad_nums']:
            prof=ids[0]
        elif not chosen and not P['high_nums'] and not P['bad_nums'] and not (P['td_any'] and not P['td_nums']):
            review.append(('No wing type / plane profile found.',suggestion('wing_missing')))
        if prof:
            import sys as _sys
            _sys.path.insert(0,os.path.join(HERE,'templates','aviation'))
            import planes3 as _p3
            info.append(f'Profile: {prof} ({_p3.LABELS[prof]}, generic profile, no make/model)'); parsed['profile']=prof
        home=None
        # On a tail-number order an unlabelled airport code is the optional HOME FIELD (listing single-box format: 'N172SP, Low-wing, KFDK'),
        # unless the note calls it a Home-field design or a poster.
        implicit = not P['design_home'] and not P['design_poster'] and product != 'poster'
        homes=[c for c in airc if c['home'] or (implicit and c['known'])]
        others=[c for c in airc if c not in homes]
        if len(homes)>1: review.append(('More than one home airport code found.',suggestion('multi_airport',codes=[c['tok'] for c in homes])))
        elif len(homes)==1:
            st,r=airport_lookup(homes[0]['tok'])
            if st=='ok': home=canon_code(r); info.append(f'Home field {homes[0]["tok"]} -> {home} ({r["name"]}, {r["municipality"]})'); parsed['home']=home
            else: review.append((f'Home airport "{homes[0]["tok"]}" is {st}.',suggestion('home_bad',code=homes[0]['tok'])))
        if others:
            review.append((f'Note also mentions airport code(s) {", ".join(c["tok"] for c in others)} without saying they are the home field.',suggestion('both_designs')))
        if product=='trucker' and not home and not any('home airport' in r.lower() for r,_ in review):
            review.append(('No home airport code found: the trucker badge needs one (printed as BASED <code>).',suggestion('no_airport')))
        if not review and n and prof and product=='trucker' and home and colour=='navy':
            folder=os.path.join(a.out_root,slugify(folder_key or f'{n}-trucker-{home}'))
            cmd=['python3','templates/make_plane_files.py',n,'--profile',prof,'--home',home,'--out',folder]
        if not review and n and prof and product in ('tee','hoodie') and colour:
            folder=os.path.join(a.out_root,slugify(folder_key or f'{n}-{product}-{colour}'))
            cmd=['python3','make_tail.py',n,prof,colour,'--product',product,'--out',folder,'--proof']+(['--home',home] if home else [])
    elif design in ('homefield','poster'):
        cands=airc; code=None
        if len(cands)>1:
            lab=[c for c in cands if c['labelled']]
            if len(lab)==1: cands=lab
        if not cands: review.append(('No airport identifier found in the note.',suggestion('no_airport')))
        elif len(cands)>1: review.append((f'More than one airport identifier found: {", ".join(c["tok"] for c in cands)}.',suggestion('multi_airport',codes=[c['tok'] for c in cands])))
        else:
            code=cands[0]['tok']; st,r=airport_lookup(code)
            if st=='unknown': review.append((f'Airport identifier "{code}" is not in the US airport list.',suggestion('unknown_airport',code=code)))
            elif st=='ambiguous': review.append((f'Airport identifier "{code}" matches several airports.',suggestion('ambiguous_airport',code=code,names='; '.join(x['name'] for x in r))))
            elif st=='closed': review.append((f'Airport "{code}" is listed as closed.',suggestion('closed_airport',code=code,name=r['name'])))
            elif st=='not-airport': review.append((f'"{code}" is a {r["type"].replace("_"," ")}, not an airport.',suggestion('unknown_airport',code=code)))
            else:
                cc=canon_code(r); parsed['airport']=cc; parsed['airport_input']=code
                info.append(f'Airport {code} -> {cc}: {r["name"]}, {r["municipality"]}, {r["iso_region"]} (OurAirports US list)')
                code=cc
        if (n_ok or n_bad) and design=='homefield':
            review.append(('Note contains a tail number as well as a Home-field design.',suggestion('both_designs')))
        if (P['wing_high'] or P['wing_low'] or P['td_any']) and design=='homefield':
            review.append(('Note mentions a wing type as well as a Home-field design.',suggestion('both_designs')))
        if not review and code:
            if design=='homefield' and product in ('tee','hoodie') and colour:
                folder=os.path.join(a.out_root,slugify(folder_key or f'{code}-{product}-{colour}'))
                cmd=['python3','make_homefield.py',code,colour,'--product',product,'--out',folder,'--proof']
            elif design=='poster':
                folder=os.path.join(a.out_root,slugify(folder_key or f'{code}-poster'))
                cmd=['python3','make_poster.py',code,'--out',folder]+(['--size',a.poster_sizes] if a.poster_sizes else [])

    if folder_key: slug=slugify(folder_key)
    else: slug=slugify('-'.join(x for x in [parsed.get('n_number') or parsed.get('airport') or 'review', product or '', colour or ''] if x))
    folder=os.path.join(a.out_root,slug); os.makedirs(folder,exist_ok=True)
    before=set(p for p in glob.glob(os.path.join(folder,'**','*'),recursive=True) if os.path.isfile(p))
    gen_ok=False
    if cmd and not review:
        rc,out=run(cmd)
        if rc==0:
            gen_ok=True
            if design in ('homefield','poster'): info.append('FAA airport diagram: found in the current d-TPP cycle (source URL and cycle in the SOURCE file)')
        else:
            msg=(out.strip().splitlines()[-1] if out.strip() else f'exit {rc}')
            msg=re.sub(r'^ERROR:\s*','',msg)
            if rc==3:
                r=airport_lookup(parsed.get('airport',''))[1] or {}
                review.append((f'No FAA airport diagram for {parsed.get("airport")} in the current cycle. {msg}',suggestion('no_diagram',code=parsed.get('airport'),name=r.get('name',''))))
            elif rc==4: review.append((f'Could not reach the FAA/OurAirports servers: {msg}. Retry later.',None))
            else: review.append((f'Generator failed (exit {rc}): {msg}',None))
    files=sorted(p for p in glob.glob(os.path.join(folder,'**','*'),recursive=True) if os.path.isfile(p) and os.path.basename(p)!='ORDER.md')
    new_files=[p for p in files if p not in before]
    proofs=[p for p in files if p.endswith('_proof.png')]

    now=datetime.datetime.now(datetime.timezone.utc).astimezone(__import__('zoneinfo').ZoneInfo('America/New_York')).strftime('%Y-%m-%d %H:%M')
    c=lambda s: BT+s+BT
    L=[f'# Order {order_id or slug}','',f'Processed {now} ET by print-files/process_order.py. **Nothing has been uploaded, listed or sent.**','',
       '**Status: ' + ('NEEDS REVIEW' if review else ("PROOF READY - waiting for Jeremy's approval" if gen_ok else 'NOT GENERATED')) + '**','',
       '## Etsy order fields (as received)','',
       f'- Order ID: {order_id or "(none given)"}',f'- Product: {product_s or "(not given)"} -> {product or "?"}',
       f'- Colour / style: {color_s or "(not given)"}'+(f' -> {colour}' if colour else ''),f'- Size: {size_s or "(not given)"}'+(f' / Quantity: {qty}' if qty else ''),
       f'- Personalization note: "{note}"']+([f'- Profile option: "{profile_s}"'] if profile_s else [])+[
       '','## Parsed','',f'- Design: {design or "(unclear)"}']
    for k,lab in (('n_number','Tail number'),('profile','Profile'),('home','Home field'),('airport_input','Airport (as typed)'),('airport','Airport (canonical)')):
        if k in parsed: L.append(f'- {lab}: {parsed[k]}')
    L+=['','## Validation','']+[f'- {x}' for x in info]
    if cmd: L+=['',f'Generator: {c(" ".join(cmd))}']
    if review:
        L+=['','## NEEDS-REVIEW','']+[f'- {r}' for r,_ in review]
        msgs=[]
        for _,m in review:
            if m and m not in msgs: msgs.append(m)
        if msgs:
            L+=['','### Suggested buyer message (draft for Jeremy to approve - NOT sent)','']
            for m in msgs: L+=['> '+m,'']
        if before: L+=['Note: files from an earlier run are still in this folder; do not use them until the review is resolved.','']
    else:
        L+=['','## Files','']+[f'- {c(os.path.relpath(p,folder))}'+(' (new)' if p in new_files else '') for p in files]
        if proofs: L+=['',f'Proof for Jeremy: {", ".join(c(os.path.relpath(p,folder)) for p in proofs)}']
        L+=['','## Approval and upload checklist','',
            '- [ ] Jeremy reviews the proof (spelling of the tail number / airport, profile, colours, "NOT FOR NAVIGATION" on airport art).',
            '- [ ] Jeremy approves the proof (and, where the listing promises a buyer proof, the buyer approves it after Jeremy sends it).']
        if product=='trucker':
            L+=['- [ ] Trucker: upload the '+BT+'*_trucker-embroidery.png'+BT+' file (1770 x 600 px, 5.9 x 2 in, front embroidery only) as the FRONT embroidery file for the Navy Yupoong 6606. No back print, chest print or sleeve flag.',
                '- [ ] Check the embroidery file with '+BT+'check_embroidery.py'+BT+' and check the thread colours on the Printful embroidery preview.',
                '- [ ] Leave the Printful order as a draft until Jeremy confirms.']
        elif design=='poster':
            L+=['- [ ] After approval only: upload the ZIP to the Etsy order (Shop Manager > Orders > Complete order > Upload file; max 5 files, 20 MB each).']
        else:
            L+=['- [ ] Placement 1, BACK: upload the '+BT+'*-back_*.png'+BT+' print file to Printful as the BACK print for the blank and colour above.',
                '- [ ] Check the back file is 3600 x 4800 px, transparent PNG, 300 DPI, and the garment colour matches the order (Navy: ivory/khaki ink; Sand: True Navy + Signal Orange ink).',
                '- [ ] Confirm the blank\'s back print area on Printful\'s File guidelines tab (12 x 16 in comes from secondary sources).',
                '- [ ] BACK position: centre the file horizontally and set the TOP EDGE OF THE FILE 3.0 in below the collar seam. The file has no transparent padding above the art, so the top of the art then sits 3.0 in below the collar.',
                '- [ ] Placement 2, LEFT CHEST (front print): upload the '+BT+'*-left-chest_midcap-aviation_line-bold_*.png'+BT+' file (one-line bold MIDCAP AVIATION mark, '
                      +('*dark-garment* = Khaki ink for Navy' if colour=='navy' else '*light-garment* = True Navy ink for Sand' if colour=='sand' else 'dark-garment = Khaki ink for Navy, light-garment = True Navy ink for Sand')
                      +') as the FRONT print.',
                '- [ ] Check the left-chest file is 1339 x 96 px (4.46 x 0.32 in at 300 DPI; the mark is designed 4.5 in wide including its stroke), transparent PNG, cropped to the mark (no padding).',
                '- [ ] LEFT CHEST position: on the wearer\'s left chest (viewer\'s right on the front view), centre the mark horizontally on that side of the chest (about 4 in from the centre front), and set the TOP EDGE OF THE FILE 3.75 in below the collar seam. The file is cropped to the mark, so the top of the mark then sits 3.75 in below the collar; the mark is about 0.32 in tall, so it ends about 4.07 in below the collar.',
                '- [ ] Printful offsets: in the Design Maker and in the API position object (top / left, relative to the print area), offsets are measured from the edge of the print area, not from the collar, and they position the file box. The distance from the collar seam to the top of Printful\'s front/back print area is not published in the sources checked, so set the position visually against the collar seam on the mockup (or measure it on a test mockup) rather than typing a collar offset.',
              *([
                    '- [ ] Placement 3, RIGHT SLEEVE: upload the '+BT+'*-right-sleeve_us-flag-subdued_*.png'+BT+' file (subdued one-colour US flag, '
                          +('dark-garment = Khaki ink for Navy' if colour=='navy' else 'sand-garment = True Navy ink for Sand' if colour=='sand' else 'dark-garment = Khaki ink for Navy, sand-garment = True Navy ink for Sand')
                          +'; 900 x 474 px, 3.00 x 1.58 in, 300 DPI, transparent PNG) as the RIGHT SLEEVE print (the wearer\'s right sleeve; canton on the right of the flag, as on the approved listing 01 mockups).',
                    '- [ ] RIGHT SLEEVE position: centre the flag on the outer upper right sleeve, as on the approved Printful mockups (ads/printful-mockups). Printful\'s sleeve print area and its offset from the sleeve seam were not confirmed; check on the sleeve mockup.',
                    '- [ ] Check the Printful mockup against the proof: back art top 3.0 in below the collar, chest mark top 3.75 in below the collar on the wearer\'s left, subdued flag on the wearer\'s right sleeve.',
                ] if product=='tee' else [
                '- [ ] Sleeves: this is a HOODIE. Hoodies get NO sleeve flag, so do not upload any sleeve print.',
                '- [ ] Check the Printful mockup against the proof: back art top 3.0 in below the collar, chest mark top 3.75 in below the collar on the wearer\'s left. No sleeve flag on a hoodie.',
                ] if product=='hoodie' else [
                '- [ ] Sleeves: product type unclear; confirm tee or hoodie before uploading any sleeve print (hoodies get no sleeve flag).',
                ]),
                '- [ ] Leave the Printful order as a draft until Jeremy confirms.']
        L+=['','Nothing is uploaded to Printful or Etsy, listed, or messaged to a buyer without Jeremy\'s explicit approval.']
    open(os.path.join(folder,'ORDER.md'),'w').write('\n'.join(L)+'\n')
    print(os.path.join(folder,'ORDER.md'))
    for p in proofs: print(p)
    print('STATUS:', 'NEEDS REVIEW' if review else ('PROOF READY' if gen_ok else 'NOT GENERATED'))
    for r,_ in review: print('REVIEW:',r)
    return 3 if review else (0 if gen_ok else 3)

if __name__=='__main__': sys.exit(main())
