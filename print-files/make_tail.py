#!/usr/bin/env python3
"""'Your Plane' tee/hoodie print files from an N-number: back print (12x16 in, 3600x4800 px @300 DPI) + left-chest MIDCAP AVIATION front print.

  python3 make_tail.py N499GT low-wing-nasa navy --proof                  # Gildan 5000 tee (default product)
  python3 make_tail.py N8137J low navy --home KLVK --out /tmp/x --proof
  python3 make_tail.py N499GT low-wing-nasa navy --product hoodie --proof # Gildan 18500 hoodie

Lineup (Dec 15, 2026, Jeremy): personalized apparel is ONLY the Gildan 5000 tee and the Gildan 18500 hoodie.
Colours for both: navy | sand only (Dec 15, 2026: White and Black are no longer offered and are rejected, exit 2).
Navy gets ivory/khaki ink; Sand gets the Sand ink treatment (True Navy + Signal Orange, brand colours only).
Comfort Colors 1717 (navy/khaki/ivory) and Cotton Heritage M2580 (navy-blazer/bone) are no longer offered: those colours are rejected (exit 2).
Every garment gets a back print plus a one-line bold "MIDCAP AVIATION" left-chest front print (ads/front-mark-v2 line-bold mark, about 4.5 in wide, see left_chest.py).

Args: N-number | wing profile (one of the nine generic IDs: high-wing-nasa, low-wing-1, low-wing-nasa, low-wing-3, low-wing-4,
low-wing-5, taildragger-1, taildragger-2, taildragger-3; legacy aliases high|low and buyer labels such as "Low-wing 3" also work) | garment colour.
Since Dec 28, 2026 the numbered profiles low-wing-1/3/4/5 and the three taildraggers are offered again; only high-wing-1 stays retired (exit 2).
--product tee (default) | hoodie. Outputs: <N>_<product>-back_<profile>_<colour>.png/.svg,
<N>_<product>-left-chest_midcap-aviation_PLACEHOLDER_<ink>-ink.png/.svg, and with --proof <N>_<product>-back_<profile>_<colour>_proof.png (front + back views).
Exit codes: 0 ok, 2 invalid input (N-number, wing, garment, product or home airport).
Validation = FAA N-number *shape* only (it does not look the number up in the registry). See validate_nnumber().
"""
import argparse, os, re, sys
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,HERE)
import pfcommon as C
import left_chest as LC
import sleeve_flag as SF

# FAA rules for a US registration mark: "N" + 1-5 characters. The first character after N is a digit 1-9 (no leading zero);
# letters I and O are never used; letters only at the end, at most 2 of them; shapes: 1-5 digits | 1-4 digits + 1 letter | 1-3 digits + 2 letters.
NNUM_RE=re.compile(r'^N([1-9][0-9]{0,4}|[1-9][0-9]{0,3}[A-HJ-NP-Z]|[1-9][0-9]{0,2}[A-HJ-NP-Z]{2})$')
def validate_nnumber(raw):
    """Return the normalised N-number or raise ValueError with a plain-English reason."""
    n=re.sub(r'[\s-]','',str(raw)).upper()
    if not n.startswith('N'): raise ValueError(f'"{raw}" must start with N (US registrations are N + 1-5 characters, e.g. N172SP).')
    b=n[1:]
    if not b: raise ValueError('nothing after the N: expected 1-5 characters, e.g. N12345.')
    if len(b)>5: raise ValueError(f'"{n}" is too long: N plus at most 5 characters (got {len(b)}).')
    if not (b.isascii() and b.isalnum()): raise ValueError(f'"{n}" may contain only letters and digits.')
    if b[0]=='0': raise ValueError(f'"{n}": the first character after N cannot be 0.')
    if not b[0].isdigit(): raise ValueError(f'"{n}": the first character after N must be a digit 1-9.')
    if re.search('[IO]',b): raise ValueError(f'"{n}": the letters I and O are never used (confusable with 1 and 0).')
    if not NNUM_RE.match(n): raise ValueError(f'"{n}" has the wrong shape: allowed are 1-5 digits, or 1-4 digits + 1 letter, or 1-3 digits + 2 letters (letters only at the end, at most 2).')
    return n

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('n_number'); ap.add_argument('wing',help='profile ID (high-wing-nasa, low-wing-1, low-wing-nasa, low-wing-3..5, taildragger-1..3), legacy alias high|low, or buyer label; retired high-wing-1 is rejected'); ap.add_argument('garment',nargs='?',default='navy')
    ap.add_argument('--home',help='optional home airport identifier shown in the data block (e.g. KFDK)')
    ap.add_argument('--out',default=os.path.join(HERE,'output'),help='output folder (default ./output)')
    ap.add_argument('--proof',action='store_true',help='also write a proof image (front + back views + caption strip)')
    ap.add_argument('--product',choices=['tee','hoodie'],default='tee',help='tee = Gildan 5000 (default), hoodie = Gildan 18500; both use the 12x16 in back area')
    a=ap.parse_args(argv)
    try:
        n=validate_nnumber(a.n_number)
        gk,(gfill,ink_mode,gname,blank)=C.garment_for(a.product,a.garment)
        import planes3; a.wing=planes3.resolve(a.wing)
        home=a.home.strip().upper() if a.home else None
        if home and not re.fullmatch(r'[A-Z0-9]{3,4}',home): raise ValueError(f'home airport "{a.home}" must be a 3-4 character identifier such as KFDK.')
    except ValueError as e:
        print('ERROR:',e,file=sys.stderr); return 2
    from lib import NAVY,KHAKI,IVORY,ORANGE
    import art_c3 as A3
    ink,sub=(IVORY,KHAKI) if ink_mode=='dark' else (NAVY,'#6F6847')
    art=A3.back(ink=ink,acc=ORANGE,sub=sub,kind=a.wing,nnum=n,field=home)
    wing=a.wing
    prod=a.product
    base=os.path.join(a.out,f'{n}_{prod}-back_{wing}_{gk}')
    C.export_back(art,base+'.png',base+'.svg',sand=(gk=='sand'))
    print(base+'.png'); print(base+'.svg')
    cbase=os.path.join(a.out,f'{n}_{prod}-left-chest_midcap-aviation_line-bold_{LC.file_tag(ink_mode)}')
    cp,cs,(cw,ch),_=LC.write_mark(cbase,ink_mode)
    print(cp); print(cs)
    sp=None; sw=sh=0
    if prod=='tee':   # sleeve flag: tees only; hoodies get NO sleeve flag (Dec 23, 2026)
        sbase=os.path.join(a.out,f'{n}_{prod}-right-sleeve_us-flag-subdued_{SF.file_tag(ink_mode)}')
        sp,(sw,sh)=SF.write_flag(sbase,ink_mode)
        print(sp)
    if a.proof:
        pp=base+'_proof.png'
        C.build_proof_fb(base+'.png',cp,pp,gfill,f'Your plane — {n} · {prod}',[
            ('Order spec',f'Tail number: {n}\nWing type: {wing}\n'+(f'Home field: {home}' if home else 'Home field: (none)')),
            ('Garment',f'{blank}\n{gname} ({gfill})\nInk: {"ivory + khaki" if ink_mode=="dark" else "navy"} + orange'),
            ('Back print','12 × 16 in area · 3600 × 4800 px\n300 DPI · transparent PNG, no top padding\nBack: top of art 3 in below collar, centred'),
            ('Left-chest front print',f'MIDCAP AVIATION · one-line bold\n{cw:.2f} × {ch:.2f} in (about 4.5 in wide)\nLeft chest, top 3.75 in below collar'),
            ('Right-sleeve flag',(f'Subdued US flag · {"khaki" if ink_mode=="dark" else "navy"} ink\n{sw:.2f} × {sh:.2f} in · 900 × 474 px\nWearer\'s right sleeve, upper arm') if sp else 'None: hoodies have no sleeve flag'),
            ('Validation','N-number shape OK (FAA rules)\nGeneric profile, no make/model/livery')],product=prod,sleeve_png=sp)
        print(pp)
    return 0
if __name__=='__main__': sys.exit(main())
