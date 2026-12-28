import math
from lib import *
from planes3 import side, resolve, is_high, is_taildragger

def callout(x,y,n,col,tx,ty,r=0.17):
    """numbered circle at (x,y) with leader to target (tx,ty)"""
    dx,dy=tx-x,ty-y; d=math.hypot(dx,dy)
    sx,sy=x+dx/d*r, y+dy/d*r
    return (f'<path d="M{sx:.3f},{sy:.3f} L{tx},{ty}" stroke="{col}" stroke-width="0.022" fill="none"/>'
            f'<circle cx="{tx}" cy="{ty}" r="0.04" fill="{col}"/>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{col}" stroke-width="0.022"/>'
            + T('pm_m',str(n),0.19,x,y+0.065,col,anchor='m'))


# Callout pins per profile: (number, label, target on the plane in profile units, circle position). Circle y>5 = below the ground line.
def _low(prop,wing,fus,fin,gear,old=False):
    return [(10,'prop',prop,(10.45,1.0)),(12,'wing',wing,(7.0,5.65) if old else (7.45,5.65,'abs')),(14,'fus',fus,(2.7,0.95)),(16,'fin',fin,(0.45,1.35)),(18,'gear',gear,(4.9,5.65) if old else (5.95,5.65,'abs'))]
_PINS={
 'high-wing-1':[(10,'prop',(9.70,1.72),(10.45,1.0)),(12,'wing',(6.55,2.68),(6.7,0.95)),(14,'fus',(3.0,1.75),(2.7,5.65)),(16,'fin',(0.80,3.20),(0.45,1.35)),(18,'gear',(6.45,0.38),(5.95,5.65))],
 # 2026-12-28 redrawn profiles (Jeremy approved the nine-profile set). Pin targets checked on each redrawn outline:
 # prop dot on the spinner, wing dot on the wing, fuselage dot on the fuselage edge, fin dot on the vertical tail
 # (V-tail surface for Low-wing 3), gear dot on a main wheel (taildraggers: the tail wheel stays unlabelled).
 'low-wing-1':_low((9.52,1.50),(6.30,0.66),(3.00,1.74),(0.55,2.35),(6.02,0.32)),
 'low-wing-3':_low((9.55,1.45),(6.30,0.80),(3.00,1.90),(0.62,2.25),(6.45,0.28)),
 'low-wing-4':_low((9.55,1.55),(6.30,0.74),(3.00,1.86),(1.05,2.55),(5.92,0.28)),
 'low-wing-5':_low((9.55,1.50),(6.30,0.68),(3.00,1.80),(0.55,2.30),(6.25,0.26)),
 'taildragger-1':[(10,'prop',(9.72,1.90),(10.45,1.0)),(12,'wing',(6.60,2.78),(6.7,0.95)),(14,'fus',(3.00,0.72),(2.7,5.65)),(16,'fin',(0.72,1.95),(0.45,1.35)),(18,'gear',(7.40,0.38),(5.95,5.65))],
 'taildragger-2':[(10,'prop',(9.68,1.90),(10.45,1.0)),(12,'wing',(6.40,2.62),(6.7,0.95)),(14,'fus',(3.00,0.68),(2.7,5.65)),(16,'fin',(0.55,1.95),(0.45,1.35)),(18,'gear',(7.75,0.38),(5.95,5.65))],
 'taildragger-3':[(10,'prop',(9.68,1.90),(10.45,1.0)),(12,'wing',(6.60,2.62),(6.7,0.95)),(14,'fus',(3.00,0.72),(2.7,5.65)),(16,'fin',(0.55,2.20),(0.45,1.35)),(18,'gear',(7.70,0.38),(5.95,5.65))],
 # 2026-12-15 NASA redraws (legacy aliases high/low). Pin targets re-checked on the NASA outlines Dec 15, 2026:
 # high-wing prop moved onto the spinner; low-wing prop moved onto the spinner and low-wing wing moved off the wheel fairing onto the wing.
 'high-wing-nasa':[(10,'prop',(9.62,1.45),(10.45,1.0)),(12,'wing',(6.30,2.35),(6.7,0.95)),(14,'fus',(3.00,0.79),(2.7,5.65)),(16,'fin',(0.60,2.30),(0.45,1.35)),(18,'gear',(6.50,0.25),(5.95,5.65))],
 'low-wing-nasa':_low((9.50,1.60),(7.15,0.975),(3.20,1.935),(0.70,2.50),(5.80,0.30)),   # Dec 23, 2026: fuselage dot on the upper fuselage edge (was inside); wing dot on the wing underside so the leader does not cross the fuselage,
}

def back(ink,acc,sub,kind='high',nnum='N12345',field='KFDK'):
    s=0.95; X=0.75; G=4.9
    P=lambda u,v:(X+s*u, G-s*v)
    o=[]
    o.append(T('pm_m','SHEET 1 OF 1',0.15,0,0.22,sub,track=0.1))
    o.append(T('pm_m','FIG. 1 — SIDE ELEVATION',0.15,11,0.22,sub,anchor='r',track=0.1))
    o.append(f'<path d="M0,0.42 L11,0.42" stroke="{sub}" stroke-width="0.02"/>')
    # ground line
    o.append(f'<path d="M0.2,{G+0.02} L10.6,{G+0.02}" stroke="{sub}" stroke-width="0.022" stroke-dasharray="0.12 0.08"/>')
    o.append(side(kind,X,G,s,ink,'line',sw=0.052))
    pts=_PINS[resolve(kind)]
    for n,_,tgt,cc in pts:
        tx,ty=P(*tgt)
        if len(cc)==3: cx_,cy_=cc[0],cc[1]          # explicit page position (below the ground line)
        elif cc[1]>5: cx_,cy_=X+(P(tgt[0],0)[0]+(cc[0]-tgt[0])*0.2), 5.65   # (legacy placement of the approved high-wing-1 / low-wing-1 sheets)
        else: cx_,cy_=cc[0],cc[1]
        o.append(callout(cx_,cy_,n,ink,tx,ty))
    # dimension line
    y=6.45
    o.append(f'<path d="M{X},{y} L{X+9.5*s},{y}" stroke="{sub}" stroke-width="0.02"/>')
    for xx in (X,X+9.5*s):
        o.append(f'<path d="M{xx},{y-0.12} L{xx},{y+0.12}" stroke="{sub}" stroke-width="0.02"/>')
    o.append(T('pm_m','OVERALL LENGTH',0.14,X+9.5*s/2,y-0.06,sub,anchor='m',track=0.1))
    # reg number + data
    o.append(T('pm_s',nnum,1.55,-0.05,8.25,ink,track=0.0))
    o.append(f'<rect x="0" y="8.42" width="{adv("pm_s",nnum,1.55,0.0)-0.1:.3f}" height="0.08" fill="{acc}"/>')
    _type='TAILDRAGGER' if is_taildragger(kind) else ('HIGH-WING SINGLE' if is_high(kind) else 'LOW-WING SINGLE')   # generic TYPE line only
    rows=[('REGISTRATION',nnum),('TYPE',_type)]
    if field and field!='—': rows.append(('HOME FIELD',field))   # optional row: omitted when no home airport was ordered
    for i,(a,b) in enumerate(rows):
        yy=7.62+i*0.30
        o.append(T('pm_r',a,0.15,6.4,yy,sub,track=0.08))
        o.append(T('pm_m',b,0.15,11,yy,ink,anchor='r',track=0.08))
    o.append(f'<path d="M6.4,7.28 L11,7.28" stroke="{sub}" stroke-width="0.02"/>')
    return ''.join(o)   # ~11 x 8.3

def chest(ink,acc,sub,kind='high',nnum='N12345'):
    s=0.30
    o=[side(kind,0.1,1.35,s,ink,'line',sw=0.05)]
    o.append(f'<path d="M0,1.5 L3.4,1.5" stroke="{sub}" stroke-width="0.02" stroke-dasharray="0.08 0.06"/>')
    o.append(T('pm_s',nnum,0.5,0.0,2.05,ink,track=0.02))
    bx=adv('pm_s',nnum,0.5,0.02)+0.14
    o.append(f'<rect x="{bx:.3f}" y="1.78" width="{max(3.4-bx,0.3):.3f}" height="0.05" fill="{acc}"/>')
    return ''.join(o)  # 3.4 x ~2.1

def hat_plane(kind,c_main,c_acc,w=2.5):
    s=w/9.7
    o=[side(kind,-w/2,0.5,s,c_main,'solid',paper='none',emb=True)]
    # nnum below
    k='pm_s'; em=0.5
    o.append(T(k,'N12345',em,0,1.05,c_main,anchor='m',track=0.02))
    o.append(f'<rect x="-0.95" y="1.22" width="1.9" height="0.09" fill="{c_acc}"/>')
    return f'<g transform="translate(0,-0.15)">{"".join(o)}</g>'

def hat_patch(kind,c_border,c_main,c_acc):
    W_,H_=4.5,1.85
    o=[f'<rect x="{-W_/2}" y="{-H_/2}" width="{W_}" height="{H_}" rx="0.32" fill="none" stroke="{c_border}" stroke-width="0.11"/>']
    w=2.0; s=w/9.7
    o.append(side(kind,-W_/2+0.35,0.50,s,c_main,'solid',paper='none',emb=True))
    tx=-W_/2+0.35+w+0.30
    o.append(T('pm_s','N12345',0.38,tx,0.02,c_main,track=0.02))
    o.append(f'<rect x="{tx}" y="0.17" width="{adv("pm_s","N12345",0.38,0.02)}" height="0.09" fill="{c_acc}"/>')
    k2='bc_b'; em2=0.24/cap_h(k2)
    o.append(T(k2,'BASED KFDK',em2,tx,0.55,c_main,track=0.05))
    return ''.join(o)
