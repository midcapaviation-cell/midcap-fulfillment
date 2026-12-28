"""Subdued right-sleeve US flag for personalized tees and hoodies (standard apparel format, Jeremy, Dec 15, 2026).

Existing art (not invented here): print-files/sleeve-flag/
  Navy garments: us-flag-subdued_right-sleeve_dark-garment.png (Khaki #B3AB8B, one colour)
  Sand garments: us-flag-subdued_right-sleeve_sand-garment.png (True Navy #1E2C4A, one colour)
900 x 474 px at 300 DPI = 3.00 x 1.58 in, transparent (stripes/stars knocked out to the garment). Canton is on the right
(reversed, as used for a right sleeve). The source PNG has no sRGB profile; the delivered copy gets one. No SVG source exists.
"""
import os, shutil
HERE=os.path.dirname(os.path.abspath(__file__))
SRC=os.path.join(HERE,'sleeve-flag')
FLAG={'dark':'us-flag-subdued_right-sleeve_dark-garment.png',
      'light':'us-flag-subdued_right-sleeve_sand-garment.png'}
W_IN,H_IN=3.0,1.58

def file_tag(ink_mode):
    return 'dark-garment' if ink_mode=='dark' else 'sand-garment'

def write_flag(base, ink_mode):
    """Write base+'.png'. Returns (png, (w_in, h_in))."""
    from PIL import Image, ImageCms
    im=Image.open(os.path.join(SRC,FLAG[ink_mode])).convert('RGBA')
    icc=im.info.get('icc_profile') or ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    os.makedirs(os.path.dirname(os.path.abspath(base)),exist_ok=True)
    im.save(base+'.png',dpi=(300,300),icc_profile=icc,optimize=True)
    return base+'.png', (im.size[0]/300, im.size[1]/300)
