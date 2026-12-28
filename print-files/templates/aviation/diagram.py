import re, json, os
SRC=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data','fdk_apd.svg')
_s=open(SRC).read()
_di=_s.find('</defs>')+7
_head=_s[:_di]; _body0=_s[_di:].replace('</svg>','')
CLIPS=''.join(re.findall(r'<clipPath.*?</clipPath>',_head,re.S))
GRAY='rgb(81.199646%, 81.199646%, 81.199646%)'; GRAY_MIL='rgb(90.196228%, 90.196228%, 90.196228%)'; PAVEMENT_GREYS=(GRAY,GRAY_MIL)   # civilian ~81.2% / military ~90.2% pavement grey
BLACK='rgb(0%, 0%, 0%)'
RW1=(161718); RW2=(161886)   # 12/30 , 05/23 positions in original body
def _filter(pred):
    def f(m):
        a=m.group(1); pos=m.start()
        fill=(re.search(r'fill="([^"]*)"',a) or [0,None])[1]
        return m.group(0) if pred(pos,fill,a) else ''
    b=re.sub(r'<path ([^>]*?)/>',f,_body0)
    b=re.sub(r'<use [^>]*/>','',b)
    return b
def _recolor(b,rgb,col):
    return b.replace(f'fill="{rgb}"',f'fill="{col}"')
taxi=_filter(lambda p,fl,a: fl in PAVEMENT_GREYS)
bldg=_filter(lambda p,fl,a: fl==BLACK and 156000<=p<161700)
rwy30=_filter(lambda p,fl,a: fl==BLACK and p==RW1)
rwy23=_filter(lambda p,fl,a: fl==BLACK and p==RW2)
X0,Y0,W,H=21,110,331,432   # content bbox in svg units

def group(tx,ty,w_in,c_taxi,c_bldg,c_rwy,rwy_extra=''):
    sc=w_in/W
    t=taxi
    for _g in PAVEMENT_GREYS: t=_recolor(t,_g,c_taxi)
    b=_recolor(bldg,BLACK,c_bldg)
    r1=_recolor(rwy30,BLACK,c_rwy); r2=_recolor(rwy23,BLACK,c_rwy)
    return (f'<defs>{CLIPS}</defs><g transform="translate({tx - X0*sc},{ty - Y0*sc}) scale({sc})">{t}{b}{r1}{r2}</g>'), sc

def raw(which):
    body={'taxi':taxi,'bldg':bldg,'r30':rwy30,'r23':rwy23}[which]
    return f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="387.36" height="594" viewBox="0 0 387.36 594"><defs>{CLIPS}</defs>{body}</svg>'
if __name__=='__main__':
    for k in ('r30','r23'):
        open(f'dg_{k}.svg','w').write(raw(k))
