import sys
from PIL import Image
# usage: crop_preview.py <src> <l> <t> <r> <b> <out>
src,l,t,r,b,out = sys.argv[1], *map(int, sys.argv[2:6]), sys.argv[6]
im = Image.open(src).crop((l,t,r,b))
im.save(out)
print(out, im.size)
