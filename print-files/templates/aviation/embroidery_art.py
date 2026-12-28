"""Embroidery-specific hat art (Printful flat embroidery limits: text cap >= 0.25in, lines >= 0.05in,
gaps between separate elements as close to 0.25in as the 2in-high area allows (never < ~0.15in), <= 6 thread colors).
All coordinates in inches, origin = centre of the art."""
import math
from lib import *
import art_c1 as A1
import planes3
from planes3 import side
from planes import side as side_old

MAX_H=1.78          # border rect height; with 0.11 stroke the ink box is 1.89in (area limit 2.0in)
def _text_w(k,s,cap,track): em=cap/cap_h(k); return adv(k,s,em,track)

def patch(icon, icon_w, lines, c_border, c_acc, W_, c_main, icon_dx=0.40, gap=0.30, mono_cap=None):
    """Outlined badge. lines=[(text,fontkey,cap,track),(text2,fontkey,cap2,track)]. icon is drawn centred on y=0 with its left edge at x=0."""
    o=[f'<rect x="{-W_/2}" y="{-MAX_H/2}" width="{W_}" height="{MAX_H}" rx="0.32" fill="none" stroke="{c_border}" stroke-width="0.11"/>']
    ix=-W_/2+icon_dx
    o.append(f'<g transform="translate({ix},0)">{icon}</g>')
    tx=ix+icon_w+gap
    (t1,k1,c1,tr1),(t2,k2,c2,tr2)=lines
    bar=0.10; g1=0.16; g2=0.20
    total=c1+g1+bar+g2+c2; top=-total/2
    b1=top+c1; bar_y=b1+g1+bar/2; b2=top+total
    w1=_text_w(k1,t1,c1,tr1); w2=_text_w(k2,t2,c2,tr2)
    o.append(T(k1,t1,c1/cap_h(k1),tx,b1,c_main,track=tr1,extra=(f'stroke="{c_main}" stroke-width="0.03" stroke-linejoin="round"' if k1.startswith('pm') else '')))
    o.append(f'<path d="M{tx},{bar_y} L{tx+max(w1,0)},{bar_y}" stroke="{c_acc}" stroke-width="{bar}"/>')
    o.append(T(k2,t2,c2/cap_h(k2),tx,b2,c_main,track=tr2))
    right=tx+max(w1,w2); clear=W_/2-0.055-right
    return ''.join(o), clear

def solid(kind,x,y,s,col,min_w=0.058):
    """Solid silhouette, outlined with a thin same-colour stroke so no feature (gear legs, stabiliser tips, spinner) is thinner than min_w inches."""
    paths=planes3.solid_paths(kind)
    inner=f'<path d="{" ".join(paths)}" fill="{col}" fill-rule="evenodd" stroke="{col}" stroke-width="{min_w/s:.4f}" stroke-linejoin="round"/>'
    return planes3._g(inner,x,y,s)

def c1_trucker(c_border,c_main,c_acc):
    ic,w=A1.rwy_icon(0,-0.5,1.0,c_main,c_main,0.10,0.08)
    return patch(ic,w,[('KFDK','bc_x',0.50,0.02),('FREDERICK MUNI','bc_x',0.26,0.05)],c_border,c_acc,4.3,c_main)

def c2_trucker(c_border,c_main,c_acc):
    r=0.56; cx=r
    ic=(f'<defs><clipPath id="c2pt"><circle cx="{cx}" cy="0" r="{r}"/></clipPath></defs>'
        f'<g clip-path="url(#c2pt)"><path d="M{cx-0.40},0.14 A0.40,0.40 0 0 1 {cx+0.40},0.14 Z" fill="{c_acc}"/>'
        f'<path d="M{cx-r},0.14 L{cx+r},0.14" stroke="{c_main}" stroke-width="0.09"/>'
        f'<path d="M{cx-0.5},{r} L{cx-0.08},0.30 L{cx+0.08},0.30 L{cx+0.5},{r} Z" fill="{c_main}"/></g>'
        f'<circle cx="{cx}" cy="0" r="{r}" fill="none" stroke="{c_main}" stroke-width="0.08"/>')
    return patch(ic,2*r,[('TURF FIELD','bc_x',0.36,0.03),('FIELD NO. 07','bc_x',0.26,0.05)],c_border,c_acc,4.5,c_main,icon_dx=0.42)

def c3_trucker(kind,c_border,c_main,c_acc,w=1.7,nnum='N12345',home='KFDK'):
    s=w/9.7; ext=planes3.extent(kind)
    ic=solid(kind,0,ext*s/2,s,c_main)
    return patch(ic,w,[(nnum,'pm_s',0.265,0.02),('BASED '+home,'bc_x',0.26,0.04)],c_border,c_acc,4.5,c_main,icon_dx=0.36,gap=0.28)

def c2_dad(c_main,c_acc,c_pole,scale=0.9):
    from art_c2 import windsock
    k='bc_x'; cap=0.40; em=cap/cap_h(k)
    s=windsock(1.0,0.42,1.0,c_acc,c_main,c_pole,n=5,pole_h=0.95,length=2.0,mouth=0.62,droop=0.04,pw=0.12)
    txt=T(k,'FIELD NO. 07',em,0,1.0,c_main,anchor='m',track=0.07)
    return f'<g transform="scale({scale})"><g transform="translate(0,-0.12)">{s}{txt}</g></g>'

def c3_dad(kind,c_main,c_acc,nnum='N12345',w=2.5):
    s=w/9.7
    o=[solid(kind,-w/2,0.5,s,c_main)]
    n=len(nnum); em=0.5
    o.append(T('pm_s',nnum,em,0,1.07,c_main,anchor='m',track=0.02,extra=f'stroke="{c_main}" stroke-width="0.03" stroke-linejoin="round"'))
    tw=adv('pm_s',nnum,em,0.02)
    o.append(f'<rect x="{-tw/2}" y="1.24" width="{tw}" height="0.09" fill="{c_acc}"/>')
    return ''.join(o), tw
