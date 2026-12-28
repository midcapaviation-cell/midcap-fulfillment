#!/usr/bin/env python3
"""'Home-field' tee/hoodie print files from an airport identifier: back print (12x16 in, 3600x4800 px @300 DPI) + left-chest MIDCAP AVIATION front print.

  python3 make_homefield.py KFDK navy --proof                  # Gildan 5000 tee (default product)
  python3 make_homefield.py KVLD sand --product hoodie --proof # Gildan 18500 hoodie

Lineup (Dec 15, 2026, Jeremy): personalized apparel is ONLY the Gildan 5000 tee and the Gildan 18500 hoodie.
Colours for both: navy | sand only (Dec 15, 2026: White and Black are no longer offered and are rejected, exit 2).
Navy gets ivory/khaki ink; Sand gets the Sand ink treatment (True Navy + Signal Orange, brand colours only).
Comfort Colors 1717 (navy/khaki/ivory) and Cotton Heritage M2580 (navy-blazer/bone) are no longer offered: those colours are rejected (exit 2).
Every garment gets a back print plus the approved one-line bold "MIDCAP AVIATION" left-chest front print (byte-identical copy of
print-files/front-mark/left-chest-line-bold_midcap-aviation_{dark,sand}-garment.png/.svg, 4.5 in wide; Dec 23, 2026).
Back prints carry the MIDCAP AVIATION maker's-mark line once, standard size (makers_mark.py; khaki on Navy, True Navy on Sand), and
the airport name is printed under the code (restored Dec 23, 2026, Jeremy: "name stays"; home_field.back). Tees get the subdued right-sleeve flag;
hoodies get NO sleeve flag.

Outputs: <ID>_<product>-back_homefield_<colour>.png/.svg/_SOURCE.txt,
<ID>_<product>-left-chest_midcap-aviation_line-bold_<dark|sand>-garment.png/.svg, and with --proof <ID>_<product>-back_homefield_<colour>_proof.png (front + back views).
Steps: validate the identifier against OurAirports airports.csv (US airports; cached in templates/cache) -> find the CURRENT d-TPP cycle on faa.gov ->
download that cycle's airport diagram PDF from aeronav.faa.gov (US government work) -> keep only runway/taxiway/apron/building geometry (all FAA text,
symbols, frame and any seal are discarded) -> redraw in brand colours with "NOT FOR NAVIGATION" and the chart cycle.
Exit codes: 0 ok, 2 bad/unknown identifier or garment, 3 no FAA diagram for that airport in the current cycle, 4 network failure.
Needs network on first use per airport/cycle; downloads are cached in templates/cache.
"""
import argparse, os, re, sys
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,HERE)
import pfcommon as C
import left_chest as LC
import sleeve_flag as SF
import shutil
import makers_mark as MM

APPROVED_MARK=os.path.join(HERE,'front-mark')
HF_SAND_MAP={'#6F6847':'#1E2C4A','#8C8460':'#5E5840','#E25C27':'#993A15','#B3AB8B':'#1E2C4A','#FFF4D9':'#1E2C4A'}
TOP_IN=0.38   # standard format: art top 0.38 in below the canvas top (as the dtg-single Home Field backs)

def place_format(png,svg):
    """Move the art so its top is TOP_IN below the canvas top (export_back leaves it at 0)."""
    from PIL import Image
    import numpy as np
    im=Image.open(png); a=np.array(im.convert('RGBA'))
    rows=np.where((a[...,3]>8).any(1))[0]
    dy=int(round(TOP_IN*300))-int(rows[0])
    if dy>0:
        sh=np.zeros_like(a); sh[dy:]=a[:-dy]
        Image.fromarray(sh,'RGBA').save(png,dpi=(300,300),icc_profile=im.info.get('icc_profile'),optimize=True)
    if svg and os.path.exists(svg):
        t=open(svg).read()
        t=re.sub(r'<g transform="translate\(([-0-9.]+),([-0-9.]+)\)">',lambda m: f'<g transform="translate({m.group(1)},{float(m.group(2))+dy/300:.4f})">',t,count=1)
        open(svg,'w').write(t)

def main(argv=None):
    ap_=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap_.add_argument('airport'); ap_.add_argument('garment',nargs='?',default='navy')
    ap_.add_argument('--out',default=os.path.join(HERE,'output')); ap_.add_argument('--proof',action='store_true')
    ap_.add_argument('--product',choices=['tee','hoodie'],default='tee',help='tee = Gildan 5000 (default), hoodie = Gildan 18500; both use the 12x16 in back area')
    a=ap_.parse_args(argv)
    ident=a.airport.strip().upper()
    try:
        gk,(gfill,ink_mode,gname,blank)=C.garment_for(a.product,a.garment)
    except ValueError as e: print('ERROR:',e,file=sys.stderr); return 2
    if not re.fullmatch(r'[A-Z0-9]{3,4}',ident):
        print(f'ERROR: airport identifier "{a.airport}" must be 3-4 letters/digits, e.g. KFDK.',file=sys.stderr); return 2
    import faa_data as F
    try:
        info=F.airport_info(ident)
        if not info: print(f'ERROR: "{ident}" is not in the OurAirports US airport list (airports.csv).',file=sys.stderr); return 2
        d=F.download_apd(ident)
    except LookupError as e: print('ERROR:',e,file=sys.stderr); return 3
    except Exception as e: print(f'ERROR: could not reach FAA/OurAirports servers ({type(e).__name__}: {e}).',file=sys.stderr); return 4
    import home_field as H
    apt=H.Airport(ident,d['path'],info,d['faa_name'],d['cycle'])
    art,_=H.back(apt,ink_mode)
    prod=a.product
    base=os.path.join(a.out,f'{apt.code}_{prod}-back_homefield_{gk}')
    # Sand ink treatment as on the approved dtg-single Home Field Sand back (sand-work/build_sand_01.py):
    # taxiways/buildings #8C8460 -> #5E5840, Signal Orange -> #993A15, captions #6F6847 -> True Navy.
    C.export_back(art,base+'.png',base+'.svg',sand=(gk=='sand'),sand_map=HF_SAND_MAP)
    place_format(base+'.png',base+'.svg')
    # standard maker's-mark line, once, under the art (same style/size as the dtg-single backs)
    mp=MM.plan(base+'.png'); mp['color']='#B3AB8B' if ink_mode=='dark' else '#1E2C4A'
    MM.apply_png(base+'.png',p=mp); MM.apply_svg(base+'.svg',mp)
    open(base+'_SOURCE.txt','w').write(f"{apt.code} {apt.name}\nFAA airport diagram: {d['url']}\nd-TPP cycle {d['cycle']} (valid {d['valid']}), FAA name {d['faa_name']}\n"
        f"US government work. Airport/runway facts: OurAirports (public domain). Diagram rotation vs true north: {apt.rot:.1f} deg\nNOT FOR NAVIGATION.\n")
    print(base+'.png'); print(base+'.svg')
    # approved chest mark, copied unchanged (not re-rendered or cropped)
    mtag='dark-garment' if ink_mode=='dark' else 'sand-garment'
    cbase=os.path.join(a.out,f'{apt.code}_{prod}-left-chest_midcap-aviation_line-bold_{mtag}')
    cp,cs=cbase+'.png',cbase+'.svg'
    for ext in ('.png','.svg'):
        shutil.copyfile(os.path.join(APPROVED_MARK,f'left-chest-line-bold_midcap-aviation_{mtag}'+ext),cbase+ext)
    from PIL import Image as _I
    cw,ch=[v/300 for v in _I.open(cp).size]
    print(cp); print(cs)
    sp=None; sw=sh=0
    if prod=='tee':   # sleeve flag: tees only
        sbase=os.path.join(a.out,f'{apt.code}_{prod}-right-sleeve_us-flag-subdued_{SF.file_tag(ink_mode)}')
        sp,(sw,sh)=SF.write_flag(sbase,ink_mode)
        print(sp)
    if a.proof:
        pp=base+'_proof.png'
        C.build_proof_fb(base+'.png',cp,pp,gfill,f'Home field — {apt.code} · {prod}',[
            ('Order spec',f'Airport: {apt.code}\n{apt.name[:26]}\nDiagram: FAA d-TPP cycle {d["cycle"]}'),
            ('Garment',f'{blank}\n{gname} ({gfill})\nInk: {"ivory + khaki + orange" if ink_mode=="dark" else "navy + orange"}'),
            ('Back print','12 × 16 in area · 3600 × 4800 px\n300 DPI · transparent PNG, no top padding\nBack: top of art 3 in below collar, centred'),
            ('Left-chest front print',f'MIDCAP AVIATION · one-line bold\n{cw:.2f} × {ch:.2f} in (about 4.5 in wide)\nLeft chest, top 3.75 in below collar'),
            ('Right-sleeve flag',(f'Subdued US flag · {"khaki" if ink_mode=="dark" else "navy"} ink\n{sw:.2f} × {sh:.2f} in · 900 × 474 px\nWearer\'s right sleeve, upper arm') if sp else 'None: hoodies have no sleeve flag'),
            ('Validation',f'{apt.code} found in airports.csv\nFAA diagram valid {d["valid"]}\nNOT FOR NAVIGATION printed on art')],product=prod,sleeve_png=sp)
        print(pp)
    return 0
if __name__=='__main__': sys.exit(main())
