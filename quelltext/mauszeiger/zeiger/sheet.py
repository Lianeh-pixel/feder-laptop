import struct,os,sys
from PIL import Image, ImageDraw
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from gen import font
def load(p,nom):
    d=open(p,"rb").read(); n=struct.unpack("<I",d[12:16])[0]
    for i in range(n):
        t,sub,pos=struct.unpack("<III",d[16+12*i:28+12*i])
        if sub==nom:
            w,h=struct.unpack("<II",d[pos+16:pos+24])
            im=Image.frombytes("RGBa",(w,h),d[pos+36:pos+36+4*w*h],"raw","BGRa")
            return im.convert("RGBA")
def sheet(theme_dir,title,items,nom_big,nom_small,out):
    col=150; W=40+col*len(items)+40; H=110+2*270+30
    im=Image.new("RGB",(W,H),(255,255,255)); d=ImageDraw.Draw(im)
    d.text((40,30),title,font=font(32,"SemiBold"),fill=(31,43,45))
    for r,(bg,fg) in enumerate([((244,246,246),(31,43,45)),((31,43,45),(238,243,242))]):
        y0=100+r*270
        d.rounded_rectangle((24,y0,W-24,y0+254),radius=26,fill=bg)
        for i,(n,lab) in enumerate(items):
            cx=40+col*i+col//2
            b=load(os.path.join(theme_dir,"cursors",n),nom_big); im.paste(b,(cx-b.width//2,y0+16),b)
            s=load(os.path.join(theme_dir,"cursors",n),nom_small); im.paste(s,(cx-s.width//2,y0+150),s)
            d=ImageDraw.Draw(im); d.text((cx,y0+222),lab,font=font(16),fill=fg,anchor="ma")
    im.save(out)
if __name__=="__main__":
    items=[("default","Normal"),("pointer","Link"),("text","Text"),("wait","Warten"),("progress","Lädt"),("help","Hilfe"),
           ("copy","Kopieren"),("not-allowed","Verboten"),("crosshair","Fadenkreuz"),("all-scroll","Verschieben"),
           ("ew-resize","Größe ↔"),("nwse-resize","Größe schräg"),("grabbing","Greifen"),("zoom-in","Zoom")]
    sheet(sys.argv[1],"Tropfen (Layan weiß, ohne Rand, mit Schatten)",items,72,36,sys.argv[2])
