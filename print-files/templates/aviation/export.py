"""SVG (units = inches) -> print-ready PNG: transparent, sRGB profile, 300 DPI metadata."""
import os, subprocess, tempfile, io
from PIL import Image, ImageCms
DPI=300
_HERE=os.path.dirname(os.path.abspath(__file__))
def svg_doc(inner, w_in, h_in, ox=0.0, oy=0.0, bg=None):
    """Wrap inch-unit art in a canvas w_in x h_in (inches); art origin placed at (ox,oy) inches from top-left."""
    px_w,px_h=round(w_in*DPI),round(h_in*DPI)
    rect=f'<rect width="{w_in}" height="{h_in}" fill="{bg}"/>' if bg else ''
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{px_w}" height="{px_h}" viewBox="0 0 {w_in} {h_in}">'
            f'{rect}<g transform="translate({ox},{oy})">{inner}</g></svg>')
def rasterize(svg, out_png, px_w):
    with tempfile.NamedTemporaryFile('w',suffix='.svg',delete=False) as f: f.write(svg); tmp=f.name
    try:
        env=dict(os.environ,NODE_PATH=os.environ.get('NODE_PATH','/workspace/aviation-merch/work/node_modules'))
        subprocess.run(['node',os.path.join(_HERE,'..','render.js'),tmp,out_png,str(px_w)],check=True,env=env)
    finally: os.unlink(tmp)
    im=Image.open(out_png).convert('RGBA')
    icc=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    im.save(out_png,dpi=(DPI,DPI),icc_profile=icc,optimize=True)
    return im.size
def export(inner,w_in,h_in,out_png,ox=0.0,oy=0.0,bg=None):
    os.makedirs(os.path.dirname(out_png),exist_ok=True)
    return rasterize(svg_doc(inner,w_in,h_in,ox,oy,bg),out_png,round(w_in*DPI))
