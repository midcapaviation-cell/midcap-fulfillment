#!/usr/bin/env python3
"""Personalised "Your plane" print files from an N-number + a generic profile ID.

Outputs (in --out, default ./out/<N-NUMBER>/):
  tee DTG   : <N>_tee_back_<ink>.png (3600x4800, 12x16 in), <N>_tee_front-chest_<ink>.png (3600x4800)
  dad hat   : <N>_dad-hat-embroidery.png (1650x600, 5.5x2 in, thread colours only)
  trucker   : <N>_trucker-embroidery.png (1770x600, 5.9x2 in) - only when --home is given
All PNGs are transparent, sRGB, 300 DPI. See ../SPECS.md.
Profiles (generic IDs only, no make/model anywhere), nine since 2026-12-28:
  high-wing-nasa (High-wing), low-wing-1 (Low-wing 1), low-wing-nasa (Low-wing 2), low-wing-3 (Low-wing 3),
  low-wing-4 (Low-wing 4), low-wing-5 (Low-wing 5), taildragger-1, taildragger-2, taildragger-3.
Buyer labels are accepted too (case-insensitive, hyphen or space): "High-wing", "Low-wing 1".."Low-wing 5", "Taildragger 1".."Taildragger 3".
Legacy wing-type aliases still work: high = high-wing-nasa, low = Low-wing = low-wing-nasa (Low-wing 2).
Retired: high-wing-1 (exit code 2).
Examples:
  python3 make_plane_files.py N172SP --profile high-wing-nasa
  python3 make_plane_files.py N8137J --profile low-wing-nasa --home KOSH --garment dark
  python3 make_plane_files.py N172SP high            # old positional form
"""
import argparse, os, re, sys
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(HERE,'aviation'))

# FAA N-number rules (14 CFR 47.15 / FAA registry): "N" + 1-5 characters.
#   1-5 digits | 1-4 digits + 1 letter | 1-3 digits + 2 letters ; first character is a digit 1-9; letters I and O are never used.
NNUM_RE=re.compile(r'^N([1-9][0-9]{0,4}|[1-9][0-9]{0,3}[A-HJ-NP-Z]|[1-9][0-9]{0,2}[A-HJ-NP-Z]{2})$')
def validate_nnumber(raw):
    n=raw.strip().upper().replace(' ','')
    if not n.startswith('N'):
        raise ValueError(f'"{raw}" does not start with N. US registrations are N + 1-5 characters, e.g. N172SP.')
    body=n[1:]
    if not body: raise ValueError('N-number is empty. Expected N + 1-5 characters, e.g. N172SP or N8137J.')
    if len(body)>5: raise ValueError(f'"{n}" is too long: an N-number is N plus at most 5 characters (got {len(body)}).')
    if not body.isalnum() or not body.isascii(): raise ValueError(f'"{n}" contains characters other than letters and digits.')
    if body[0]=='0': raise ValueError(f'"{n}": the first character after N cannot be 0.')
    if not body[0].isdigit(): raise ValueError(f'"{n}": the first character after N must be a digit 1-9.')
    if re.search(r'[IO]',body): raise ValueError(f'"{n}": letters I and O are not used in N-numbers (too easily confused with 1 and 0).')
    if not NNUM_RE.match(n): raise ValueError(f'"{n}" is not a valid N-number shape: use 1-5 digits, or 1-4 digits + 1 letter, or 1-3 digits + 2 letters (letters last).')
    return n
def validate_home(raw):
    h=raw.strip().upper()
    if not re.fullmatch(r'[A-Z0-9]{3,4}',h): raise ValueError(f'home airport "{raw}" must be a 3-4 character identifier such as KOSH, KLVK or 1C5.')
    return h

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    import planes3
    ap.add_argument('n_number'); ap.add_argument('wing',nargs='?',metavar='high|low',help='legacy alias or buyer label for --profile (high = high-wing-nasa, low = low-wing-nasa)')
    ap.add_argument('--profile',metavar='ID',help='profile ID: '+', '.join(planes3.PROFILE_IDS))
    ap.add_argument('--home',help='home airport identifier (adds HOME FIELD to the tee sheet and the trucker badge)')
    ap.add_argument('--garment',choices=['light','dark','both'],default='both',help='light = navy ink for light/khaki garments, dark = ivory ink for dark garments')
    ap.add_argument('--out',default=os.path.normpath(os.path.join(HERE,'..','personalized')))
    a=ap.parse_args(argv)
    try:
        n=validate_nnumber(a.n_number); home=validate_home(a.home) if a.home else None
        if a.profile and a.wing and planes3.resolve(a.profile)!=planes3.resolve(a.wing):
            raise ValueError(f'--profile {a.profile} and positional "{a.wing}" disagree; give only one.')
        sel=a.profile or a.wing
        if not sel: raise ValueError('no profile given: use --profile ID ('+', '.join(planes3.PROFILE_IDS)+') or the legacy high|low.')
        a.wing=planes3.resolve(sel)
    except ValueError as e:
        print('ERROR:',e,file=sys.stderr); return 2
    from lib import NAVY,KHAKI,IVORY,ORANGE
    import art_c3 as A3, embroidery_art as E
    from export import export
    TN,WH,OR='#333366','#FFFFFF','#E25C27'
    out=os.path.join(a.out,n); os.makedirs(out,exist_ok=True)
    made=[]
    inks={'light':(NAVY,'#6F6847'),'dark':(IVORY,KHAKI)}
    for g in (['light','dark'] if a.garment=='both' else [a.garment]):
        ink,sub=inks[g]; tag=f'{g}-garment'
        back=A3.back(ink=ink,acc=ORANGE,sub=sub,kind=a.wing,nnum=n,field=home)
        p=os.path.join(out,f'{n}_tee_back_{tag}.png'); export(back,12,16,p,0.5,0.4); made.append(p)
        chest=A3.chest(ink=ink,acc=ORANGE,sub=sub,kind=a.wing,nnum=n)
        p=os.path.join(out,f'{n}_tee_front-chest_{tag}.png'); export(chest,12,16,p,6+3.9-3.4/2,1.25); made.append(p)
    # hat embroidery: centre on ink box (probe on an oversize canvas)
    from PIL import Image
    def hat(art,cw,ch,p):
        PW,PH=cw+4,ch+4; tmp=p+'.probe.png'
        export(art,PW,PH,tmp,PW/2,PH/2)
        bb=Image.open(tmp).getchannel('A').point(lambda v:255 if v>8 else 0).getbbox(); os.unlink(tmp)
        dx=(PW*300/2-(bb[0]+bb[2])/2)/300; dy=(PH*300/2-(bb[1]+bb[3])/2)/300
        export(art,cw,ch,p,cw/2+dx,ch/2+dy)
        w=(bb[2]-bb[0])/300
        if w>cw-0.1: raise SystemExit(f'ERROR: embroidery art {w:.2f} in wide exceeds the {cw} in area')
    art,tw=E.c3_dad(a.wing,TN,OR,nnum=n)
    p=os.path.join(out,f'{n}_dad-hat-embroidery.png'); hat(art,5.5,2.0,p); made.append(p)
    if home:
        art,clear=E.c3_trucker(a.wing,WH,WH,OR,nnum=n,home=home)
        if clear<0.12: print(f'WARNING: trucker badge text is tight (clearance {clear:.2f} in)',file=sys.stderr)
        p=os.path.join(out,f'{n}_trucker-embroidery.png'); hat(art,5.9,2.0,p); made.append(p)
    for p in made: print(p)
    return 0
if __name__=='__main__': sys.exit(main())
