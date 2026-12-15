# Draws images/claude-unraid-manager-guardian.png (512x512).
# Usage: python3 claude-unraid-manager-guardian.py <out.png>   (needs Pillow)
import sys
from PIL import Image, ImageDraw, ImageChops
out = sys.argv[1]
BG=(0x18,0x23,0x2e); ORANGE=(0xe2,0x6b,0x43); ORANGE_D=(0xa9,0x4a,0x30)
SLATE=(0x43,0x59,0x71); SLATE_D=(0x35,0x48,0x5e); WOOD=(0xe4,0xbf,0x9a)
S=4; W=512*S
layer=Image.new('RGBA',(W,W),BG+(255,)); L=ImageDraw.Draw(layer)
def q(p0,p1,p2,u):
    return ((1-u)**2*p0[0]+2*(1-u)*u*p1[0]+u*u*p2[0], (1-u)**2*p0[1]+2*(1-u)*u*p1[1]+u*u*p2[1])
def shield(cx, top, half, straight, tip, inset=0):
    l, r, t = cx-half+inset, cx+half-inset, top+inset
    y_s = top+straight; n=60
    tipp=(cx, tip-inset*1.6)
    pts=[(l,t),(r,t),(r,y_s)]
    pts += [q((r,y_s),(r,tip-(tip-y_s)*0.38),tipp,i/n) for i in range(1,n+1)]
    pts += [q((l,y_s),(l,tip-(tip-y_s)*0.38),tipp,i/n) for i in range(n-1,-1,-1)]
    return [(x*S,y*S) for x,y in pts]
# 5:6 shield, centred with even margins
cx, half, top, tip = 256, 180, 46, 478
straight = 0.42*(tip-top)
rim = 24
L.polygon(shield(cx,top,half,straight,tip), fill=ORANGE)
L.polygon(shield(cx,top,half,straight,tip,inset=rim-6), fill=ORANGE_D)
inner=shield(cx,top,half,straight,tip,inset=rim)
L.polygon(inner, fill=SLATE)
mask=Image.new('L',(W,W),0); ImageDraw.Draw(mask).polygon(inner, fill=255)
clip=Image.new('L',(W,W),0); ImageDraw.Draw(clip).rectangle([cx*S,0,W,W], fill=255)
layer.paste(Image.new('RGBA',(W,W),SLATE_D+(255,)),(0,0),ImageChops.multiply(mask,clip))
# keyhole, sitting in the optical centre of the shield
k=2.0; kx, ky = cx, 210
def P(x,y): return (x*S,y*S)
L.ellipse([P(kx-24*k,ky-24*k),P(kx+24*k,ky+24*k)], fill=WOOD)
L.polygon([P(kx-13*k,ky+8*k),P(kx+13*k,ky+8*k),P(kx+20*k,ky+62*k),P(kx-20*k,ky+62*k)], fill=WOOD)
L.ellipse([P(kx-10*k,ky-10*k),P(kx+10*k,ky+10*k)], fill=BG)
L.polygon([P(kx-5*k,ky+4*k),P(kx+5*k,ky+4*k),P(kx+8*k,ky+48*k),P(kx-8*k,ky+48*k)], fill=BG)
layer.resize((512,512), Image.LANCZOS).convert('RGB').save(out)
