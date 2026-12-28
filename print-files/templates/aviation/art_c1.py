import math
from lib import *
import diagram as DG

# real runway end points (svg units of the FAA diagram frame) measured from the FAA vector geometry
R0523=((55.9,538.2),(349.5,194.4)); R1230=((98.6,112.5),(351.0,235.4))
UX0,UY0=55.9,112.5; UW,UH=351.0-55.9,538.2-112.5   # icon bbox (units)

def rwy_icon(x,y,h,ink1,ink2,t1,t2,orient='h'):
    """two-runway 'fingerprint'. (x,y)=top-left, h=height (in). thickness t1 (05/23), t2 (12/30) in inches."""
    sc=h/UH
    def P(p): return (x+(p[0]-UX0)*sc, y+(p[1]-UY0)*sc)
    a,b=P(R0523[0]),P(R0523[1]); c,d=P(R1230[0]),P(R1230[1])
    return (f'<path d="M{c[0]:.3f},{c[1]:.3f} L{d[0]:.3f},{d[1]:.3f}" stroke="{ink2}" stroke-width="{t2}" fill="none"/>'
            f'<path d="M{a[0]:.3f},{a[1]:.3f} L{b[0]:.3f},{b[1]:.3f}" stroke="{ink1}" stroke-width="{t1}" fill="none"/>'), UW*sc

def back(mode='dark'):
    rw=IVORY if mode=='dark' else NAVY
    tw=KHAKI if mode=='dark' else '#8C8460'
    bd=IVORY if mode=='dark' else NAVY
    o=[]
    tx,ty,wd=2.1,1.0,8.3
    g,sc=DG.group(tx,ty,wd,tw,KHAKI if mode=='dark' else '#8C8460',rw)
    o.append(g)
    def P(u,v): return (tx+(u-DG.X0)*sc, ty+(v-DG.Y0)*sc)
    # runway numbers
    def lab(txt,pt,head,off,col=ORANGE):
        dx,dy=math.sin(math.radians(head)),-math.cos(math.radians(head))
        px,py=pt[0]+dx*off, pt[1]+dy*off
        cy=0.7*0.46*0.5   # half cap to centre vertically
        return T('bc_b',txt,0.46,px,py,col,anchor='m',rot=head if off>0 else head,track=0.05)
    # oriented so text 'up' points along runway heading
    def numlab(txt,pt,head_up,dist):
        dx,dy=math.sin(math.radians(head_up)),-math.cos(math.radians(head_up))
        # place text centre 'dist' from the end, opposite to text-up direction for the near end
        px,py=pt[0]-dx*dist, pt[1]-dy*dist
        # baseline sits half a cap below centre along text-up direction reversed
        capc=0.32/2
        bx,by=px-dx*capc*(-1)*(-1), py-dy*capc*(-1)*(-1)
        bx,by=px+dx*capc, py+dy*capc   # move baseline point: centre minus up*cap/2 => centre + (-up)*cap/2 ; with up=(dx,dy) => minus; handled below
        bx,by=px-dx*capc, py-dy*capc
        return T('bc_b',txt,0.46,bx,by,ORANGE,anchor='m',rot=head_up,track=0.06)
    e=lambda pt:P(*pt)
    o.append(numlab('05',e(R0523[0]),40.5,0.40))      # SW end, text up toward NE
    o.append(numlab('23',e(R0523[1]),220.5,0.40))
    o.append(numlab('12',e(R1230[0]),116.0,0.40))
    o.append(numlab('30',e(R1230[1]),296.0,0.40))
    # header
    o.append(T('bc_x','KFDK',1.55,-0.04,1.30,bd,track=0.01))
    o.append(f'<path d="M0,1.52 L2.7,1.52" stroke="{ORANGE}" stroke-width="0.07"/>')
    for i,l in enumerate(['FREDERICK MUNICIPAL','39°25.1′N  077°22.5′W','FIELD ELEV 303 FT']):
        o.append(T('pm_m',l,0.165,0,1.92+i*0.27,rw if i==0 else tw if mode=='dark' else '#6F6847',track=0.04))
    # north arrow
    o.append(f'<path d="M10.55,0.25 L10.78,0.95 L10.55,0.80 L10.32,0.95 Z" fill="{rw}"/>')
    o.append(T('bc_b','N',0.34,10.55,1.28,rw,anchor='m'))
    # data block bottom right
    rows=['RWY 05/23   5,819 × 100 FT','RWY 12/30   3,599 ×  75 FT','ASPHALT · LIGHTED']
    for i,l in enumerate(rows):
        o.append(T('pm_m',l,0.165,11.0,10.95+i*0.27,rw if i<2 else (tw if mode=='dark' else '#6F6847'),anchor='r',track=0.03))
    o.append(T('pm_r','NOT FOR NAVIGATION',0.115,11.0,11.95,tw if mode=='dark' else '#6F6847',anchor='r',track=0.12))
    # neatline corner marks
    cm=tw if mode=='dark' else '#8C8460'
    for (x0,y0,sx,sy) in ((0,0,1,1),(11,0,-1,1),(0,12.7,1,-1),(11,12.7,-1,-1)):
        o.append(f'<path d="M{x0},{y0+sy*0.4} L{x0},{y0} L{x0+sx*0.4},{y0}" stroke="{cm}" stroke-width="0.03" fill="none"/>')
    return ''.join(o)   # print box 11 x 12.7

def chest(mode='dark'):
    rw=IVORY if mode=='dark' else NAVY
    sub=KHAKI if mode=='dark' else '#6F6847'
    ic,w=rwy_icon(0.05,0.0,1.22,rw,KHAKI if mode=='dark' else '#8C8460',0.075,0.06)
    o=[ic]
    x0=1.0
    o.append(T('bc_x','KFDK',0.86,x0,0.66,rw,track=0.015))
    o.append(f'<path d="M{x0},0.83 L3.5,0.83" stroke="{ORANGE}" stroke-width="0.05"/>')
    o.append(T('pm_m','FREDERICK MUNI',0.125,x0,1.07,rw,track=0.06))
    o.append(T('pm_r','39°25′N  77°22′W',0.115,x0,1.26,sub,track=0.05))
    return ''.join(o)   # 3.5 x 1.3

def hat_lockup(c_main,c_second,c_acc,size=1.0):
    """embroidery-safe: runway icon + code + accent bar. centred on (0,0). width ≈2.95, height 1.05"""
    h=1.05
    ic,w=rwy_icon(0,0,h,c_main,c_second,0.115,0.09)
    k='bc_x'; cap=0.55; em=cap/cap_h(k)
    tw_=adv(k,'KFDK',em,0.02)
    gap=0.30; total=w+gap+tw_
    x0=-total/2; y0=-h/2
    o=[f'<g transform="translate({x0},{y0})">',ic,
       T(k,'KFDK',em,w+gap,0.60,c_main,track=0.02),
       f'<path d="M{w+gap},0.85 L{w+gap+tw_},0.85" stroke="{c_acc}" stroke-width="0.11"/>','</g>']
    return ''.join(o), total, h

def hat_patch(c_border,c_main,c_acc):
    W_,H_=4.3,1.85
    o=[f'<rect x="{-W_/2}" y="{-H_/2}" width="{W_}" height="{H_}" rx="0.32" fill="none" stroke="{c_border}" stroke-width="0.11"/>']
    ic,w=rwy_icon(0,0,1.0,c_main,c_main,0.10,0.08)
    x0=-W_/2+0.42
    o.append(f'<g transform="translate({x0},{-0.50})">{ic}</g>')
    tx=x0+w+0.32
    k='bc_x'; cap=0.52; em=cap/cap_h(k)
    o.append(T(k,'KFDK',em,tx,-0.02,c_main,track=0.02))
    tw_=adv(k,'KFDK',em,0.02)
    o.append(f'<path d="M{tx},0.15 L{tx+tw_},0.15" stroke="{c_acc}" stroke-width="0.10"/>')
    k2='bc_b'; cap2=0.26; em2=cap2/cap_h(k2)
    o.append(T(k2,'FREDERICK MUNI',em2,tx,0.55,c_main,track=0.05))
    return ''.join(o)
