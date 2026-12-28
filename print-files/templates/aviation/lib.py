import math, re, subprocess
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

import os
FD=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','fonts')+'/'
FONTS={'bc_x':'BarlowCondensed-ExtraBold.ttf','bc_b':'BarlowCondensed-Bold.ttf','bc_s':'BarlowCondensed-SemiBold.ttf',
       'bc_m':'BarlowCondensed-Medium.ttf','bc_r':'BarlowCondensed-Regular.ttf',
       'pm_s':'IBMPlexMono-SemiBold.ttf','pm_b':'IBMPlexMono-Bold.ttf','pm_m':'IBMPlexMono-Medium.ttf','pm_r':'IBMPlexMono-Regular.ttf'}
_cache={}
def font(k):
    if k not in _cache:
        t=TTFont(FD+FONTS[k]); _cache[k]=(t,t.getGlyphSet(),t.getBestCmap(),t['hmtx'],t['head'].unitsPerEm,t['OS/2'].sCapHeight)
    return _cache[k]

def cap_h(k): f=font(k); return f[5]/f[4]   # cap height as fraction of em

def adv(k,s,size,track=0.0):
    t,gs,cm,hm,upem,_=font(k)
    w=0
    for i,ch in enumerate(s):
        g=cm.get(ord(ch)); 
        if g is None: g=cm.get(ord('?'))
        w+=hm[g][0]*size/upem
        if i<len(s)-1: w+=track*size
    return w

def tpath(k,s,size,x=0,y=0,anchor='l',track=0.0,rot=0):
    """text -> svg path d. size=em size (user units). y=baseline."""
    t,gs,cm,hm,upem,_=font(k)
    sc=size/upem
    w=adv(k,s,size,track)
    cx={'l':0,'m':-w/2,'r':-w}[anchor]
    pen=SVGPathPen(gs)
    cur=cx
    ca,sa=math.cos(math.radians(rot)),math.sin(math.radians(rot))
    for ch in s:
        g=cm.get(ord(ch)) or cm.get(ord('?'))
        # glyph local: scale, flip y, translate by cur, then rotate around (0,0), translate to (x,y)
        a,b,c,d,e,f=sc*ca,sc*sa,sc*sa,-sc*ca,0,0
        # matrix for point (gx,gy): X = sc*gx*ca + (-sc*gy)*(-sa)... do manual
        # X = x + ca*(cur+sc*gx) - sa*(-sc*gy)... careful: local coords (u,v)=(cur+sc*gx, -sc*gy); rot: X=x+ca*u - sa*v ; Y=y+sa*u+ca*v
        # => X = x + ca*cur + sc*ca*gx + sc*sa*gy ; Y = y + sa*cur + sc*sa*gx - sc*ca*gy
        m=(sc*ca, sc*sa, sc*sa, -sc*ca, x+ca*cur, y+sa*cur)
        tp=TransformPen(pen,m)
        gs[g].draw(tp)
        cur+=hm[g][0]*sc+track*size
    return pen.getCommands()

def T(k,s,size,x,y,fill,anchor='l',track=0.0,rot=0,extra=''):
    return f'<path d="{tpath(k,s,size,x,y,anchor,track,rot)}" fill="{fill}" {extra}/>'

def arc_text(k,s,size,cx,cy,r,center_deg,fill,track=0.0,inside=False):
    """Set text along circle; center_deg measured clockwise from top (0=top). outside: baseline on radius r, letters upright facing out (top arc). inside=True: for bottom arc readable left->right (baseline at r, letters facing in)."""
    t,gs,cm,hm,upem,_=font(k)
    sc=size/upem
    w=adv(k,s,size,track)
    out=[]
    # angular width
    total_ang=w/r  # radians
    if not inside:
        a0=math.radians(center_deg)-total_ang/2   # start angle (clockwise from top)
        cur=0
        for ch in s:
            g=cm.get(ord(ch)) or cm.get(ord('?'))
            aw=hm[g][0]*sc
            mid=cur+aw/2
            ang=a0+mid/r
            px=cx+r*math.sin(ang); py=cy-r*math.cos(ang)
            rot=math.degrees(ang)
            out.append(T(k,ch,size,px,py,fill,anchor='m',rot=rot))
            cur+=aw+track*size
    else:
        a0=math.radians(center_deg)+total_ang/2   # text runs counter-clockwise in angle as we go left->right at bottom
        cur=0
        for ch in s:
            g=cm.get(ord(ch)) or cm.get(ord('?'))
            aw=hm[g][0]*sc
            mid=cur+aw/2
            ang=a0-mid/r
            px=cx+r*math.sin(ang); py=cy-r*math.cos(ang)
            rot=math.degrees(ang)+180
            out.append(T(k,ch,size,px,py,fill,anchor='m',rot=rot))
            cur+=aw+track*size
    return ''.join(out)

def render(svgfile,pngfile,w=1200):
    subprocess.run(['node',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','render.js'),svgfile,pngfile,str(w)],check=True,env=dict(os.environ,NODE_PATH=os.environ.get('NODE_PATH','/workspace/aviation-merch/work/node_modules')))

NAVY='#1E2C4A'; KHAKI='#B3AB8B'; IVORY='#FFF4D9'; ORANGE='#E25C27'
