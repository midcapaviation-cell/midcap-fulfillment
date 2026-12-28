import math
from lib import *
from planes3 import side   # 2026-12-09: was "from planes import side" (old plane); now the current profile set (high-wing-1)

def windsock(x,y,s,c1,c2,pole,n=5,mouth=0.52,length=1.7,flip=False,pole_h=1.9,pw=0.09,droop=0.12):
    """pole base at (x,y); sock streams to the left (flip=True: right). units scaled by s."""
    d=-1 if not flip else 1
    top=(0,-pole_h)
    m0=(0,-pole_h+0.05); m1=(d*length,-pole_h+0.05+droop*length)
    def cp(t): return (m0[0]+(m1[0]-m0[0])*t, m0[1]+(m1[1]-m0[1])*t)
    def hw(t): return mouth/2*(1-0.62*t)
    o=[f'<g transform="translate({x},{y}) scale({s})">']
    o.append(f'<path d="M0,0 L0,{-pole_h}" stroke="{pole}" stroke-width="{pw}" stroke-linecap="round"/>')
    for i in range(n):
        t0,t1=i/n,(i+1)/n
        a0,a1=cp(t0),cp(t1)
        pts=[(a0[0],a0[1]-hw(t0)),(a1[0],a1[1]-hw(t1)),(a1[0],a1[1]+hw(t1)),(a0[0],a0[1]+hw(t0))]
        col=c1 if i%2==0 else c2
        o.append('<path d="M'+' L'.join(f'{px:.3f},{py:.3f}' for px,py in pts)+f' Z" fill="{col}"/>')
    # mouth ring
    o.append(f'<ellipse cx="0" cy="{m0[1]}" rx="{0.06}" ry="{mouth/2+0.04}" fill="none" stroke="{pole}" stroke-width="{pw*0.8}"/>')
    o.append('</g>')
    return ''.join(o)

def disc_scene(clip_id,R=3.85,plane='navy'):
    o=[f'<defs><clipPath id="{clip_id}"><circle cx="0" cy="0" r="{R}"/></clipPath></defs><g clip-path="url(#{clip_id})">']
    sx,sy=0.2,0.6
    o.append(f'<rect x="-5" y="-5" width="10" height="10" fill="{KHAKI}"/>')
    # rays
    n=16
    for i in range(0,n,2):
        a0=math.pi+ i*math.pi/n; a1=math.pi+(i+1)*math.pi/n
        p=[(sx,sy),(sx+9*math.cos(a0),sy+9*math.sin(a0)),(sx+9*math.cos(a1),sy+9*math.sin(a1))]
        o.append('<path d="M'+' L'.join(f'{a:.3f},{b:.3f}' for a,b in p)+f' Z" fill="{IVORY}"/>')
    o.append(f'<circle cx="{sx}" cy="{sy}" r="1.2" fill="{ORANGE}"/>')
    # far hills
    o.append(f'<path d="M-4,0.62 C-3.2,0.15 -2.4,0.05 -1.5,0.42 C-0.8,0.75 -0.1,0.75 0.6,0.5 C1.4,0.15 2.2,-0.05 2.9,0.3 C3.4,0.5 3.7,0.5 4,0.42 L4,4 L-4,4 Z" fill="{NAVY}"/>')
    # meadow
    o.append(f'<path d="M-4,1.12 C-2,0.95 1,1.2 4,0.95 L4,4 L-4,4 Z" fill="{KHAKI}"/>')
    # strip
    o.append(f'<path d="M-1.65,4 L1.75,4 L0.34,1.14 L0.07,1.14 Z" fill="{IVORY}"/>')
    # centre dashes
    ys=[1.34,1.58,1.92,2.40,3.05]; hh=[0.07,0.10,0.15,0.22,0.34]; ww=[0.02,0.03,0.045,0.065,0.1]
    for y,h,w in zip(ys,hh,ww):
        cx=0.2+(y-1.14)/(2.86)*0.05
        o.append(f'<path d="M{cx-w*0.7},{y} L{cx+w*0.7},{y} L{cx+w},{y+h} L{cx-w},{y+h} Z" fill="{NAVY}"/>')
    # pines
    for (tx,tb,h) in [(-3.5,1.34,0.52),(-3.15,1.36,0.40),(-2.95,1.32,0.58),(-0.85,1.30,0.36),(1.5,1.30,0.40),(1.8,1.33,0.52),(3.35,1.28,0.58),(3.05,1.32,0.40)]:
        o.append(f'<path d="M{tx-h*0.28},{tb} L{tx},{tb-h} L{tx+h*0.28},{tb} Z" fill="{NAVY}"/>')
    # hangar
    o.append(f'<path d="M-2.0,1.78 L-2.0,1.38 L-1.15,1.38 L-1.15,1.78 Z" fill="{NAVY}"/><path d="M-2.1,1.40 L-1.575,1.10 L-1.05,1.40 Z" fill="{NAVY}"/><rect x="-1.78" y="1.50" width="0.42" height="0.28" fill="{IVORY}"/>')
    # windsock
    o.append(windsock(2.55,1.75,1.0,ORANGE,NAVY,NAVY,n=5,pole_h=2.05,length=1.1,mouth=0.46,droop=0.06,pw=0.07))
    # plane (keyline)
    px,py,ps=-1.45,-1.35,0.30
    cx,cy=px+1.5,py-0.4
    if plane=='knockout':
        o.append(f'<mask id="{clip_id}_ko" maskUnits="userSpaceOnUse" x="-6" y="-6" width="12" height="12">'
                 f'<rect x="-6" y="-6" width="12" height="12" fill="#FFFFFF"/>'
                 f'<g transform="rotate(-13 {cx} {cy})">'+side('high',px,py,ps,'#000000','solid')+'</g>'
                 '</mask>')
    o.append(f'<g transform="rotate(-13 {cx} {cy})">')
    if plane=='knockout':
        # Sand: ivory rim, then the plane body is knocked out so the tan shirt shows through.
        o.append(side('high',px,py,ps,'#FF00FE','solid',halo=0.16))
    else:
        o.append(side('high',px,py,ps,IVORY,'solid',paper=IVORY,halo=0.22))
        o.append(side('high',px,py,ps,NAVY,'solid',paper=IVORY))
    o.append('</g>')
    o.append('</g>')
    body=''.join(o)
    if plane=='knockout':
        return f'<g mask="url(#{clip_id}_ko)">{body}</g>'
    return body

def badge(R=5.2,clip_id='c2clip',ring=None,sub=None,plane='navy'):
    ring=ring or IVORY; sub=sub or KHAKI
    o=[disc_scene(clip_id,plane=plane)]
    o.append(f'<circle r="3.88" fill="none" stroke="{ring}" stroke-width="0.06"/>')
    o.append(f'<circle r="5.15" fill="none" stroke="{ring}" stroke-width="0.10"/>')
    o.append(f'<circle r="5.0" fill="none" stroke="{sub}" stroke-width="0.03"/>')
    k='bc_x'; size=0.64
    o.append(arc_text(k,'TURF STRIP  ·  FIELD NO. 07',size,0,0,4.25,0,ring,track=0.16))
    o.append(arc_text('bc_b','OPEN DAWN TO DUSK  ·  WIND CALM',0.54,0,0,4.68,180,sub,track=0.16,inside=True))
    for sx in (-1,1):
        o.append(f'<rect x="{sx*4.45-0.11}" y="-0.11" width="0.22" height="0.22" fill="{ORANGE}" transform="rotate(45 {sx*4.45} 0)"/>')
    return ''.join(o)

def chest(ring=None,sub=None):
    ring=ring or IVORY; sub=sub or KHAKI
    """3.3in print, centre origin"""
    R=1.62
    o=[f'<defs><clipPath id="c2mini"><circle r="1.0"/></clipPath></defs>']
    o.append(f'<g clip-path="url(#c2mini)"><rect x="-1.1" y="-1.1" width="2.2" height="2.2" fill="{KHAKI}"/>')
    o.append(f'<circle cx="0.1" cy="0.25" r="0.55" fill="{ORANGE}"/>')
    o.append(f'<path d="M-1.1,0.25 C-0.6,-0.1 -0.2,0.1 0.2,0.3 C0.6,0.1 0.9,-0.05 1.1,0.15 L1.1,1.1 L-1.1,1.1 Z" fill="{NAVY}"/>')
    o.append(f'<path d="M-1.1,0.62 C-0.3,0.5 0.5,0.65 1.1,0.55 L1.1,1.1 L-1.1,1.1 Z" fill="{KHAKI}"/>')
    o.append(f'<path d="M-0.55,1.1 L0.6,1.1 L0.23,0.58 L0.10,0.58 Z" fill="{IVORY}"/>')
    o.append(windsock(0.62,0.7,0.45,ORANGE,NAVY,NAVY,n=5,pole_h=1.2,length=0.95,mouth=0.4,droop=0.06,pw=0.07))
    o.append('</g>')
    o.append(f'<circle r="1.0" fill="none" stroke="{ring}" stroke-width="0.04"/><circle r="1.58" fill="none" stroke="{ring}" stroke-width="0.06"/>')
    o.append(arc_text('bc_x','TURF STRIP',0.34,0,0,1.14,0,ring,track=0.16))
    o.append(arc_text('bc_b','FIELD NO. 07',0.30,0,0,1.36,180,sub,track=0.16,inside=True))
    return ''.join(o)

def hat_windsock(c_main,c_acc,c_pole):
    k='bc_x'; cap=0.40; em=cap/cap_h(k)
    s=windsock(1.0,0.42,1.0,c_acc,c_main,c_pole,n=5,pole_h=0.95,length=2.0,mouth=0.62,droop=0.04,pw=0.12)
    txt=T(k,'FIELD NO. 07',em,0,1.0,c_main,anchor='m',track=0.07)
    return f'<g transform="translate(0,-0.12)">{s}{txt}</g>'

def hat_patch(c_border,c_main,c_acc,c_line):
    W_,H_=4.5,1.85
    o=[f'<rect x="{-W_/2}" y="{-H_/2}" width="{W_}" height="{H_}" rx="0.32" fill="none" stroke="{c_border}" stroke-width="0.11"/>']
    cx,cy,r=-W_/2+0.88,0.0,0.56
    o.append(f'<defs><clipPath id="c2pt"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath></defs>')
    o.append(f'<g clip-path="url(#c2pt)"><path d="M{cx-r},{cy+0.18} A0.50,0.50 0 0 1 {cx+0.5-0.0},{cy+0.18} L{cx-r},{cy+0.18} Z" fill="none"/>')
    o.append(f'<path d="M{cx-0.42},{cy+0.14} A0.42,0.42 0 0 1 {cx+0.42},{cy+0.14} Z" fill="{c_acc}"/>')
    for a in range(0,7):
        ang=math.pi+ (a+0.5)*math.pi/7
        o.append(f'<path d="M{cx+0.52*math.cos(ang)},{cy+0.14+0.52*math.sin(ang)} L{cx+1.1*math.cos(ang)},{cy+0.14+1.1*math.sin(ang)}" stroke="{c_line}" stroke-width="0.07"/>')
    o.append(f'<path d="M{cx-r},{cy+0.14} L{cx+r},{cy+0.14}" stroke="{c_main}" stroke-width="0.09"/>')
    o.append(f'<path d="M{cx-0.5},{cy+r} L{cx-0.08},{cy+0.24} L{cx+0.08},{cy+0.24} L{cx+0.5},{cy+r} Z" fill="{c_main}"/></g>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{c_main}" stroke-width="0.08"/>')
    tx=cx+r+0.32
    k='bc_x'; cap=0.36; em=cap/cap_h(k)
    o.append(T(k,'TURF FIELD',em,tx,-0.06,c_main,track=0.03))
    tw_=adv(k,'TURF FIELD',em,0.03)
    o.append(f'<path d="M{tx},0.12 L{tx+tw_},0.12" stroke="{c_acc}" stroke-width="0.10"/>')
    k2='bc_b'; cap2=0.24; em2=cap2/cap_h(k2)
    o.append(T(k2,'FIELD NO. 07',em2,tx,0.52,c_main,track=0.05))
    return ''.join(o)
