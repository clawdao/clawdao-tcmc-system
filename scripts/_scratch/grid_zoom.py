import sys
from PIL import Image, ImageDraw
src,l,t,r,b,scale,step,out = sys.argv[1], *map(int, sys.argv[2:8]), sys.argv[8]
im = Image.open(src).convert('RGB').crop((l,t,r,b))
im = im.resize(((r-l)*scale,(b-t)*scale), Image.LANCZOS)
d = ImageDraw.Draw(im)
for x in range(l - l%step + step, r, step):
    X = (x-l)*scale
    d.line([(X,0),(X,im.height)], fill=(255,0,0) if x % (step*5)==0 else (255,180,180), width=1)
    if x % (step*5)==0: d.text((X+2,2), str(x), fill=(200,0,0))
for y in range(t - t%step + step, b, step):
    Y = (y-t)*scale
    d.line([(0,Y),(im.width,Y)], fill=(0,0,255) if y % (step*5)==0 else (180,180,255), width=1)
    if y % (step*5)==0: d.text((2,Y+2), str(y), fill=(0,0,200))
im.save(out); print(out, im.size)
