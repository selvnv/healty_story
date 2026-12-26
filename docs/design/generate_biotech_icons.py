"""Editable source for the original Bio-Tech 24×24 pixel icons.
Requires Pillow only when regenerating artwork, never in the application.
Run this script from any directory; it writes the bundled frontend assets.
"""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[2] / "frontend/public/icons"
ASSETS = OUT.parent / "assets"
OUT.mkdir(parents=True, exist_ok=True)
ASSETS.mkdir(parents=True, exist_ok=True)

INK = "#224834"
DARK = "#183828"
GREEN = "#3e8856"
MID = "#72b975"
LIGHT = "#cde8ac"
MINT = "#9dd7b0"
PALE = "#e9f4d9"
CREAM = "#ffefd2"
WHITE = "#fffdf2"
TAN = "#e5bf8b"
GOLD = "#e5b857"
PINK = "#ebac9c"
RED = "#b95c4e"
BLUE = "#8bc4ce"
GRAY = "#9faea6"
GRAYLIGHT = "#dce5df"

def new():
    im = Image.new("RGBA", (24,24))
    return im, ImageDraw.Draw(im)

def rect(d, box, fill, outline=INK, width=1):
    d.rectangle(box, fill=fill, outline=outline, width=width)

def poly(d, points, fill, outline=INK):
    d.polygon(points, fill=fill, outline=outline)

def line(d, points, fill=INK, width=1):
    d.line(points, fill=fill, width=width)

def dot(d, x, y, fill=INK, size=1):
    d.rectangle((x,y,x+size-1,y+size-1),fill=fill)

def leaf(d, x, y, scale=1, fill=MID):
    pts=[(0,6),(0,3),(3,0),(7,0),(7,3),(4,6),(1,7)]
    poly(d,[(x+a*scale,y+b*scale) for a,b in pts], fill)
    line(d, [(x,y+7*scale),(x+5*scale,y+2*scale)], INK)

def small_leaf(d, x=16, y=15):
    leaf(d,x,y,1,MID)

def sparkle(d,x,y,color=GOLD):
    line(d,[(x-2,y),(x+2,y)],color)
    line(d,[(x,y-2),(x,y+2)],color)
    dot(d,x,y,WHITE)

def save(name, draw):
    im,d = new()
    draw(d)
    im.save(OUT / (name+".png"))

def panel(d, x1=4,y1=3,x2=19,y2=20, fill=WHITE):
    poly(d,[(x1+2,y1),(x2-2,y1),(x2,y1+2),(x2,y2-2),(x2-2,y2),(x1+2,y2),(x1,y2-2),(x1,y1+2)],fill)

def brand(d):
    poly(d,[(2,21),(2,12),(5,5),(11,2),(21,1),(21,9),(18,15),(12,19),(5,20)],GREEN)
    poly(d,[(4,17),(5,10),(10,5),(18,3),(17,9),(12,14),(7,16)],MID,None)
    line(d,[(3,20),(9,14),(15,8),(19,4)],CREAM,2)
    line(d,[(9,14),(7,8)],CREAM)
    line(d,[(13,11),(18,11)],CREAM)
    for x,y in [(7,8),(18,11),(19,4)]: rect(d,(x,y,x+1,y+1),GOLD,None)

def house(d):
    poly(d,[(2,10),(12,2),(22,10),(20,12),(18,10),(18,21),(5,21),(5,10),(3,12)],CREAM)
    line(d,[(2,10),(12,2),(22,10)],INK,2)
    rect(d,(10,14,14,21),TAN)
    rect(d,(6,11,8,13),MINT)
    leaf(d,15,13,1,MID)

def calendar(d):
    panel(d,3,5,21,21,WHITE)
    rect(d,(4,6,20,10),MINT)
    for x in (7,16): rect(d,(x,2,x+1,7),GREEN)
    for y in (13,17):
        for x in (7,11,15): dot(d,x,y,GREEN,2)
    dot(d,15,17,GOLD,2)

def clipboard(d):
    panel(d,3,4,19,21,CREAM)
    rect(d,(8,2,14,6),MINT)
    for y in (10,13,16): line(d,[(7,y),(14,y)],GREEN)
    leaf(d,15,15,1,MID)

def analytics(d):
    line(d,[(3,2),(3,20),(20,20)],INK,2)
    for x,y,c in [(5,13,LIGHT),(10,8,MINT),(15,3,MID)]:
        rect(d,(x,y,x+3,19),c)
        line(d,[(x+1,y+1),(x+1,18)],PALE)
    leaf(d,15,15,1,MID)

def chip(d):
    for p in (6,10,14,18):
        line(d,[(p,1),(p,4)],INK,2); line(d,[(p,19),(p,22)],INK,2)
        line(d,[(1,p),(4,p)],INK,2); line(d,[(19,p),(22,p)],INK,2)
    panel(d,4,4,19,19,MINT)
    rect(d,(6,6,17,17),PALE)
    # Tiny block lettering AI, readable in native pixels.
    for y in (11,12,13,14): dot(d,8,y); dot(d,12,y)
    line(d,[(9,9),(11,9)]); dot(d,8,10); dot(d,12,10); line(d,[(8,12),(12,12)])
    line(d,[(14,9),(16,9)]); line(d,[(15,9),(15,14)]); line(d,[(14,14),(16,14)])
    leaf(d,16,15,1,MID)

def profile(d):
    poly(d,[(2,21),(2,17),(5,14),(9,12),(15,12),(19,14),(21,17),(21,21)],MINT)
    poly(d,[(8,3),(15,3),(18,6),(18,11),(15,14),(8,14),(5,11),(5,6)],CREAM)
    line(d,[(8,5),(15,5)],WHITE)
    dot(d,9,8); dot(d,14,8); line(d,[(10,11),(13,11)],GREEN)
    line(d,[(7,16),(7,20)],GREEN)
    leaf(d,16,15,1,MID)

def logout(d):
    poly(d,[(3,3),(12,3),(12,6),(6,6),(6,18),(12,18),(12,21),(3,21)],MINT)
    poly(d,[(13,5),(21,12),(13,19),(13,15),(9,15),(9,9),(13,9)],TAN,INK)

def scale(d):
    panel(d,3,4,21,21,CREAM)
    rect(d,(6,7,18,12),PALE)
    line(d,[(12,11),(14,8)],GREEN,2)
    line(d,[(6,17),(10,17)],TAN)
    leaf(d,16,14,1,MID)

def heart(d):
    poly(d,[(2,5),(5,2),(9,2),(12,5),(15,2),(19,2),(22,5),(22,10),(19,14),(12,21),(5,14),(2,10)],MID)
    poly(d,[(4,6),(6,4),(9,4),(11,6),(11,10),(6,9)],LIGHT,None)
    line(d,[(5,11),(8,11),(10,7),(13,15),(15,11),(19,11)],WHITE,2)

def dumbbell(d):
    rect(d,(7,10,17,13),TAN)
    rect(d,(2,6,5,17),MID)
    rect(d,(6,4,8,19),MINT)
    rect(d,(16,4,18,19),MINT)
    rect(d,(19,6,22,17),MID)

def comment(d):
    poly(d,[(3,4),(20,4),(22,6),(22,15),(19,18),(10,18),(5,22),(5,18),(3,16)],WHITE)
    for y in (8,11,14): line(d,[(6,y),(17 if y<14 else 12,y)],GREEN)

def disk(d):
    poly(d,[(4,2),(18,2),(21,5),(21,21),(3,21),(3,3)],MINT)
    rect(d,(7,3,17,9),CREAM)
    rect(d,(8,14,17,20),WHITE)
    rect(d,(13,3,15,7),GREEN)

def arrow(d,direction="right",chevron=False):
    if direction=="left":
        points=[(15,4),(15,9),(21,9),(21,14),(15,14),(15,19),(5,12)]
    else:
        points=[(9,4),(9,9),(3,9),(3,14),(9,14),(9,19),(19,12)]
    if chevron:
        pts=[(8,5),(15,12),(8,19)] if direction=="right" else [(16,5),(9,12),(16,19)]
        line(d,pts,INK,3)
    else: poly(d,points,GREEN,INK)

def check(d):
    poly(d,[(3,11),(7,7),(11,12),(19,3),(22,6),(11,21)],MID)

def download(d):
    poly(d,[(9,2),(15,2),(15,11),(20,11),(12,19),(4,11),(9,11)],MINT)
    line(d,[(3,17),(3,21),(21,21),(21,17)],INK,2)

def edit(d):
    poly(d,[(3,21),(5,13),(16,2),(22,8),(11,19)],GOLD)
    line(d,[(5,13),(11,19)]); line(d,[(14,4),(20,10)])
    poly(d,[(3,21),(5,16),(8,19)],INK,None)

def shield(d):
    poly(d,[(4,4),(12,1),(20,4),(20,12),(17,17),(12,22),(7,17),(4,12)],MINT)
    line(d,[(7,11),(11,15),(17,7)],GREEN,2)

def lock(d):
    line(d,[(7,10),(7,5),(10,2),(14,2),(17,5),(17,10)],INK,2)
    panel(d,4,9,20,21,CREAM)
    rect(d,(11,13,13,16),GREEN)

def trash(d):
    poly(d,[(6,7),(18,7),(17,21),(7,21)],CREAM)
    rect(d,(4,4,20,7),MINT)
    rect(d,(10,2,14,4),GREEN)
    line(d,[(10,10),(10,18)],RED); line(d,[(14,10),(14,18)],RED)

def plant(d):
    rect(d,(5,14,19,17),TAN)
    poly(d,[(6,17),(18,17),(16,22),(8,22)],CREAM)
    line(d,[(12,14),(12,7)],GREEN,2)
    poly(d,[(12,9),(6,9),(3,3),(8,3),(12,6)],MID)
    leaf(d,12,2,1,MID)

def settings(d):
    pts=[(9,2),(15,2),(16,5),(19,5),(22,10),(20,12),(22,15),(19,19),(16,19),(15,22),(9,22),(8,19),(5,19),(2,15),(4,12),(2,10),(5,5),(8,5)]
    poly(d,pts,MINT)
    rect(d,(9,9,14,14),CREAM)

def sparkles(d):
    for x,y in ((12,11),(5,5),(19,4),(18,19)): sparkle(d,x,y)

def cat(d, mood):
    body = GRAYLIGHT if mood==1 else (CREAM if mood>2 else TAN)
    inner = GRAY if mood==1 else PINK
    # Pixel head, triangular ears, softly stepped cheeks.
    poly(d,[(3,9),(3,4),(5,3),(9,7),(15,7),(19,3),(21,4),(21,9),(23,11),(23,17),(21,20),(17,22),(7,22),(3,20),(1,17),(1,11)],body)
    poly(d,[(5,5),(5,9),(8,8)],inner,None)
    poly(d,[(19,5),(19,9),(16,8)],inner,None)
    poly(d,[(3,16),(5,19),(8,20),(17,20),(21,18),(21,17),(18,21),(7,21),(3,19)],GRAY if mood==1 else TAN,None)
    if mood==1:
        line(d,[(5,12),(7,14),(9,14)],INK); line(d,[(15,14),(17,14),(19,12)],INK)
        line(d,[(10,18),(12,16),(14,18)],INK)
        dot(d,6,16,BLUE,2); dot(d,17,16,BLUE,2)
        poly(d,[(8,2),(10,0),(15,0),(17,2),(18,4),(6,4),(6,3)],GRAY,INK)
        dot(d,11,5,BLUE); dot(d,15,5,BLUE)
    elif mood==2:
        line(d,[(5,13),(9,13)],INK); line(d,[(15,13),(19,13)],INK)
        line(d,[(10,17),(14,17)],INK)
        line(d,[(10,3),(10,1)],GRAY); line(d,[(15,3),(15,0)],GRAY)
    elif mood==3:
        line(d,[(5,14),(7,12),(9,14)],INK); line(d,[(15,14),(17,12),(19,14)],INK)
        line(d,[(10,16),(12,18),(14,16)],INK)
        dot(d,4,16,PINK,2); dot(d,18,16,PINK,2)
    else:
        line(d,[(5,14),(7,11),(9,14)],INK); line(d,[(15,14),(17,11),(19,14)],INK)
        poly(d,[(9,16),(15,16),(14,19),(12,20),(10,19)],RED)
        dot(d,12,18,PINK,2); dot(d,4,16,PINK,2); dot(d,18,16,PINK,2)
        sparkle(d,3,2); sparkle(d,21,2)

def sprout(d, state):
    bg = "#c6dab5" if state==1 else LIGHT if state==2 else "#d7e9ae"
    line(d,[(12,8),(12,3)],GREEN,2)
    poly(d,[(12,7),(7,7),(3,2),(8,1),(12,4)],MID)
    poly(d,[(12,6),(15,1),(20,1),(20,4),(16,7)],GREEN)
    line(d,[(5,3),(10,6)],LIGHT); line(d,[(14,5),(18,2)],LIGHT)
    poly(d,[(7,8),(16,8),(20,10),(23,14),(23,19),(20,22),(4,22),(1,19),(1,14),(4,10)],bg)
    line(d,[(3,19),(6,21),(18,21),(21,19)],MID)
    if state==1:
        line(d,[(6,14),(8,16),(10,14)],INK); line(d,[(14,14),(16,16),(18,14)],INK)
        line(d,[(10,19),(12,17),(14,19)],INK)
        poly(d,[(1,12),(8,7),(11,10),(4,15)],GRAYLIGHT)
        line(d,[(4,11),(8,9)],BLUE)
    elif state==2:
        line(d,[(5,15),(7,13),(9,15)],INK); line(d,[(15,15),(17,13),(19,15)],INK)
        line(d,[(10,19),(12,17),(14,19)],INK)
        poly(d,[(21,7),(23,11),(22,13),(20,13),(19,11)],BLUE)
    elif state==3:
        line(d,[(5,15),(7,13),(9,15)],INK); line(d,[(15,15),(17,13),(19,15)],INK)
        line(d,[(10,17),(12,19),(14,17)],INK)
        dot(d,4,17,TAN,2); dot(d,18,17,TAN,2)
    else:
        line(d,[(5,15),(7,12),(9,15)],INK); line(d,[(15,15),(17,12),(19,15)],INK)
        poly(d,[(9,16),(15,16),(14,19),(12,20),(10,19)],RED)
        dot(d,12,18,PINK,2)
        sparkle(d,2,5); sparkle(d,22,5)

icons={"brand-leaf":brand,"home":house,"history":calendar,"calendar":calendar,
       "clipboard":clipboard,"analytics":analytics,"reports":chip,"robot":chip,"brain":chip,
       "logout":logout,"weight":scale,
       "heart":heart,"dumbbell":dumbbell,"comment":comment,"save":disk,"check":check,
       "arrow-right":lambda d:arrow(d),"arrow-left":lambda d:arrow(d,"left"),
       "chevron-right":lambda d:arrow(d,"right",True),"chevron-left":lambda d:arrow(d,"left",True),
       "download":download,"edit":edit,"shield":shield,"lock":lock,
       "trash":trash,"plant":plant,"settings":settings,"sparkle":sparkles}
for name,drawing in icons.items(): save(name,drawing)
# Profile and avatar-default are separate 48×48 anime-style illustration assets.
# They are bundled directly; do not overwrite them with the old generic sprite.
for level in range(1,5):
    save("mood-"+str(level),lambda d,l=level:cat(d,l))
    save("physical-"+str(level),lambda d,l=level:sprout(d,l))

# Nine-slice transparent stepped border, rendered without antialiasing.
im=Image.new("RGBA",(14,14))
d=ImageDraw.Draw(im)
poly(d,[(4,0),(9,0),(9,2),(11,2),(11,4),(13,4),(13,9),(11,9),(11,11),(9,11),(9,13),(4,13),(4,11),(2,11),(2,9),(0,9),(0,4),(2,4),(2,2),(4,2)],"#6f9c82",None)
poly(d,[(4,2),(9,2),(9,4),(11,4),(11,9),(9,9),(9,11),(4,11),(4,9),(2,9),(2,4),(4,4)],(0,0,0,0),None)
im.save(ASSETS/"panel-frame.png")
print(len(icons)+8, "Bio-Tech sprites created")
