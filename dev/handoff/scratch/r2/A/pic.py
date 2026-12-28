import sys, numpy as np
sys.path.insert(0, '/home/user/vesuviusmesh')
from foliation.io import Volume
import tifffile
from PIL import Image, ImageDraw
U='https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/representations/predictions/surfaces/20250728140407-surface-20260413222639-surface-m7-L0-th0.2.zarr'
v=Volume(U,'4')
ims=[]
for z in (4096,7000,9216,10496):
    a=v.read((z//16,0,0),(z//16+1,414,414))[0]
    im=Image.fromarray(((a>0)*255).astype(np.uint8)).convert('RGB'); d=ImageDraw.Draw(im)
    d.rectangle([1280//16,2048//16,4992//16,4864//16],outline=(255,0,0))
    ims.append(im)
o=Image.new('RGB',(828,828))
for i,im in enumerate(ims): o.paste(im,(414*(i%2),414*(i//2)))
o.save('pic.png')
