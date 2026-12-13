"""
Prepare a portrait photo for clean ASCII conversion:
  1. remove the background (rembg) so the subject is isolated
  2. boost LOCAL contrast (CLAHE) so a flatly-lit face gains highlights and
     shadows -- this is what turns a dark blob into a recognizable face
  3. composite the subject onto pure white so the background reads as blank
     (white -> spaces in the ascii ramp)

Output: source-prepped.png (grayscale), consumed by make_ascii_svg.py.
Run once whenever the source photo changes; the ascii SVG itself is static.

    python scripts/prep_photo.py <input.jpg> [output.png]
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image
from rembg import remove, new_session

HERE = os.path.dirname(os.path.abspath(__file__))
INP = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "source-photo.jpg")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "source-prepped.png")

# 1. cut out the subject
session = new_session(os.environ.get("REMBG_MODEL", "u2net_human_seg"))
cut = remove(Image.open(INP).convert("RGBA"), session=session)
rgb = np.array(cut.convert("RGB"))
alpha = np.array(cut.split()[-1])                 # 0 = background

# 2. local-contrast the luminance (CLAHE)
gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
clahe = cv2.createCLAHE(clipLimit=2.6, tileGridSize=(8, 8))
gray = clahe.apply(gray)

# a touch of global lift so the face sits in the sparse end of the ramp
gray = cv2.convertScaleAbs(gray, alpha=1.05, beta=18)

# 3. paste onto white using the alpha mask (feathered a hair to avoid a halo)
mask = (alpha.astype(np.float32) / 255.0)
mask = cv2.GaussianBlur(mask, (0, 0), 1.0)
out = gray.astype(np.float32) * mask + 255.0 * (1.0 - mask)
out = np.clip(out, 0, 255).astype(np.uint8)

Image.fromarray(out, mode="L").save(OUT)
Image.fromarray((alpha > 127).astype(np.uint8) * 255, mode="L").save(os.path.splitext(OUT)[0] + "-mask.png")
print("wrote", OUT, out.shape)


# --- portrait crop for the halftone hero (build_editorial.py reads source-crop*.png)
# Box is left,top,right,bottom in pixels of the ORIGINAL image; override with PORTRAIT_CROP="l,t,r,b".
_box = tuple(int(v) for v in os.environ.get("PORTRAIT_CROP", "230,30,1070,940").split(","))
_dir = os.path.dirname(os.path.abspath(OUT))
_base = os.path.splitext(OUT)[0]
Image.open(OUT).crop(_box).save(os.path.join(_dir, "source-crop.png"))
Image.open(_base + "-mask.png").crop(_box).save(os.path.join(_dir, "source-crop-mask.png"))
print("wrote source-crop.png / source-crop-mask.png", _box)
