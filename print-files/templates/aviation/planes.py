# Generic single-engine piston planes, hand-constructed. Side views in a 10-unit-long, y-up space.
def _g(inner,x,y,s,flip=False):
    # place: translate to (x,y) = svg position of ground-line start (x of tail end, y of ground), scale s, y flipped
    return f'<g transform="translate({x},{y}) scale({s},{-s})">{inner}</g>'

def side(kind,x,y,s,ink,mode='line',paper=None,sw=0.055,win_knock=False,emb=False,halo=0.0):
    """kind 'high' or 'low'. mode 'solid' = silhouette; 'line' = outline drawing with details.
    (x,y)=svg coords of tail-end ground point. s=px-per-unit. paper=fill colour for 'knockout' areas (garment colour)."""
    paper=paper or 'none'
    if kind=='high':
        fus='M0.40,2.28 L3.60,2.55 C3.90,2.66 4.20,2.98 4.60,3.02 L6.50,3.02 C6.90,3.02 7.35,2.70 7.95,2.26 L8.25,2.12 C8.90,2.08 9.45,1.98 9.70,1.88 L9.70,1.14 C9.30,1.10 8.70,1.06 8.20,1.04 C7.40,0.98 6.60,0.98 5.50,1.04 C4.60,1.10 3.60,1.50 2.60,1.86 L0.40,2.06 Z'
        fin='M1.85,2.48 L1.08,4.12 L0.52,4.12 L0.30,2.30 Z'
        wing='M4.45,3.07 C4.75,3.30 7.00,3.33 7.55,3.10 C7.05,2.90 4.85,2.92 4.45,3.07 Z'
        strut=[(6.50,1.72,6.00,3.06)]
        win='M4.40,2.24 C4.55,2.50 4.65,2.72 4.82,2.88 L6.48,2.88 C6.88,2.88 7.30,2.62 7.78,2.24 Z'
        door=[(6.05,2.22,6.05,2.88)]
        gear=[(5.30,1.08,5.62,0.30),(8.55,1.06,8.80,0.28)]
        wheels=[(5.62,0.27,0.27),(8.80,0.25,0.25)]
        stab='M0.25,2.18 L1.9,2.36 L1.9,2.44 L0.25,2.30 Z'
    else:
        fus='M0.40,2.26 L3.40,2.32 C3.80,2.38 4.20,2.74 4.52,2.98 C4.95,3.24 5.85,3.24 6.20,2.92 C6.55,2.62 6.95,2.22 7.35,2.12 L9.00,2.00 C9.45,1.98 9.70,1.92 9.70,1.78 L9.70,1.16 C9.60,1.04 9.40,1.00 9.00,0.98 L7.40,0.94 C6.40,0.92 5.40,0.92 4.60,0.98 C3.60,1.08 2.60,1.52 1.80,1.82 L0.40,2.02 Z'
        fin='M1.95,2.14 L1.18,3.98 L0.62,3.98 L0.38,2.06 Z'
        wing='M4.40,1.04 C4.75,1.22 7.00,1.22 7.60,1.04 C7.00,0.86 4.80,0.86 4.40,1.04 Z'
        strut=[]
        win='M4.70,2.34 C4.90,2.66 5.30,2.98 5.85,2.96 C6.25,2.88 6.60,2.55 6.98,2.26 Z'
        door=[]
        gear=[(5.65,1.00,5.72,0.30),(8.40,0.96,8.50,0.28)]
        wheels=[(5.72,0.26,0.26),(8.50,0.24,0.24)]
        stab='M0.25,2.12 L1.9,2.22 L1.9,2.30 L0.25,2.24 Z'
    # spinner + prop
    spin='M9.70,1.22 C9.95,1.28 10.15,1.42 10.18,1.50 C10.15,1.58 9.95,1.72 9.70,1.78 Z'
    prop='M9.80,0.72 C9.84,0.68 9.92,0.68 9.96,0.72 L9.94,2.30 C9.92,2.34 9.84,2.34 9.80,2.30 Z'
    if kind=='low': prop='M9.80,0.72 C9.84,0.68 9.92,0.68 9.96,0.72 L9.94,2.30 C9.92,2.34 9.84,2.34 9.80,2.30 Z'
    parts=[]
    if mode=='solid':
        swd=halo if halo else 0.03
        st=f'fill="{ink}" stroke="{ink}" stroke-width="{swd}" stroke-linejoin="round"'
        gw=0.20 if emb else 0.10
        if emb:
            prop='M9.78,0.70 L9.98,0.70 L9.96,2.32 L9.80,2.32 Z'
        parts.append(f'<path d="{fus}" {st}/><path d="{fin}" {st}/><path d="{spin}" {st}/><path d="{prop}" {st}/><path d="{stab}" {st}/>')
        if kind=='high':
            if not halo:
                parts.append(f'<path d="M6.50,1.72 L6.00,3.0" stroke="{paper}" stroke-width="{0.40 if emb else 0.26}" stroke-linecap="butt" fill="none"/>')
            parts.append(f'<path d="M6.50,1.72 L6.00,3.0" stroke="{ink}" stroke-width="{0.20 if emb else 0.10}" stroke-linecap="round" fill="none"/>')
            if not halo:
                parts.append(f'<path d="{wing}" fill="{ink}" stroke="{paper}" stroke-width="{0.34 if emb else 0.12}" stroke-linejoin="round" paint-order="stroke"/>')
            parts.append(f'<path d="{wing}" fill="{ink}" stroke="{ink}" stroke-width="{halo if halo else 0}" stroke-linejoin="round"/>')
        else:
            if not halo:
                parts.append(f'<path d="{wing}" fill="{ink}" stroke="{paper}" stroke-width="{0.34 if emb else 0.12}" stroke-linejoin="round" paint-order="stroke"/>')
            parts.append(f'<path d="{wing}" fill="{ink}" stroke="{ink}" stroke-width="{halo if halo else 0}" stroke-linejoin="round"/>')
        for a,b,c,d in gear:
            parts.append(f'<path d="M{a},{b} L{c},{d}" stroke="{ink}" stroke-width="{gw+(halo if halo else 0)}" stroke-linecap="round" fill="none"/>')
        for cx,cy,r in wheels:
            rr=r*(1.15 if emb else 1.0)
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="{rr}" fill="{ink}" stroke="{ink}" stroke-width="{halo if halo else 0}"/>')
        if win_knock:
            parts.append(f'<path d="{win}" fill="{paper}" stroke="none"/>')
    else:
        st=f'fill="{paper}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"'
        parts.append(f'<path d="{fin}" {st}/><path d="{stab}" {st}/>')
        for a,b,c,d in gear:
            parts.append(f'<path d="M{a},{b} L{c},{d}" stroke="{ink}" stroke-width="{sw*1.6}" stroke-linecap="round" fill="none"/>')
        for cx,cy,r in wheels:
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" {st}/><circle cx="{cx}" cy="{cy}" r="{r*0.38}" fill="{ink}"/>')
        parts.append(f'<path d="{fus}" {st}/>')
        parts.append(f'<path d="{win}" fill="{ink}" fill-opacity="0.18" stroke="{ink}" stroke-width="{sw*0.8}" stroke-linejoin="round"/>')
        for a,b,c,d in door:
            parts.append(f'<path d="M{a},{b} L{c},{d}" stroke="{ink}" stroke-width="{sw*0.7}" fill="none"/>')
        parts.append(f'<path d="{wing}" {st}/>')
        for a,b,c,d in strut:
            parts.append(f'<path d="M{a},{b} L{c},{d}" stroke="{ink}" stroke-width="{sw*1.5}" stroke-linecap="round" fill="none"/>')
        parts.append(f'<path d="{spin}" {st}/><path d="{prop}" fill="{ink}" stroke="{ink}" stroke-width="0.02"/>')
        # cowl line + panel lines
        parts.append(f'<path d="M8.75,1.08 L8.78,2.05" stroke="{ink}" stroke-width="{sw*0.6}" fill="none"/>')
        rx=0.95 if kind=='high' else 1.0
        parts.append(f'<path d="M0.42,2.25 L{rx+0.1},{3.9 if kind=="low" else 3.95}" stroke="{ink}" stroke-width="{sw*0.55}" fill="none"/>')
    return _g(''.join(parts),x,y,s)

def plan(kind,x,y,s,ink,mode='line',paper=None,sw=0.055):
    """Top view, nose up. units: length 10 (nose y=0 → tail y=10, svg y-down). x,y = svg coords of nose centre. s px/unit."""
    paper=paper or 'none'
    span = 13.0 if kind=='high' else 12.2
    hs=span/2
    # fuselage: nose to tail, symmetrical
    fus='M0,0.15 C0.55,0.15 0.78,0.55 0.78,1.3 L0.80,3.2 C0.80,3.9 0.72,4.2 0.62,4.9 L0.34,9.6 C0.30,9.9 -0.30,9.9 -0.34,9.6 L-0.62,4.9 C-0.72,4.2 -0.80,3.9 -0.80,3.2 L-0.78,1.3 C-0.78,0.55 -0.55,0.15 0,0.15 Z'
    if kind=='high':
        wing=f'M-0.8,3.0 L-{hs-0.35},3.0 C-{hs},3.0 -{hs},3.05 -{hs},3.3 L-{hs},4.7 C-{hs},4.95 -{hs-0.1},5.0 -{hs-0.35},5.0 L-0.8,5.0 L0.8,5.0 L{hs-0.35},5.0 C{hs-0.1},5.0 {hs},4.95 {hs},4.7 L{hs},3.3 C{hs},3.05 {hs},3.0 {hs-0.35},3.0 L0.8,3.0 Z'
        flap_y=4.2
        struts=[(0.8,4.3,3.4,3.55),(0.8,4.3,3.4,4.5),(-0.8,4.3,-3.4,3.55),(-0.8,4.3,-3.4,4.5)]
    else:
        wing=f'M-0.75,3.7 L-{hs-0.3},4.15 C-{hs},4.2 -{hs},4.25 -{hs},4.45 L-{hs},5.2 C-{hs},5.45 -{hs-0.1},5.5 -{hs-0.35},5.45 L-0.75,5.3 L0.75,5.3 L{hs-0.35},5.45 C{hs-0.1},5.5 {hs},5.45 {hs},5.2 L{hs},4.45 C{hs},4.25 {hs},4.2 {hs-0.3},4.15 L0.75,3.7 Z'
        flap_y=4.9
        struts=[]
    tail='M-0.35,8.35 L-2.6,8.55 C-2.75,8.56 -2.8,8.6 -2.8,8.75 L-2.8,9.35 C-2.8,9.5 -2.7,9.55 -2.55,9.5 L-0.35,9.35 L0.35,9.35 L2.55,9.5 C2.7,9.55 2.8,9.5 2.8,9.35 L2.8,8.75 C2.8,8.6 2.75,8.56 2.6,8.55 L0.35,8.35 Z'
    prop='M-1.15,-0.05 C-1.15,-0.12 -1.05,-0.15 -0.9,-0.15 L0.9,-0.15 C1.05,-0.15 1.15,-0.12 1.15,-0.05 C1.15,0.02 1.05,0.05 0.9,0.05 L-0.9,0.05 C-1.05,0.05 -1.15,0.02 -1.15,-0.05 Z'
    parts=[]
    if mode=='solid':
        st=f'fill="{ink}" stroke="{ink}" stroke-width="0.04" stroke-linejoin="round"'
        parts.append(f'<path d="{wing}" {st}/><path d="{tail}" {st}/><path d="{fus}" {st}/><path d="{prop}" {st}/>')
    else:
        st=f'fill="{paper}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"'
        parts.append(f'<path d="{tail}" {st}/><path d="{wing}" {st}/><path d="{fus}" {st}/>')
        # flap/aileron lines
        parts.append(f'<path d="M-{hs-0.15},{flap_y+0.55} L-0.8,{flap_y+0.55} M0.8,{flap_y+0.55} L{hs-0.15},{flap_y+0.55}" stroke="{ink}" stroke-width="{sw*0.6}" fill="none"/>')
        for a,b,c,d in struts:
            parts.append(f'<path d="M{a},{b} L{c},{d}" stroke="{ink}" stroke-width="{sw*0.9}" fill="none" stroke-linecap="round"/>')
        parts.append(f'<path d="M0,3.2 C0.55,3.2 0.55,4.3 0,4.4 C-0.55,4.3 -0.55,3.2 0,3.2Z" fill="{ink}" fill-opacity="0.18" stroke="{ink}" stroke-width="{sw*0.7}"/>')
        parts.append(f'<path d="{prop}" fill="{ink}"/>')
    return f'<g transform="translate({x},{y}) scale({s},{s})">{"".join(parts)}</g>'
