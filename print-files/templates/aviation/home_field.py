"""Generic Home-field kit art from any FAA airport-diagram PDF (d-TPP) + OurAirports data.
Geometry only (taxiway/apron fills, building fills, runway polygons) is taken from the diagram; every text glyph, symbol, frame and the FAA title block is dropped.
Runway numbers are redrawn in Barlow Condensed from OurAirports idents, placed using the diagram rotation (diagrams are not always north-up).
"""
import math, re, subprocess, os, tempfile
import numpy as np
from svgelements import Path
from PIL import Image
from lib import *

# Taxiway/apron pavement fills: civilian diagrams use ~81.2% grey, military (DOD) diagrams use ~90.2% grey (added Dec 23, 2026 for KVAD).
GRAY='rgb(81.199646%, 81.199646%, 81.199646%)'; GRAY_MIL='rgb(90.196228%, 90.196228%, 90.196228%)'; PAVEMENT_GREYS=(GRAY,GRAY_MIL)
BLACK='rgb(0%, 0%, 0%)'
class NoPavementError(ValueError):
    """The FAA diagram yielded no taxiway/apron pavement polygons: the order must go to NEEDS REVIEW instead of a bare-runway proof."""

def pdf_to_svg(pdf):
    out=tempfile.mktemp(suffix='.svg'); subprocess.run(['pdftocairo','-svg',pdf,out],check=True); s=open(out).read(); os.unlink(out); return s

def _pts(d,n=240):
    p=Path(d); return np.array([[q.x,q.y] for q in (p.point(t) for t in np.linspace(0,1,n))])

def extract(svg):
    head_end=svg.find('</defs>')+7
    clips=''.join(re.findall(r'<clipPath.*?</clipPath>',svg[:head_end],re.S))
    body=svg[head_end:]
    items=[]
    for m in re.finditer(r'<path ([^>]*?)/>',body):
        a=m.group(1)
        if 'transform=' in a or 'stroke=' in a: continue
        f=re.search(r'fill="([^"]*)"',a); d=re.search(r' d="([^"]*)"',a)
        if not f or not d or f.group(1) not in PAVEMENT_GREYS+(BLACK,): continue
        try: P=Path(d.group(1)); bb=P.bbox()
        except Exception: continue
        if bb is None: continue
        x0,y0,x1,y1=bb; w,h=x1-x0,y1-y0
        items.append(dict(attrs=a,fill=(GRAY if f.group(1) in PAVEMENT_GREYS else f.group(1)),src_fill=f.group(1),d=d.group(1),bb=bb,w=w,h=h))
    taxi=[i for i in items if i['fill']==GRAY and i['w']*i['h']<0.6*387*594]
    if not taxi:
        raise NoPavementError('NEEDS REVIEW: the FAA airport diagram yielded zero taxiway/apron pavement polygons (no recognised pavement fill); not generating a bare-runway proof.')
    blk=[i for i in items if i['fill']==BLACK]
    rwy=[]; bld=[]
    for i in blk:
        pts=_pts(i['d']); c=pts.mean(0); u,s,vt=np.linalg.svd(pts-c,full_matrices=False)
        ax=vt[0]; proj=(pts-c)@ax; perp=(pts-c)@vt[1]
        L=proj.max()-proj.min(); Wd=perp.max()-perp.min()
        i.update(L=L,Wd=Wd,ax=ax,c=c,proj=(proj.min(),proj.max()))
        if L>=45 and L/max(Wd,0.1)>=9: rwy.append(i)
    allb=np.array([i['bb'] for i in taxi+rwy]).reshape(-1,4)
    reg=(allb[:,0].min()-6,allb[:,1].min()-6,allb[:,2].max()+6,allb[:,3].max()+6)
    return dict(clips=clips,taxi=taxi,blk=blk,rwy=rwy,region=reg)

def building_filter(ex,runway_items):
    """Black fills that are not runways: keep building-sized ones next to taxiway/apron/runway fills; drop text-outline glyphs (<10 pt long), thin lines, symbols and legends."""
    import tempfile
    from scipy import ndimage as ndi
    rid={id(r) for r in runway_items}
    cand=[i for i in ex['blk'] if id(i) not in rid and i['L']>=10 and i['Wd']>=1.8 and i['L']*i['Wd']>=25]
    reg=ex['region']
    cand=[i for i in cand if i['bb'][0]>=reg[0] and i['bb'][1]>=reg[1] and i['bb'][2]<=reg[2] and i['bb'][3]<=reg[3]]
    shp=''.join(f'<path d="{i["d"]}" fill="#000"/>' for i in ex['taxi']+list(runway_items))
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="1548" height="2376" viewBox="0 0 387 594"><rect width="400" height="600" fill="#fff"/>{shp}</svg>'
    tmp=tempfile.mktemp(suffix='.svg'); out=tempfile.mktemp(suffix='.png'); open(tmp,'w').write(svg)
    render(tmp,out,1548); os.unlink(tmp)
    m=np.array(Image.open(out).convert('L'))<128; os.unlink(out)
    dist=ndi.distance_transform_edt(~m)   # px; 4 px per pt
    keep=[]
    for i in cand:
        x0,y0,x1,y1=i['bb']
        px=[(int(np.clip(x*4,0,m.shape[1]-1)),int(np.clip(y*4,0,m.shape[0]-1))) for x,y in ((x0,y0),(x1,y0),(x0,y1),(x1,y1),((x0+x1)/2,(y0+y1)/2))]
        if min(dist[y,x] for x,y in px)<=28: keep.append(i)   # within 7 pt of a taxiway/apron/runway
    return keep

def angdiff(a,b,mod=180.0): d=(a-b)%mod; return min(d,mod-d)

def runway_axes(rwys_csv,polys):
    """Match diagram runway polygons to OurAirports runways -> rotation r (deg clockwise, diagram north direction) and assignments."""
    rows=[]
    for r in rwys_csv:
        try: H=float(r['le_heading_degT'])
        except ValueError:
            m=re.match(r'(\d+)',r['le_ident']); H=float(m.group(1))*10 if m else None
        if H is None: continue
        rows.append((r,H%360))
    if not rows or not polys: return None
    alpha=[(math.degrees(math.atan2(p['ax'][0],-p['ax'][1])))%180 for p in polys]   # axis angle, clockwise from up (svg y down), mod 180
    best=None
    pi=max(range(len(polys)),key=lambda k:polys[k]['L'])
    for (r0,H0) in rows:
        rr=(alpha[pi]-H0)%180
        # greedy assign
        used=set(); asg={}; err=0
        for k in sorted(range(len(polys)),key=lambda k:-polys[k]['L']):
            cands=[(angdiff(alpha[k]-rr,H),j) for j,(r_,H) in enumerate(rows) if j not in used]
            if not cands: break
            e,j=min(cands)
            if e<20: asg[k]=j; used.add(j); err+=e
            else: err+=20
        score=(-len(asg),err)
        if best is None or score<best[0]: best=(score,rr,asg)
    _,rr,asg=best
    # resolve 180 ambiguity: candidate rotations rr and rr+180 -> choose by centre layout when >=2 runways with coordinates, else smaller |r|
    cand=[rr%360,(rr+180)%360]
    def cen(r):
        la=[(float(r['le_latitude_deg'])+float(r['he_latitude_deg']))/2,(float(r['le_longitude_deg'])+float(r['he_longitude_deg']))/2] if all(r[k] for k in ('le_latitude_deg','he_latitude_deg','le_longitude_deg','he_longitude_deg')) else None
        return la
    ks=[k for k,j in asg.items() if cen(rows[j][0])]
    choice=min(cand,key=lambda x:min(x,360-x))
    if len(ks)>=2:
        lat0=np.mean([cen(rows[asg[k]][0])[0] for k in ks])
        best_e=None
        for rot in cand:
            th=math.radians(rot)
            E=[];D=[]
            for k in ks:
                la,lo=cen(rows[asg[k]][0]); e=(lo-np.mean([cen(rows[asg[kk]][0])[1] for kk in ks]))*math.cos(math.radians(lat0)); n=la-lat0
                # rotate (east,north) by th clockwise into diagram (x right, y down): x=e cos+ n sin ; y=-n cos + e sin
                E.append([e*math.cos(th)+n*math.sin(th), -n*math.cos(th)+e*math.sin(th)]); D.append(polys[k]['c'])
            E=np.array(E);D=np.array(D); E-=E.mean(0); D-=D.mean(0)
            sc=(np.linalg.norm(D)+1e-9)/(np.linalg.norm(E)+1e-9); err=np.linalg.norm(E*sc-D)
            if best_e is None or err<best_e[0]: best_e=(err,rot)
        choice=best_e[1]
    return dict(rot=choice,rows=rows,asg=asg)

def runway_ends(poly,H,rot):
    """-> (E_le,E_he, dvec) in diagram coords. le->he direction in diagram = heading H+rot (clockwise from up)."""
    th=math.radians(H+rot); d=np.array([math.sin(th),-math.cos(th)])
    pts=_pts(poly['d']); c=poly['c']; t=(pts-c)@d
    return c+d*t.min(), c+d*t.max(), d

def fmt_lat(v): h='N' if v>=0 else 'S'; v=abs(v); return f"{int(v):02d}°{(v-int(v))*60:04.1f}′{h}"
def fmt_lon(v): h='E' if v>=0 else 'W'; v=abs(v); return f"{int(v):03d}°{(v-int(v))*60:04.1f}′{h}"
SURF={'ASP':'ASPHALT','ASPH':'ASPHALT','CON':'CONCRETE','CONC':'CONCRETE','TURF':'TURF','GRS':'TURF','GRASS':'TURF','GVL':'GRAVEL','GRVL':'GRAVEL','DIRT':'DIRT','WATER':'WATER'}
def surface_name(s):
    s=(s or '').upper().replace('-','/').split('/')[0]
    for k,v in SURF.items():
        if s.startswith(k): return v
    return s or 'PAVED'

def icon(items,h,ink1,ink2,t1,t2,max_w=1.25):
    """runway 'fingerprint' from true-north runway segments. items=[(p0,p1)] as vectors (east,north-up positive) in any units; first = longest/thickest."""
    items=items[:2]
    allp=np.array([p for seg in items for p in seg]); mn=allp.min(0); mx=allp.max(0)
    sc=min(h/max(mx[1]-mn[1],1e-6),max_w/max(mx[0]-mn[0],1e-6))
    P=lambda p:((p[0]-mn[0])*sc,(mx[1]-p[1])*sc)
    o=[]
    cols=[(ink1,t1),(ink2,t2),(ink2,t2)]
    for k in reversed(range(len(items))):
        a,b=P(items[k][0]),P(items[k][1]); c,t=cols[min(k,2)]
        o.append(f'<path d="M{a[0]:.3f},{a[1]:.3f} L{b[0]:.3f},{b[1]:.3f}" stroke="{c}" stroke-width="{t}" fill="none"/>')
    return ''.join(o),(mx[0]-mn[0])*sc,(mx[1]-mn[1])*sc

class Airport:
    """Everything the artwork needs, from a diagram PDF + OurAirports rows."""
    def __init__(self,ident,pdf,info,faa_name,cycle):
        self.ap=info['ap']; self.cycle=cycle; self.faa_name=faa_name
        self.code=(self.ap['gps_code'] or self.ap['ident']).upper()
        nm=self.ap['name'].upper()
        for suf in (' AIRPORT',' AIRFIELD'): nm=nm[:-len(suf)] if nm.endswith(suf) else nm
        self.name=nm; self.lat=float(self.ap['latitude_deg']); self.lon=float(self.ap['longitude_deg'])
        self.elev=int(float(self.ap['elevation_ft'])) if self.ap['elevation_ft'] else None
        self.rw_csv=info['runways']
        self.ex=extract(pdf_to_svg(pdf))
        self.ax=runway_axes(self.rw_csv,self.ex['rwy'])
        matched=[self.ex['rwy'][k] for k in (self.ax['asg'] if self.ax else {})]
        if not matched: matched=list(self.ex['rwy'])      # fall back: treat every long thin black polygon as a runway
        self.runway_items=matched
        self.ex['bld']=building_filter(self.ex,matched)
        allb=np.array([i['bb'] for i in self.ex['taxi']+self.ex['bld']+matched])
        self.ex['content']=(allb[:,0].min(),allb[:,1].min(),allb[:,2].max(),allb[:,3].max())
        self.rot=self.ax['rot'] if self.ax else 0.0
        # true-north runway segments for the icon (longest first), derived from the diagram polygons + rotation
        self.segs=[];self.labels=[]
        if self.ax:
            order=sorted(self.ax['asg'].items(),key=lambda kv:-self.ex['rwy'][kv[0]]['L'])
            for k,j in order:
                r,H=self.ax['rows'][j]; poly=self.ex['rwy'][k]
                a,b,d=runway_ends(poly,H,self.rot)
                self.labels.append((r['le_ident'],a,d)); self.labels.append((r['he_ident'],b,-d))
                # to true-north frame: rotate diagram coords by -rot (diagram x right,y down) -> (east, north)
                th=math.radians(-self.rot)
                def tn(p): x,y=p[0],-p[1]; return np.array([x*math.cos(th)+y*math.sin(th)*-1*-1, -x*math.sin(th)+y*math.cos(th)])
                def tn2(p):
                    x,y=p[0],-p[1]   # east-ish, north-ish in diagram frame
                    # rotate counter-rotation: diagram = true rotated clockwise by rot  -> true = diagram rotated counter-clockwise by rot
                    t=math.radians(self.rot); return np.array([x*math.cos(t)-y*math.sin(t), x*math.sin(t)+y*math.cos(t)])
                self.segs.append((tn2(a),tn2(b)))


# ------------------------------------------------- runway-label crowding (added for KVLD: 18 and 22 meet at one apex)
LABEL_GAP=0.24      # in; minimum clear gap between two runway labels
LABEL_INK_CLR=0.15  # in; minimum clear gap between a label and the diagram ink

def _label_mask(ident,bx,by,rot,ppi=100,W=11.0,Hh=12.7):
    body=T('bc_b',ident,0.46,bx,by,'#000',anchor='m',rot=rot,track=0.06)
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*ppi:.0f}" height="{Hh*ppi:.0f}" viewBox="0 0 {W} {Hh}">{body}</svg>'
    tmp=tempfile.mktemp(suffix='.svg'); out=tempfile.mktemp(suffix='.png'); open(tmp,'w').write(svg)
    render(tmp,out,int(W*ppi)); os.unlink(tmp)
    a=np.array(Image.open(out).convert('RGBA'))[...,3]>30; os.unlink(out); return a

def _spread_labels(lab,ap,s,ax,ay,forbidden,ppi=100):
    """If two runway labels are closer than LABEL_GAP, push labels outward along their runway axis (and if needed sideways)
    by the smallest total move that separates them, without touching diagram ink, the text blocks or the art edge.
    Returns {ident: (outward_in, side_in)}; empty when nothing is crowded (then the layout is exactly the original one)."""
    import itertools
    from scipy import ndimage as ndi
    if len(lab)<2: return {}
    Hh=12.7
    masks={l[0]:_label_mask(l[0],l[1][0],l[1][1],l[3],ppi) for l in lab}
    def gap(a,b):
        if not a.any() or not b.any(): return 99.0
        return float(ndi.distance_transform_edt(~a)[b].min())/ppi
    ids=[l[0] for l in lab]
    close=[(a,b) for i,a in enumerate(ids) for b in ids[i+1:] if gap(masks[a],masks[b])<LABEL_GAP]
    if not close: return {}
    ink=_diagram_mask_art(ap,s,ax,ay,ppi,Hh)
    dink=ndi.distance_transform_edt(~ink)/ppi
    def shifted(l,off):
        ident,(bx,by),outv,rot=l; a_out,a_side=off; side=np.array([-outv[1],outv[0]])
        return _label_mask(ident,bx+outv[0]*a_out+side[0]*a_side, by+outv[1]*a_out+side[1]*a_side, rot,ppi)
    def ok(ms):
        for i in ids:
            m=ms[i]
            if not m.any(): return False
            if dink[m].min()<LABEL_INK_CLR: return False
            ys,xs=np.nonzero(m); x0,x1=xs.min()/ppi,xs.max()/ppi; y0,y1=ys.min()/ppi,ys.max()/ppi
            if x0<0.02 or y0<0.02 or x1>10.98: return False
            for (fx0,fy0,fx1,fy1) in forbidden:
                if x1>fx0 and x0<fx1 and y1>fy0 and y0<fy1: return False
        for i,a in enumerate(ids):
            for b in ids[i+1:]:
                if gap(ms[a],ms[b])<LABEL_GAP: return False
        return True
    involved=sorted({x for pr in close for x in pr})
    steps=[round(0.05*k,2) for k in range(0,13)]
    opts=[(a,b) for a in steps for b in [0.0]+[sg*v for v in steps[1:7] for sg in (1,-1)]]
    best=None
    L={l[0]:l for l in lab}
    for combo in itertools.product(opts,repeat=len(involved)):
        cost=sum(math.hypot(*c) for c in combo)
        if best is not None and cost>=best[0]-1e-9: continue
        trial={i:c for i,c in zip(involved,combo)}
        ms=dict(masks)
        for i,c in trial.items():
            if c!=(0.0,0.0): ms[i]=shifted(L[i],c)
        if ok(ms): best=(cost,trial)
    if best is None: return {}
    return {i:c for i,c in best[1].items() if c!=(0.0,0.0)}

def _diagram_mask_art(ap,s,ax,ay,ppi,Hh):
    x0,y0d,x1,y1=ap.ex['content']
    body=''.join(f'<path d="{i["d"]}" fill="#000"/>' for i in ap.ex['taxi']+ap.ex['bld']+ap.runway_items)
    svg=(f'<svg xmlns="http://www.w3.org/2000/svg" width="{11*ppi:.0f}" height="{Hh*ppi:.0f}" viewBox="0 0 11 {Hh}">'
         f'<g transform="translate({ax-x0*s:.4f},{ay-y0d*s:.4f}) scale({s:.5f})">{body}</g></svg>')
    tmp=tempfile.mktemp(suffix='.svg'); out=tempfile.mktemp(suffix='.png'); open(tmp,'w').write(svg)
    render(tmp,out,int(11*ppi)); os.unlink(tmp)
    a=np.array(Image.open(out).convert('RGBA'))[...,3]>30; os.unlink(out); return a

# ---------------------------------------------------------------- artwork (inches)
def _heading(v): return math.degrees(math.atan2(v[0],-v[1]))
def _recolor(attrs,col): return re.sub(r'fill="[^"]*"',f'fill="{col}"',attrs)

def _diagram_mask(ap):
    """alpha mask of the diagram content at 2 px/pt over the content bbox."""
    x0,y0,x1,y1=ap.ex['content']; W=x1-x0; H=y1-y0
    body=''.join(f'<path d="{i["d"]}" fill="#000"/>' for i in ap.ex['taxi']+ap.ex['bld']+ap.runway_items)
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*2:.0f}" height="{H*2:.0f}" viewBox="{x0} {y0} {W} {H}">{body}</svg>'
    tmp=tempfile.mktemp(suffix='.svg'); out=tempfile.mktemp(suffix='.png'); open(tmp,'w').write(svg)
    render(tmp,out,int(W*2)); os.unlink(tmp)
    a=np.array(Image.open(out).convert('RGBA'))[...,3]>40; os.unlink(out); return a

def _rows(ap):
    rows=[]
    for r in ap.rw_csv[:3]:
        L=int(float(r['length_ft'])); Wd=int(float(r['width_ft'])) if r['width_ft'] else 0
        rows.append(f"RWY {r['le_ident']}/{r['he_ident']}   {L:,} × {Wd:>3} FT")
    top=ap.rw_csv[0] if ap.rw_csv else None
    lit=any(r['lighted']=='1' for r in ap.rw_csv)
    if top: rows.append(surface_name(top['surface'])+(' · LIGHTED' if lit else ''))
    return rows

def place_diagram(ap,forbidden,box=(0.45,0.45,10.55,12.25)):
    """largest scale / best anchor where the diagram ink does not touch any forbidden rectangle (inches)."""
    A=_diagram_mask(ap); x0,y0,x1,y1=ap.ex['content']; W=x1-x0; H=y1-y0
    bx0,by0,bx1,by1=box
    smax=min((bx1-bx0)/W,(by1-by0)/H)
    anchors=['c','tl','tr','bl','br']
    for k in range(0,26):
        s=smax*(1-0.025*k)
        w,h=W*s,H*s
        for an in anchors:
            ax={'c':(bx0+bx1-w)/2,'tl':bx0,'tr':bx1-w,'bl':bx0,'br':bx1-w}[an]
            ay={'c':(by0+by1-h)/2,'tl':by0,'tr':by0,'bl':by1-h,'br':by1-h}[an]
            ok=True
            for (fx0,fy0,fx1,fy1) in forbidden:
                # forbidden rect in diagram-pt -> mask px (2 px/pt)
                px0=max(0,int((fx0-ax)/s*2)); px1=min(A.shape[1],int((fx1-ax)/s*2)); py0=max(0,int((fy0-ay)/s*2)); py1=min(A.shape[0],int((fy1-ay)/s*2))
                if px1>px0 and py1>py0 and A[py0:py1,px0:px1].sum()*(0.5*s)**2>0.02: ok=False;break
            if ok: return s,ax,ay,an,k
    return s,ax,ay,an,k

def back(ap,mode='dark'):
    dark=mode=='dark'
    rw=IVORY if dark else NAVY; tw=KHAKI if dark else '#8C8460'; sub=KHAKI if dark else '#6F6847'; bd=rw
    rows=_rows(ap); n=len(rows)
    y_last=11.68; y0=y_last-(n-1)*0.27
    wmax=max(adv('pm_m',r,0.165,0.03) for r in rows) if rows else 3
    code_w=adv('bc_x',ap.code,1.55,0.01)
    name_w=max(adv('pm_m',ap.name,0.165,0.04),adv('pm_m',f'{fmt_lat(ap.lat)}  {fmt_lon(ap.lon)}',0.165,0.04),adv('pm_m','FIELD ELEV 000 FT',0.165,0.04))
    hdr=(-0.1,0.1,max(code_w,name_w)+0.85,2.5)
    forbidden=[hdr,(9.3,0.0,11.0,1.9),(11.0-wmax-0.15,y0-0.3,11.0,12.2),(0,12.0,5,12.7)]
    s,ax,ay,an,k=place_diagram(ap,[(a/1,b,c,d) for a,b,c,d in forbidden])
    x0,y0d,x1,y1=ap.ex['content']
    colors=dict(taxi=tw,bld=tw,rwy=rw)
    g=''.join(f'<path {_recolor(i["attrs"],tw)}/>' for i in ap.ex['taxi'])+''.join(f'<path {_recolor(i["attrs"],tw)}/>' for i in ap.ex['bld'])+''.join(f'<path {_recolor(i["attrs"],rw)}/>' for i in ap.runway_items)
    o=[f'<defs>{ap.ex["clips"]}</defs><g transform="translate({ax-x0*s:.4f},{ay-y0d*s:.4f}) scale({s:.5f})">{g}</g>']
    P=lambda p:(ax+(p[0]-x0)*s, ay+(p[1]-y0d)*s)
    lab=[]
    for ident,E,up in ap.labels:
        px,py=P(E); dx,dy=up
        bx,by=px-dx*0.40-dx*0.16,py-dy*0.40-dy*0.16
        lab.append([ident,(bx,by),np.array([-dx,-dy],dtype=float),_heading(up)])
    spread=_spread_labels(lab,ap,s,ax,ay,forbidden)   # {} unless two runway labels crowd each other
    for ident,(bx,by),outv,rot in lab:
        if ident in spread:
            a_out,a_side=spread[ident]; side=np.array([-outv[1],outv[0]])
            bx,by=bx+outv[0]*a_out+side[0]*a_side, by+outv[1]*a_out+side[1]*a_side
        o.append(T('bc_b',ident,0.46,bx,by,ORANGE,anchor='m',rot=rot,track=0.06))
    o.append(T('bc_x',ap.code,1.55,0.16,1.30,bd,track=0.01))   # 0.2 in inset keeps the code clear of the top-left crop mark
    o.append(f'<path d="M0.2,1.52 L{0.2+min(2.7,code_w*0.9):.2f},1.52" stroke="{ORANGE}" stroke-width="0.07"/>')
    # Dec 23, 2026 (Jeremy): "name stays" - airport name line under the code restored (as before the no-name change).
    for i,l in enumerate([ap.name,f'{fmt_lat(ap.lat)}  {fmt_lon(ap.lon)}',f'FIELD ELEV {ap.elev:,} FT' if ap.elev is not None else '']):
        if l: o.append(T('pm_m',l,0.165,0.2,1.92+i*0.27,rw if i==0 else sub,track=0.04))
    # north arrow, rotated to the diagram
    cx,cy=10.35,0.95; th=math.radians(ap.rot); ux,uy=math.sin(th),-math.cos(th)
    o.append(f'<g transform="rotate({ap.rot:.2f} {cx} {cy})"><path d="M{cx},{cy-0.62} L{cx+0.23},{cy+0.08} L{cx},{cy-0.07} L{cx-0.23},{cy+0.08} Z" fill="{rw}"/></g>')
    o.append(T('bc_b','N',0.34,cx+ux*0.88,cy+uy*0.88+0.12,rw,anchor='m'))
    for i,l in enumerate(rows):
        o.append(T('pm_m',l,0.165,11.0,y0+i*0.27,rw if i<n-1 else sub,anchor='r',track=0.03))
    o.append(T('pm_r',f'NOT FOR NAVIGATION · CHART CYCLE {ap.cycle}',0.115,11.0,12.2,sub,anchor='r',track=0.12))
    cm=tw
    for (xx,yy,sx,sy) in ((0,0,1,1),(11,0,-1,1),(0,12.7,1,-1),(11,12.7,-1,-1)):
        o.append(f'<path d="M{xx},{yy+sy*0.4} L{xx},{yy} L{xx+sx*0.4},{yy}" stroke="{cm}" stroke-width="0.03" fill="none"/>')
    return ''.join(o),(s,an,k)

def _short(lat,lon): return f"{int(abs(lat))}°{int(round((abs(lat)-int(abs(lat)))*60)):02d}′{'N' if lat>=0 else 'S'}  {int(abs(lon))}°{int(round((abs(lon)-int(abs(lon)))*60)):02d}′{'E' if lon>=0 else 'W'}"
def chest(ap,mode='dark'):
    dark=mode=='dark'; rw=IVORY if dark else NAVY; sub=KHAKI if dark else '#6F6847'
    ic,w,h=icon(ap.segs,1.22,rw,KHAKI if dark else '#8C8460',0.075,0.06)
    x0=max(1.0,w+0.2)
    o=[f'<g transform="translate(0.05,0)">{ic}</g>']
    o.append(T('bc_x',ap.code,0.86,x0,0.66,rw,track=0.015))
    o.append(f'<path d="M{x0},0.83 L3.5,0.83" stroke="{ORANGE}" stroke-width="0.05"/>')
    o.append(T('pm_m',ap.faa_name,0.125,x0,1.07,rw,track=0.06))
    o.append(T('pm_r',_short(ap.lat,ap.lon),0.115,x0,1.26,sub,track=0.05))
    return ''.join(o)   # 3.5 x 1.3

def hat_lockup(ap,c_main,c_second,c_acc):
    h=1.05
    ic,w,hh=icon(ap.segs,h,c_main,c_second,0.115,0.09)
    k='bc_x'; cap=0.55; em=cap/cap_h(k); tw_=adv(k,ap.code,em,0.02); gap=0.30; total=w+gap+tw_
    x0=-total/2; y0=-h/2
    o=[f'<g transform="translate({x0},{y0+(h-hh)/2})">{ic}</g>',
       T(k,ap.code,em,x0+w+gap,y0+0.60,c_main,track=0.02),
       f'<path d="M{x0+w+gap},{y0+0.85} L{x0+w+gap+tw_},{y0+0.85}" stroke="{c_acc}" stroke-width="0.11"/>']
    return ''.join(o)

def hat_patch(ap,c_border,c_main,c_acc):
    import embroidery_art as E
    ic,w,hh=icon(ap.segs,1.0,c_main,c_main,0.10,0.08)
    ic=f'<g transform="translate(0,{-hh/2})">{ic}</g>'
    return E.patch(ic,w,[(ap.code,'bc_x',0.50,0.02),(ap.faa_name,'bc_x',0.26,0.05)],c_border,c_acc,4.3,c_main)
