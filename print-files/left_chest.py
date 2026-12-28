"""Left-chest "MIDCAP AVIATION" front print for personalized tees and hoodies.

Dec 15, 2026 (Jeremy, final): use the ONE-LINE BOLD left-chest mark from ads/front-mark-v2/, 4.5 in wide:
  Navy garments: left-chest-mark-line-bold_dark-garment.png/.svg  (Khaki #B3AB8B)
  Sand garments: left-chest-mark-line-bold_light-garment.png/.svg (True Navy #1E2C4A)
One line, IBM Plex Mono Bold. The PNG is 1380 x 118 px at 300 DPI (4.60 x 0.394 in canvas,
ink about 4.46 x 0.32 in), transparent RGBA with sRGB profile: full resolution for a left-chest print, so no re-render is needed.
The earlier placeholder wordmark, the single-line front-mark-preview files and the stacked mark are no longer used.

Top padding: the source canvas has about 0.04 in transparent padding. The delivered files are cropped to the ink box
so the top of the file is the top of the mark, and placing the file top at
3.75 in below the collar puts the top of the mark there.
"""
import os, re, shutil
HERE=os.path.dirname(os.path.abspath(__file__))
SRC=os.path.join(os.path.dirname(HERE),'ads','front-mark-v2')
MARK={'dark':'left-chest-mark-line-bold_dark-garment',    # dark garment (Navy) -> Khaki ink
      'light':'left-chest-mark-line-bold_light-garment'}  # light garment (Sand) -> True Navy ink
MARGIN_IN=0.0   # crop exactly to the ink box: file top = top of the mark
DPI=300
SOURCE_NOTE='One-line bold MIDCAP AVIATION left-chest mark (ads/front-mark-v2)'

def ink_name(ink_mode):
    return 'khaki' if ink_mode=='dark' else 'navy'

def file_tag(ink_mode):
    return 'dark-garment' if ink_mode=='dark' else 'light-garment'

def write_mark(base, ink_mode):
    """Write base+'.png' and base+'.svg' (cropped to the mark). Returns (png, svg, (w_in, h_in), top_pad_in)."""
    from PIL import Image, ImageCms
    name=MARK[ink_mode]
    src_png=os.path.join(SRC,name+'.png'); src_svg=os.path.join(SRC,name+'.svg')
    im=Image.open(src_png).convert('RGBA')
    bb=im.getchannel('A').point(lambda v:255 if v>8 else 0).getbbox()
    m=round(MARGIN_IN*DPI)
    x0=max(0,bb[0]-m); y0=max(0,bb[1]-m); x1=min(im.width,bb[2]+m); y1=min(im.height,bb[3]+m)
    crop=im.crop((x0,y0,x1,y1))
    icc=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    os.makedirs(os.path.dirname(os.path.abspath(base)),exist_ok=True)
    crop.save(base+'.png',dpi=(DPI,DPI),icc_profile=icc,optimize=True)
    svg=open(src_svg).read()
    vx0=x0/DPI; vy0=y0/DPI; vw=(x1-x0)/DPI; vh=(y1-y0)/DPI
    svg=re.sub(r'viewBox="[^"]*"',f'viewBox="{vx0:.4f} {vy0:.4f} {vw:.4f} {vh:.4f}"',svg,count=1)
    svg=re.sub(r'(<svg[^>]*?)\swidth="[^"]*"',lambda mm: mm.group(1)+f' width="{round(vw*DPI)}"',svg,count=1)
    svg=re.sub(r'(<svg[^>]*?)\sheight="[^"]*"',lambda mm: mm.group(1)+f' height="{round(vh*DPI)}"',svg,count=1)
    open(base+'.svg','w').write(svg)
    # remaining top padding of the delivered file (margin above ink)
    top_pad=(bb[1]-y0)/DPI
    return base+'.png', base+'.svg', (vw,vh), top_pad

if __name__=='__main__':
    import sys
    out=sys.argv[1] if len(sys.argv)>1 else os.path.join(HERE,'front-mark')
    for m in ('dark','light'):
        print(write_mark(os.path.join(out,f'midcap-aviation_left-chest-line-bold_{file_tag(m)}'),m))
