# Flat garment mockups. All geometry in INCHES (1 unit = 1 in), placed by a transform scale S.
# Origin x=0 at centre line, y=0 at shoulder/neck seam line (top of shoulder at neck).
import math
def _mirror(pts):  # list of ('M'|'L'|'C', coords...) not used
    pass

def shade(hexc,f):
    h=hexc.lstrip('#'); r,g,b=[int(h[i:i+2],16) for i in (0,2,4)]
    if f<0: r,g,b=[int(c*(1+f)) for c in (r,g,b)]
    else: r,g,b=[int(c+(255-c)*f) for c in (r,g,b)]
    return '#%02X%02X%02X'%(r,g,b)

def tee(view,fill,x,y,S,art=''):
    """returns svg group; art is svg string in inches, placed in garment coords (origin: centre, shoulder-neck seam y=0)."""
    line=shade(fill,-0.28); seam=shade(fill,-0.16)
    # left half points, mirrored for right
    L=[(-3.9,0.0),(-9.3,1.55),(-13.4,7.0),(-10.95,9.55),(-9.95,8.35),(-10.05,27.4),(-9.9,28.0)]
    def side_pts(sg): return [(sg*px,py) for px,py in L]
    l=side_pts(-1+0)  # placeholder
    pl=[(-3.9,0.0),(-9.3,1.55),(-13.4,7.0),(-10.95,9.55),(-9.95,8.35),(-10.05,27.5),(-9.95,28.0)]
    pr=[(-px,py) for px,py in pl]
    depth=2.7 if view=='front' else 0.95
    # body path: start left neck, around
    d=(f'M{pl[0][0]},{pl[0][1]} L{pl[1][0]},{pl[1][1]} L{pl[2][0]},{pl[2][1]} L{pl[3][0]},{pl[3][1]} L{pl[4][0]},{pl[4][1]} '
       f'L{pl[5][0]},{pl[5][1]} C{pl[5][0]},{pl[5][1]+0.4} {pl[6][0]+0.1},{pl[6][1]-0.1} {pl[6][0]+0.3},{pl[6][1]} '
       f'L{pr[6][0]-0.3},{pr[6][1]} C{pr[6][0]-0.1},{pr[6][1]-0.1} {pr[5][0]},{pr[5][1]+0.4} {pr[5][0]},{pr[5][1]} '
       f'L{pr[4][0]},{pr[4][1]} L{pr[3][0]},{pr[3][1]} L{pr[2][0]},{pr[2][1]} L{pr[1][0]},{pr[1][1]} L{pr[0][0]},{pr[0][1]} '
       f'C{pr[0][0]-0.3},{depth*0.55} {pr[0][0]-1.3},{depth} 0,{depth} C{pl[0][0]+1.3},{depth} {pl[0][0]+0.3},{depth*0.55} {pl[0][0]},{pl[0][1]} Z')
    out=[f'<g transform="translate({x},{y}) scale({S})">']
    # soft ground shadow
    out.append(f'<path d="{d}" fill="#000" fill-opacity="0.07" transform="translate(0.35,0.45)"/>')
    out.append(f'<path d="{d}" fill="{fill}" stroke="{line}" stroke-width="0.09" stroke-linejoin="round"/>')
    # sleeve seams, hem stitch
    out.append(f'<path d="M{pl[1][0]},{pl[1][1]} C{pl[1][0]-0.2},{pl[1][1]+3} {pl[4][0]-0.1},{pl[4][1]-3} {pl[4][0]},{pl[4][1]} M{pr[1][0]},{pr[1][1]} C{pr[1][0]+0.2},{pr[1][1]+3} {pr[4][0]+0.1},{pr[4][1]-3} {pr[4][0]},{pr[4][1]}" stroke="{seam}" stroke-width="0.07" fill="none"/>')
    out.append(f'<path d="M{pl[3][0]+0.35},{pl[3][1]-0.55} L{pl[2][0]+0.55},{pl[2][1]+0.15} M{pr[3][0]-0.35},{pr[3][1]-0.55} L{pr[2][0]-0.55},{pr[2][1]+0.15}" stroke="{seam}" stroke-width="0.06" fill="none" stroke-dasharray="0.25 0.18"/>')
    out.append(f'<path d="M{pl[6][0]+0.4},27.25 L{pr[6][0]-0.4},27.25" stroke="{seam}" stroke-width="0.06" fill="none" stroke-dasharray="0.25 0.18"/>')
    # collar rib
    cd=depth+0.55
    if view=='front':
        out.append(f'<path d="M-4.15,-0.05 C-3.5,{depth+0.9} 3.5,{depth+0.9} 4.15,-0.05 L3.7,-0.02 C3.2,{depth+0.1} -3.2,{depth+0.1} -3.7,-0.02 Z" fill="{shade(fill,-0.08)}" stroke="{line}" stroke-width="0.07" stroke-linejoin="round"/>')
    else:
        out.append(f'<path d="M-4.15,-0.05 C-3.5,{depth+0.65} 3.5,{depth+0.65} 4.15,-0.05 L3.7,-0.02 C3.2,{depth-0.0} -3.2,{depth-0.0} -3.7,-0.02 Z" fill="{shade(fill,-0.08)}" stroke="{line}" stroke-width="0.07" stroke-linejoin="round"/>')
        out.append(f'<path d="M-2.2,{depth+0.6} L2.2,{depth+0.6}" stroke="{seam}" stroke-width="0.05" stroke-dasharray="0.2 0.15" fill="none"/>')
    out.append(art)
    out.append('</g>')
    return ''.join(out)

def hoodie(view,fill,x,y,S,art='',lining=None):
    line=shade(fill,-0.28); seam=shade(fill,-0.15); dark=shade(fill,-0.10)
    lining=lining or shade(fill,-0.22)
    out=[f'<g transform="translate({x},{y}) scale({S})">']
    # sleeves
    def sleeve(sg):
        p=lambda px,py:(sg*px,py)
        a=p(-10.4,1.4); b=p(-20.6,24.6); c=p(-16.6,25.5); d=p(-11.8,10.0)
        c1=p(-15.0,3.0); c2=p(-19.2,10.5); c3=p(-16.2,19.0); c4=p(-13.2,14.0)
        return (f'M{a[0]},{a[1]} C{c1[0]},{c1[1]} {c2[0]},{c2[1]} {b[0]},{b[1]} '
                f'L{c[0]},{c[1]} C{c3[0]},{c3[1]} {c4[0]},{c4[1]} {d[0]},{d[1]} Z')
    # body
    body=('M-5.2,0.2 L-10.2,1.3 L-11.7,9.5 L-11.9,26.2 C-11.9,27.2 -11.5,27.6 -11.0,27.7 L11.0,27.7 C11.5,27.6 11.9,27.2 11.9,26.2 L11.7,9.5 L10.2,1.3 L5.2,0.2 '
          f'C3.5,{2.8 if view=="front" else 1.6} -3.5,{2.8 if view=="front" else 1.6} -5.2,0.2 Z')
    # hood
    if view=='front':
        hood_back='M-6.4,2.2 C-8.2,-3.0 -6.6,-8.6 0,-8.8 C6.6,-8.6 8.2,-3.0 6.4,2.2 Z'
    else:
        hood_back='M-6.6,2.0 C-8.6,-3.2 -6.8,-8.8 0,-9.0 C6.8,-8.8 8.6,-3.2 6.6,2.0 C3.8,3.6 -3.8,3.6 -6.6,2.0 Z'
    sh=f'fill="#000" fill-opacity="0.07" transform="translate(0.35,0.45)"'
    out.append(f'<path d="{sleeve(-1)}" {sh}/><path d="{sleeve(1)}" {sh}/><path d="{body}" {sh}/>')
    out.append(f'<path d="{hood_back}" fill="{dark if view=="front" else fill}" stroke="{line}" stroke-width="0.09" stroke-linejoin="round"/>')
    out.append(f'<path d="{sleeve(-1)}" fill="{fill}" stroke="{line}" stroke-width="0.09" stroke-linejoin="round"/><path d="{sleeve(1)}" fill="{fill}" stroke="{line}" stroke-width="0.09" stroke-linejoin="round"/>')
    out.append(f'<path d="{body}" fill="{fill}" stroke="{line}" stroke-width="0.09" stroke-linejoin="round"/>')
    # cuffs (rib) and waistband
    for sg in (-1,1):
        cx0,cy0=sg*20.6,24.6; cx1,cy1=sg*16.6,25.5
        # cuff band
        out.append(f'<path d="M{sg*20.4},22.9 L{sg*16.4},23.8 L{cx1},{cy1} L{cx0},{cy0} Z" fill="{dark}" stroke="{line}" stroke-width="0.07" stroke-linejoin="round"/>')
    out.append(f'<path d="M-11.9,25.0 L11.9,25.0 L11.9,26.2 C11.9,27.2 11.5,27.6 11.0,27.7 L-11.0,27.7 C-11.5,27.6 -11.9,27.2 -11.9,26.2 Z" fill="{dark}" stroke="{line}" stroke-width="0.07" stroke-linejoin="round"/>')
    if view=='front':
        # hood opening (lining) + hood front ring
        out.append(f'<path d="M-5.2,0.2 C-6.4,-3.0 -4.6,-7.2 0,-7.3 C4.6,-7.2 6.4,-3.0 5.2,0.2 C3.5,2.8 -3.5,2.8 -5.2,0.2 Z" fill="{lining}" stroke="{line}" stroke-width="0.08" stroke-linejoin="round"/>')
        out.append(f'<path d="M-4.9,0.3 C-5.8,-2.9 -4.2,-6.6 0,-6.7 C4.2,-6.6 5.8,-2.9 4.9,0.3" fill="none" stroke="{seam}" stroke-width="0.06"/>')
        # drawstrings
        for sg in (-1,1):
            out.append(f'<path d="M{sg*1.2},2.4 C{sg*1.3},5 {sg*1.1},7 {sg*1.2},9.2" stroke="{shade(fill,0.35) if sum(int(fill[i:i+2],16) for i in (1,3,5))<400 else shade(fill,-0.30)}" stroke-width="0.22" fill="none" stroke-linecap="round"/>')
            out.append(f'<circle cx="{sg*1.2}" cy="9.4" r="0.18" fill="{shade(fill,-0.35)}"/>')
        # kangaroo pocket
        out.append(f'<path d="M-7.6,15.2 L7.6,15.2 L9.0,25.0 L-9.0,25.0 Z" fill="none" stroke="{seam}" stroke-width="0.09" stroke-linejoin="round"/>')
        out.append(f'<path d="M-7.6,15.2 L-5.9,19.4 M7.6,15.2 L5.9,19.4" stroke="{seam}" stroke-width="0.07" fill="none"/>')
    else:
        out.append(f'<path d="M-6.0,2.0 C-3,4 3,4 6.0,2.0" fill="none" stroke="{seam}" stroke-width="0.07"/>')
        out.append(f'<path d="M0,-8.9 C-0.2,-4 -0.2,0 0,3.3" fill="none" stroke="{seam}" stroke-width="0.06"/>')
        out.append(f'<path d="M-8.2,-3 C-6.5,-6.6 -3.4,-8.4 0,-8.6" fill="none" stroke="{seam}" stroke-width="0.05" stroke-dasharray="0.2 0.15"/>')
    out.append(art)
    out.append('</g>')
    return ''.join(out)

def dad_hat(fill,x,y,S,art='',eyelet=None):
    """front view dad hat. art in inches, origin = centre of front panel at crown base, y up negative."""
    line=shade(fill,-0.30); dk=shade(fill,-0.12); lt=shade(fill,0.10)
    o=[f'<g transform="translate({x},{y}) scale({S})">']
    crown='M-3.55,0.15 C-3.75,-1.2 -3.5,-3.0 -1.9,-3.45 C-0.8,-3.7 0.8,-3.7 1.9,-3.45 C3.5,-3.0 3.75,-1.2 3.55,0.15 C2.2,0.7 -2.2,0.7 -3.55,0.15 Z'
    bill='M-3.62,0.05 C-4.3,0.35 -4.3,1.0 -3.3,1.4 C-1.8,1.95 1.8,1.95 3.3,1.4 C4.3,1.0 4.3,0.35 3.62,0.05 C2.2,0.6 -2.2,0.6 -3.62,0.05 Z'
    o.append(f'<path d="{crown} {bill}" fill="#000" fill-opacity="0.07" transform="translate(0.1,0.12)"/>')
    o.append(f'<path d="{bill}" fill="{dk}" stroke="{line}" stroke-width="0.05" stroke-linejoin="round"/>')
    o.append(f'<path d="M-3.4,0.5 C-1.8,1.0 1.8,1.0 3.4,0.5" fill="none" stroke="{line}" stroke-width="0.03" stroke-dasharray="0.12 0.1" opacity="0.8"/>')
    o.append(f'<path d="{crown}" fill="{fill}" stroke="{line}" stroke-width="0.05" stroke-linejoin="round"/>')
    # panel seams (centre seam subtle) + sweatband peeking
    o.append(f'<path d="M-0.02,-4.18 C-0.05,-2 -0.05,-0.8 0,0.6" fill="none" stroke="{line}" stroke-width="0.025" opacity="0.35"/>')
    o.append(f'<path d="M-3.45,-0.15 C-2.2,0.4 2.2,0.4 3.45,-0.15" fill="none" stroke="{line}" stroke-width="0.03" opacity="0.5"/>')
    # eyelets
    for sx in (-1,1):
        o.append(f'<circle cx="{sx*3.1}" cy="-1.7" r="0.07" fill="{shade(fill,-0.35)}"/>')
    o.append(art)
    o.append('</g>')
    return ''.join(o)

def trucker_hat(front,mesh,billc,x,y,S,art=''):
    line=shade(front,-0.35); 
    o=[f'<g transform="translate({x},{y}) scale({S})">']
    left='M-3.75,0.1 C-4.0,-1.2 -3.8,-3.0 -2.9,-3.5 L-2.6,-0.1 Z'
    right='M3.75,0.1 C4.0,-1.2 3.8,-3.0 2.9,-3.5 L2.6,-0.1 Z'
    panel='M-3.35,0.2 C-3.6,-1.2 -3.55,-2.6 -3.2,-3.15 C-2.0,-4.05 2.0,-4.05 3.2,-3.15 C3.55,-2.6 3.6,-1.2 3.35,0.2 C1.7,0.7 -1.7,0.7 -3.35,0.2 Z'
    bill='M-3.8,0.05 C-4.5,0.4 -4.4,1.05 -3.3,1.5 C-1.9,2.05 1.9,2.05 3.3,1.5 C4.4,1.05 4.5,0.4 3.8,0.05 C2.3,0.6 -2.3,0.6 -3.8,0.05 Z'
    o.append(f'<path d="{bill} {panel}" fill="#000" fill-opacity="0.07" transform="translate(0.1,0.12)"/>')
    o.append(f'<path d="{bill}" fill="{billc}" stroke="{shade(billc,-0.30)}" stroke-width="0.05" stroke-linejoin="round"/>')
    o.append(f'<path d="M-3.55,0.5 C-1.9,1.05 1.9,1.05 3.55,0.5" fill="none" stroke="{shade(billc,-0.30)}" stroke-width="0.03" stroke-dasharray="0.12 0.1" opacity="0.8"/>')
    o.append(f'<path d="M-3.78,0.1 C-4.05,-1.3 -3.85,-2.7 -3.3,-3.2 L-3.3,0.25 Z" fill="{mesh}" stroke="{shade(mesh,-0.35)}" stroke-width="0.04"/>')
    o.append(f'<path d="M3.78,0.1 C4.05,-1.3 3.85,-2.7 3.3,-3.2 L3.3,0.25 Z" fill="{mesh}" stroke="{shade(mesh,-0.35)}" stroke-width="0.04"/>')
    # mesh dots
    for sg in (-1,1):
        for i in range(5):
            for j in range(2):
                px=sg*(3.5+0.1*j); py=-0.4-0.6*i
                o.append(f'<circle cx="{px - sg*0.12*(i/4)}" cy="{py}" r="0.025" fill="{shade(mesh,-0.4)}" opacity="0.55"/>')
    o.append(f'<path d="{panel}" fill="{front}" stroke="{line}" stroke-width="0.05" stroke-linejoin="round"/>')
    o.append(f'<path d="M-3.1,-0.05 C-1.7,0.45 1.7,0.45 3.1,-0.05" fill="none" stroke="{line}" stroke-width="0.03" opacity="0.5"/>')
    o.append(art)
    o.append('</g>')
    return ''.join(o)
