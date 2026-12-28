"""Shared helpers for make_tail.py / make_homefield.py / make_poster.py / process_order.py:
garment colours, PNG+SVG export, proof-image builder (tee, and hoodie via build_proof_ex)."""
import os, sys, base64, datetime, re
HERE=os.path.dirname(os.path.abspath(__file__))
TPL=os.path.join(HERE,'templates')
sys.path.insert(0,os.path.join(TPL,'aviation')); sys.path.insert(0,TPL)
os.environ.setdefault('NODE_PATH','/workspace/aviation-merch/work/node_modules')

# Comfort Colors 1717 (Printful #586) garment colours used by the approved concepts. ink = 'dark' (ivory ink on dark garment) / 'light' (navy ink).
GARMENTS={'navy':('#1E2C4A','dark','True Navy'),'khaki':('#B3AB8B','light','Khaki'),'ivory':('#FFF4D9','light','Ivory')}
ALIASES={'true-navy':'navy','truenavy':'navy','dark':'navy','light':'khaki'}
def garment(name):
    k=ALIASES.get(name.lower(),name.lower())
    if k not in GARMENTS: raise ValueError(f'garment colour "{name}" not supported; choose from: {", ".join(GARMENTS)}')
    return k,GARMENTS[k]

# ---------------------------------------------------------------------------------------------- hoodie support (added 2026-12-15)
# Kept only so older manual commands still resolve; the Dec 15 lineup change (below) dropped the M2580 and Comfort Colors blanks.
# tuple = (mock fill hex, ink mode, display name, blank)
HOODIE_GARMENTS={
 'navy-blazer':('#171F2C','dark','Navy Blazer','Cotton Heritage M2580 hoodie'),
 'bone':('#F5E8CE','light','Bone','Cotton Heritage M2580 hoodie'),
 'gildan-navy':('#131928','dark','Navy','Gildan 18500 hoodie'),
 'white':('#FFFFFF','light','White','Gildan 18500 hoodie'),
}
HOODIE_ALIASES={'navy':'navy-blazer','premium-navy':'navy-blazer','navyblazer':'navy-blazer','premium-bone':'bone',
                'classic-navy':'gildan-navy','classic-white':'white','dark':'navy-blazer','light':'bone'}
TEE_EXTRA_GARMENTS={
 'gildan-navy':('#1A2330','dark','Navy','Gildan 5000 tee'),
 'white':('#FFFEFA','light','White','Gildan 5000 tee'),
}
TEE_EXTRA_ALIASES={'classic-navy':'gildan-navy','classic-white':'white'}

# ---------------------------------------------------------------------------------------------- lineup change (Dec 15, 2026, Jeremy)
# Personalized apparel is ONLY the Gildan 5000 tee and the Gildan 18500 hoodie. Comfort Colors 1717 and Cotton Heritage M2580 are dropped.
# Swatches: Printful catalogue API https://api.printful.com/products/438 (Gildan 5000) and /products/146 (Gildan 18500), read Dec 15, 2026.
# Dec 15, 2026 update (Jeremy): offered colours are ONLY Navy and Sand (Printful's tan) for both blanks. White and Black are no longer offered:
# scripts reject them (exit 2) and process_order.py sends such orders to review with a draft note offering Navy or Sand.
# Sand ink: brand Khaki #B3AB8B and the darker khaki tints were faint on Sand, so Sand uses brand colours only:
#   True Navy #1E2C4A for the main art AND the secondary text/lines, Signal Orange #E25C27 for taxiways/buildings/crop marks (keeps them distinct from runways).
# tuple = (mock fill hex, ink mode 'dark' = ivory/khaki ink / 'light' = Sand ink treatment, display name, blank)
LINEUP_GARMENTS={
 'tee':{
  'navy':('#1A2330','dark','Navy','Gildan 5000 tee'),
  'sand':('#D6C0AB','light','Sand','Gildan 5000 tee'),
 },
 'hoodie':{
  'navy':('#131928','dark','Navy','Gildan 18500 hoodie'),
  'sand':('#E7D3B3','light','Sand','Gildan 18500 hoodie'),
 },
}
REMOVED_COLOURS={'white','black','classic-white','classic-black','gildan-white','gildan-black'}
LINEUP_ALIASES={'gildan-navy':'navy','classic-navy':'navy','classic-sand':'sand'}
DROPPED_COLOURS={'khaki','ivory','cream','true-navy','navy-blazer','bone','premium-navy','premium-bone'}
LINEUP_BLANKS={'tee':'Gildan 5000 tee','hoodie':'Gildan 18500 hoodie'}

def garment_for(product,name):
    """-> (key, (fill, ink_mode, display name, blank)) for the current lineup: Gildan 5000 tee / Gildan 18500 hoodie, navy|sand only."""
    if product not in LINEUP_GARMENTS: raise ValueError(f'product "{product}" not supported; choose tee or hoodie')
    n=str(name).strip().lower().replace(' ','-').replace('_','-')
    k=LINEUP_ALIASES.get(n,n)
    if k in LINEUP_GARMENTS[product]: return k,LINEUP_GARMENTS[product][k]
    opts=', '.join(LINEUP_GARMENTS[product])
    if n in REMOVED_COLOURS:
        raise ValueError(f'{product} colour "{name}" is no longer offered (Dec 15, 2026: only Navy and Sand); '
                         f'{LINEUP_BLANKS[product]} colours: {opts}')
    if n in DROPPED_COLOURS or n in GARMENTS or n in ALIASES:
        raise ValueError(f'{product} colour "{name}" belongs to a dropped blank (Comfort Colors 1717 / Cotton Heritage M2580 are no longer offered); '
                         f'{LINEUP_BLANKS[product]} colours: {opts}')
    raise ValueError(f'{product} colour "{name}" not supported; {LINEUP_BLANKS[product]} colours: {opts}')

# DTG back print on Comfort Colors 1717 (Printful #586): 12 x 16 in print area, 3600 x 4800 px @300 DPI. Art sits 0.5 in from the left and 0.4 in from the top of the area.
AREA_W,AREA_H=12,16; ART_OX,ART_OY=0.5,0.4
# Hoodie BACK print (Cotton Heritage M2580 #380 and Gildan 18500 #146): 12 x 16 in, 3600 x 4800 px @300 DPI, per print-files/SPECS.md and
# dtg-single/README.md (secondary sources quoting Printful's File guidelines; NOT confirmed on Printful's own tab). Same area as the tee back,
# and the approved hoodie back files in dtg-single/ are pixel-identical to the tee back files, so the hoodie back uses the same placement.
HOODIE_BACK_W,HOODIE_BACK_H=12,16

# Placement (Dec 15, 2026, Jeremy): back art top about 3 in below the collar seam; left-chest mark top about 3.75 in below the collar seam.
# The back files used to carry 0.35-0.51 in of transparent padding above the art inside the 12 x 16 in canvas, which would push the art lower
# than intended. The delivered back file is now shifted up so the top of the art touches the top edge of the file (no top padding):
# placing the top of the file 3 in below the collar puts the top of the art 3 in below the collar. Canvas stays 3600 x 4800 px.
BACK_TOP_BELOW_COLLAR=3.0
CHEST_TOP_BELOW_COLLAR=3.75
# Sand ink treatment (brand colours only): secondary khaki tint #6F6847 -> True Navy; taxiway/building/crop-mark tint #8C8460 -> Signal Orange.
SAND_RECOLOUR={'#6F6847':'#1E2C4A','#8C8460':'#E25C27'}

def export_back(art,png_path,svg_path=None,sand=False,align_top=True,sand_map=None):
    """art = inch-unit SVG fragment (~11 in wide). Writes transparent 300-DPI PNG (+ SVG with same geometry).
    sand=True applies the Sand ink treatment; align_top=True removes the transparent padding above the art so the file top = art top.
    Returns dict(top_pad_removed_in=...)."""
    from export import export, svg_doc, rasterize
    os.makedirs(os.path.dirname(os.path.abspath(png_path)),exist_ok=True)
    svg=svg_doc(art,AREA_W,AREA_H,ART_OX,ART_OY)
    if sand:
        svg=re.sub(r'((?:fill|stroke)=")(#[0-9A-Fa-f]{6})(")',lambda m: m.group(1)+(sand_map or SAND_RECOLOUR).get(m.group(2).upper(),m.group(2))+m.group(3),svg)
    rasterize(svg,png_path,round(AREA_W*300))
    info={'top_pad_removed_in':0.0}
    if align_top:
        from PIL import Image
        import numpy as np
        im=Image.open(png_path)
        a=np.array(im.convert('RGBA'))
        rows=np.where((a[...,3]>0).any(axis=1))[0]
        t=int(rows[0]) if len(rows) else 0
        if t>0:
            sh=np.zeros_like(a); sh[:a.shape[0]-t]=a[t:]
            out=Image.fromarray(sh,'RGBA')
            out.save(png_path,dpi=(300,300),icc_profile=im.info.get('icc_profile'),optimize=True)
            dy=t/300
            svg=re.sub(r'<g transform="translate\(([-0-9.]+),([-0-9.]+)\)">',lambda m: f'<g transform="translate({m.group(1)},{float(m.group(2))-dy:.4f})">',svg,count=1)
            info['top_pad_removed_in']=round(dy,3)
    if svg_path:
        open(svg_path,'w').write(svg)
    return info

def build_proof(png_path,out_path,garment_key,title,spec_rows,note=None):
    """Mock the print file on a Comfort Colors-style tee (back view) with a caption strip. spec_rows = [(label,value),...]."""
    from lib import T,adv,NAVY,ORANGE
    import garments as G, tempfile, subprocess
    from PIL import Image, ImageCms
    fill,_,gname=GARMENTS[garment_key]
    W,H=2400,1800; PAPER='#F1ECDF'; MUTE='#6B6A5E'; RULE='#CFC8B4'
    b64=base64.b64encode(open(png_path,'rb').read()).decode()
    img=lambda x,y,w,h:f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="data:image/png;base64,{b64}"/>'
    o=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="{PAPER}"/>']
    o.append(T('pm_m','AVIATION MERCH · SAMPLE PROOF · NOT AN ORDER',17,70,64,MUTE,track=0.12))
    o.append(T('bc_x',title.upper(),96,66,160,NAVY,track=0.01))
    o.append(f'<rect x="70" y="182" width="190" height="9" fill="{ORANGE}"/>')
    o.append(f'<path d="M70,214 L{W-70},214" stroke="{NAVY}" stroke-width="2.5"/>')
    # left: tee back mock (inches * S); print area box top 2.05 in below the neck seam (art top ~2.45 in, as on the concept boards)
    S=40.0; tx,ty=600,250
    bx,by=-AREA_W/2,2.05
    o.append(G.tee('back',fill,tx,ty,S,f'<g transform="translate({bx},{by})">{img(0,0,AREA_W,AREA_H)}</g>'
        f'<rect x="{bx}" y="{by}" width="{AREA_W}" height="{AREA_H}" fill="none" stroke="#E25C27" stroke-width="0.05" stroke-dasharray="0.3 0.2" opacity="0.55"/>'))
    o.append(T('pm_m','TEE · BACK · DTG PRINT AREA 12 × 16 IN (DASHED)',15,tx,ty+int(S*28)+44,MUTE,anchor='m',track=0.1))
    # right: flat print file on garment colour (what Printful prints)
    fw,fh=900,1200; fx,fy=1330,262
    o.append(f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" fill="{fill}" stroke="#00000033" stroke-width="2"/>')
    o.append(img(fx,fy,fw,fh))
    o.append(T('pm_m','PRINT FILE ON GARMENT COLOUR · 3600 × 4800 PX',15,fx+fw/2,fy+fh+36,MUTE,anchor='m',track=0.1))
    # caption strip
    cy=1560; ch=190
    o.append(f'<rect x="70" y="{cy}" width="{W-140}" height="{ch}" fill="{NAVY}"/>')
    n=len(spec_rows); colw=(W-140-60)/n
    for i,(a,b) in enumerate(spec_rows):
        x=70+30+i*colw
        o.append(T('pm_r',a.upper(),14,x,cy+42,'#B3AB8B',track=0.14))
        lines=b.split('\n')
        for j,l in enumerate(lines):
            o.append(T('pm_m',l,19,x,cy+82+j*30,'#FFF4D9',track=0.02))
    if note: o.append(T('pm_r',note,14,W-70,cy+ch+28,MUTE,anchor='r',track=0.06))
    o.append('</svg>')
    svg=''.join(o)
    with tempfile.NamedTemporaryFile('w',suffix='.svg',delete=False) as f: f.write(svg); tmp=f.name
    try: subprocess.run(['node',os.path.join(TPL,'render.js'),tmp,out_path,str(W)],check=True)
    finally: os.unlink(tmp)
    im=Image.open(out_path).convert('RGB'); im.save(out_path,optimize=True)

def build_proof_ex(png_path,out_path,fill,title,spec_rows,product='tee',banner='AVIATION MERCH · PROOF FOR APPROVAL · NOT AN ORDER',note=None):
    """Tee or hoodie back proof (same layout as build_proof). fill = garment hex. Used for hoodie proofs and order proofs."""
    from lib import T,NAVY,ORANGE
    import garments as G, tempfile, subprocess
    from PIL import Image
    W,H=2400,1800; PAPER='#F1ECDF'; MUTE='#6B6A5E'
    b64=base64.b64encode(open(png_path,'rb').read()).decode()
    img=lambda x,y,w,h:f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="data:image/png;base64,{b64}"/>'
    o=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="{PAPER}"/>']
    o.append(T('pm_m',banner,17,70,64,MUTE,track=0.12))
    o.append(T('bc_x',title.upper(),96,66,160,NAVY,track=0.01))
    o.append(f'<rect x="70" y="182" width="190" height="9" fill="{ORANGE}"/>')
    o.append(f'<path d="M70,214 L{W-70},214" stroke="{NAVY}" stroke-width="2.5"/>')
    bx,by=-AREA_W/2,2.05
    art=(f'<g transform="translate({bx},{by})">{img(0,0,AREA_W,AREA_H)}</g>'
         f'<rect x="{bx}" y="{by}" width="{AREA_W}" height="{AREA_H}" fill="none" stroke="#E25C27" stroke-width="0.05" stroke-dasharray="0.3 0.2" opacity="0.55"/>')
    if product=='hoodie':
        S=26.0; tx,ty=640,236+int(9.0*S)   # hood top is ~9 in above the shoulder line; S=26 keeps both sleeves inside the canvas
        o.append(G.hoodie('back',fill,tx,ty,S,art))
        o.append(T('pm_m','HOODIE · BACK · DTG PRINT AREA 12 × 16 IN (DASHED)',15,tx,1500,MUTE,anchor='m',track=0.1))
    else:
        S=40.0; tx,ty=600,250
        o.append(G.tee('back',fill,tx,ty,S,art))
        o.append(T('pm_m','TEE · BACK · DTG PRINT AREA 12 × 16 IN (DASHED)',15,tx,ty+int(S*28)+44,MUTE,anchor='m',track=0.1))
    fw,fh=900,1200; fx,fy=1330,262
    o.append(f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" fill="{fill}" stroke="#00000033" stroke-width="2"/>')
    o.append(img(fx,fy,fw,fh))
    o.append(T('pm_m','PRINT FILE ON GARMENT COLOUR · 3600 × 4800 PX',15,fx+fw/2,fy+fh+36,MUTE,anchor='m',track=0.1))
    cy=1560; ch=190
    o.append(f'<rect x="70" y="{cy}" width="{W-140}" height="{ch}" fill="{NAVY}"/>')
    n=len(spec_rows); colw=(W-140-60)/n
    for i,(a,b) in enumerate(spec_rows):
        x=70+30+i*colw
        o.append(T('pm_r',a.upper(),14,x,cy+42,'#B3AB8B',track=0.14))
        for j,l in enumerate(b.split('\n')):
            o.append(T('pm_m',l,19,x,cy+82+j*30,'#FFF4D9',track=0.02))
    if note: o.append(T('pm_r',note,14,W-70,cy+ch+28,MUTE,anchor='r',track=0.06))
    o.append('</svg>')
    with tempfile.NamedTemporaryFile('w',suffix='.svg',delete=False) as f: f.write(''.join(o)); tmp=f.name
    try: subprocess.run(['node',os.path.join(TPL,'render.js'),tmp,out_path,str(W)],check=True)
    finally: os.unlink(tmp)
    im=Image.open(out_path).convert('RGB'); im.save(out_path,optimize=True)

# ---------------------------------------------------------------------------------------------- front + back proof (lineup change, Dec 15, 2026)
# Left-chest mark placement on the mock, in garment inches (origin: centre line, shoulder/neck seam y=0 = collar seam reference).
# Wearer's left chest = viewer's right on the front view. Centre 4.0 in from the centre line.
# Dec 15, 2026 (Jeremy): top of the mark about 3.75 in below the collar, tee and hoodie alike. Both print files are cropped so file top = art top,
# and the back file top sits 3.0 in below the collar seam.
CHEST_CX=4.0
CHEST_TOP={'tee':CHEST_TOP_BELOW_COLLAR,'hoodie':CHEST_TOP_BELOW_COLLAR}
# Right-sleeve flag centre on the front mock (garment inches; negative x = viewer's left = wearer's right sleeve), upper sleeve as on the
# approved Printful mockups in ads/printful-mockups.
SLEEVE_C={'tee':(-10.55,5.95),'hoodie':(-12.6,4.6)}
BACK_FILE_TOP=BACK_TOP_BELOW_COLLAR

def _dim(product, top, cw_in):
    """Placement guides on the front mock: collar-seam reference line and a dimension from it to the top of the chest mark."""
    from lib import T
    col='#E25C27'
    x=CHEST_CX+cw_in/2+0.45
    o=[f'<path d="M-6.2,0 L{x+0.3:.2f},0" stroke="{col}" stroke-width="0.035" stroke-dasharray="0.25 0.15" opacity="0.9"/>',
       f'<path d="M{x:.2f},0 L{x:.2f},{top:.2f}" stroke="{col}" stroke-width="0.035"/>',
       f'<path d="M{x-0.18:.2f},0 L{x+0.18:.2f},0 M{x-0.18:.2f},{top:.2f} L{x+0.18:.2f},{top:.2f}" stroke="{col}" stroke-width="0.035"/>',
       f'<path d="M{CHEST_CX+cw_in/2:.2f},{top:.2f} L{x+0.1:.2f},{top:.2f}" stroke="{col}" stroke-width="0.025" stroke-dasharray="0.12 0.1"/>',
       T('pm_m',f'{top:.2f} IN',0.42,x+0.22,top/2+0.15,col,anchor='m',rot=90),
       T('pm_m','COLLAR SEAM',0.36,-6.2,-0.22,col,anchor='l',track=0.08)]
    return ''.join(o)

def _dim_back(top):
    """Placement guide on the back mock: collar-seam reference and a dimension to the top of the back print file (= top of the art)."""
    from lib import T
    col='#E25C27'
    x=-AREA_W/2-0.55
    o=[f'<path d="M{x-0.3:.2f},0 L6.2,0" stroke="{col}" stroke-width="0.035" stroke-dasharray="0.25 0.15" opacity="0.9"/>',
       f'<path d="M{x:.2f},0 L{x:.2f},{top:.2f}" stroke="{col}" stroke-width="0.035"/>',
       f'<path d="M{x-0.18:.2f},0 L{x+0.18:.2f},0 M{x-0.18:.2f},{top:.2f} L{x+0.18:.2f},{top:.2f}" stroke="{col}" stroke-width="0.035"/>',
       T('pm_m',f'{top:.2f} IN',0.42,x-0.25,top/2+0.15,col,anchor='m',rot=-90),
       T('pm_m','COLLAR SEAM',0.36,6.2,-0.22,col,anchor='r',track=0.08)]
    return ''.join(o)

def build_proof_fb(back_png,chest_png,out_path,fill,title,spec_rows,product='tee',sleeve_png=None,banner='AVIATION MERCH \u00b7 PROOF FOR APPROVAL \u00b7 NOT AN ORDER',note=None):
    """Front (left-chest mark) + back (back print) proof on tee or hoodie mocks, with the flat files on the garment colour."""
    from lib import T,NAVY,ORANGE
    import garments as G, tempfile, subprocess
    from PIL import Image
    W,H=2400,1800; PAPER='#F1ECDF'; MUTE='#6B6A5E'
    b64=base64.b64encode(open(back_png,'rb').read()).decode()
    c64=base64.b64encode(open(chest_png,'rb').read()).decode()
    cm=Image.open(chest_png); cw_in=cm.size[0]/300; ch_in=cm.size[1]/300
    img=lambda x,y,w,h:f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="data:image/png;base64,{b64}"/>'
    cimg=lambda x,y,w,h:f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="data:image/png;base64,{c64}"/>'
    if sleeve_png:
        s64=base64.b64encode(open(sleeve_png,'rb').read()).decode()
        sm=Image.open(sleeve_png); sw_in=sm.size[0]/300; sh_in=sm.size[1]/300
        simg=lambda x,y,w,h:f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="data:image/png;base64,{s64}"/>'
    o=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="{PAPER}"/>']
    o.append(T('pm_m',banner,17,70,64,MUTE,track=0.12))
    o.append(T('bc_x',title.upper(),96,66,160,NAVY,track=0.01))
    o.append(f'<rect x="70" y="182" width="190" height="9" fill="{ORANGE}"/>')
    o.append(f'<path d="M70,214 L{W-70},214" stroke="{NAVY}" stroke-width="2.5"/>')
    # front view with left-chest mark (wearer's left = viewer's right)
    top=CHEST_TOP[product]
    front_art=(cimg(CHEST_CX-cw_in/2, top, cw_in, ch_in)+_dim(product, top, cw_in))
    if sleeve_png:
        scx,scy=SLEEVE_C[product]
        front_art+=simg(scx-sw_in/2, scy-sh_in/2, sw_in, sh_in)
    bx,by=-AREA_W/2,BACK_FILE_TOP
    back_art=(_dim_back(BACK_FILE_TOP)+f'<g transform="translate({bx},{by})">{img(0,0,AREA_W,AREA_H)}</g>'
         f'<rect x="{bx}" y="{by}" width="{AREA_W}" height="{AREA_H}" fill="none" stroke="#E25C27" stroke-width="0.05" stroke-dasharray="0.3 0.2" opacity="0.55"/>')
    if product=='hoodie':
        S=20.0; ty=236+int(9.0*S)
        fx,bxm=470,1240
        o.append(G.hoodie('front',fill,fx,ty,S,front_art))
        o.append(G.hoodie('back',fill,bxm,ty,S,back_art))
        lab_y=236+int(9.0*S)+int(28.2*S)+40
    else:
        S=27.5; ty=262
        fx,bxm=440,1215
        o.append(G.tee('front',fill,fx,ty,S,front_art))
        o.append(G.tee('back',fill,bxm,ty,S,back_art))
        lab_y=ty+int(S*28.4)+40
    P=product.upper()
    o.append(T('pm_m',f'{P} \u00b7 FRONT \u00b7 LEFT-CHEST PRINT (WEARER\'S LEFT) + RIGHT-SLEEVE FLAG' if sleeve_png else f'{P} \u00b7 FRONT \u00b7 LEFT-CHEST PRINT (WEARER\'S LEFT)',15,fx,lab_y,MUTE,anchor='m',track=0.1))
    o.append(T('pm_m',f'{P} \u00b7 BACK \u00b7 DTG PRINT AREA 12 \u00d7 16 IN (DASHED)',15,bxm,lab_y,MUTE,anchor='m',track=0.1))
    # right column: flat files on garment colour
    rx=1740; rw=590
    bh=int(rw*AREA_H/AREA_W*0.78); bw=int(bh*AREA_W/AREA_H)
    rx2=rx+(rw-bw)//2
    by0=262
    o.append(f'<rect x="{rx2}" y="{by0}" width="{bw}" height="{bh}" fill="{fill}" stroke="#00000033" stroke-width="2"/>')
    o.append(img(rx2,by0,bw,bh))
    o.append(T('pm_m','BACK PRINT FILE \u00b7 3600 \u00d7 4800 PX',15,rx+rw/2,by0+bh+32,MUTE,anchor='m',track=0.1))
    # chest mark enlarged (x2 on the mock scale ~ ) on garment colour
    cy0=by0+bh+80
    scale=2.0
    mw=cw_in*300*scale/1.0*0.5   # display px: show at 2x physical? compute below
    disp_w=cw_in*110; disp_h=ch_in*110
    box_h=int(disp_h+90)
    o.append(f'<rect x="{rx}" y="{cy0}" width="{rw}" height="{box_h}" fill="{fill}" stroke="#00000033" stroke-width="2"/>')
    o.append(cimg(rx+(rw-disp_w)/2, cy0+(box_h-disp_h)/2, disp_w, disp_h))
    o.append(T('pm_m',f'LEFT-CHEST FILE \u00b7 {cm.size[0]} \u00d7 {cm.size[1]} PX \u00b7 ENLARGED',15,rx+rw/2,cy0+box_h+32,MUTE,anchor='m',track=0.1))
    if sleeve_png:
        fy0=cy0+box_h+76
        fw_=sw_in*110; fh_=sh_in*110
        fbox=int(fh_+60)
        o.append(f'<rect x="{rx}" y="{fy0}" width="{rw}" height="{fbox}" fill="{fill}" stroke="#00000033" stroke-width="2"/>')
        o.append(simg(rx+(rw-fw_)/2, fy0+(fbox-fh_)/2, fw_, fh_))
        o.append(T('pm_m',f'RIGHT-SLEEVE FLAG FILE \u00b7 {sm.size[0]} \u00d7 {sm.size[1]} PX \u00b7 {sw_in:.2f} \u00d7 {sh_in:.2f} IN',15,rx+rw/2,fy0+fbox+32,MUTE,anchor='m',track=0.1))
    cy=1522; ch=236
    o.append(f'<rect x="70" y="{cy}" width="{W-140}" height="{ch}" fill="{NAVY}"/>')
    rows_=[spec_rows[:3],spec_rows[3:]] if len(spec_rows)>3 else [spec_rows]  # two rows whenever there are more than 3 panels (hoodie proofs have no sleeve flag)
    for ri,row in enumerate(rows_):
        n=len(row); colw=(W-140-60)/n
        yb=cy+ri*100
        for i,(a_,b_) in enumerate(row):
            x=70+30+i*colw
            o.append(T('pm_r',a_.upper(),14,x,yb+40,'#B3AB8B',track=0.14))
            for j,l in enumerate(b_.split('\n')):
                o.append(T('pm_m',l,19,x,yb+76+j*27,'#FFF4D9',track=0.02))
    if note: o.append(T('pm_r',note,14,W-70,cy+ch+28,MUTE,anchor='r',track=0.06))
    o.append('</svg>')
    with tempfile.NamedTemporaryFile('w',suffix='.svg',delete=False) as f: f.write(''.join(o)); tmp=f.name
    try: subprocess.run(['node',os.path.join(TPL,'render.js'),tmp,out_path,str(W)],check=True)
    finally: os.unlink(tmp)
    im=Image.open(out_path).convert('RGB'); im.save(out_path,optimize=True)
