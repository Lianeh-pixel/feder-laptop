import io, math, sys
import cairosvg
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PETROL="#1B8C91"; GRUEN="#23916A"; HIMBEERE="#BE425F"; OCKER="#B58118"
FEDER=[PETROL,GRUEN,HIMBEERE,OCKER]

# Varianten: Füllfarbe, Deckkraft, Akzent
VAR={
 "A":dict(name="A  Weiß",fill="#FFFFFF",op=1.0,accent=None,shadow=0.38),
 "B":dict(name="B  Glas (wie iPad)",fill="#7E8B8D",op=0.62,accent=None,shadow=0.22),
 "C":dict(name="C  Weiß mit Petrol-Kern",fill="#FFFFFF",op=1.0,accent=PETROL,shadow=0.38),
}

def lerp(c1,c2,t):
    a=[int(c1[i:i+2],16) for i in (1,3,5)]; b=[int(c2[i:i+2],16) for i in (1,3,5)]
    return "#%02x%02x%02x"%tuple(round(a[k]+(b[k]-a[k])*t) for k in range(3))

def arc(r,a0,a1,w,color_fn,op_fn,n=48):
    s=""
    for i in range(n):
        t0=i/n; t1=(i+1.15)/n
        p0=a0+(a1-a0)*t0; p1=a0+(a1-a0)*min(t1,1)
        x0=16+r*math.cos(p0); y0=16+r*math.sin(p0)
        x1=16+r*math.cos(p1); y1=16+r*math.sin(p1)
        s+=f'<path d="M{x0:.3f},{y0:.3f} A{r},{r} 0 0 1 {x1:.3f},{y1:.3f}" stroke="{color_fn(t0)}" stroke-opacity="{op_fn(t0):.3f}" stroke-width="{w}" fill="none" stroke-linecap="butt"/>'
    # runde Spitze vorne
    xe=16+r*math.cos(a1); ye=16+r*math.sin(a1)
    s+=f'<circle cx="{xe:.3f}" cy="{ye:.3f}" r="{w/2}" fill="{color_fn(1)}" fill-opacity="{op_fn(1):.3f}"/>'
    return s

def chevron(cx,cy,ang,size,fill,op):
    # abgerundetes Dreieck, Spitze zeigt in Richtung ang
    pts=[]
    for k,(da,rr) in enumerate([(0,size),(2.35,size*0.85),(-2.35,size*0.85)]):
        pts.append((cx+rr*math.cos(ang+da), cy+rr*math.sin(ang+da)))
    d="M"+" L".join(f"{x:.3f},{y:.3f}" for x,y in pts)+"Z"
    return f'<path d="{d}" fill="{fill}" fill-opacity="{op}" stroke="{fill}" stroke-opacity="{op}" stroke-width="1.6" stroke-linejoin="round"/>'

def shapes(v,state,phase=0.0,solid=False):
    f=v["fill"]; op=1.0 if solid else v["op"]; acc=v["accent"]
    if solid: f="#000000"
    s=""
    def dot(r,fill=f,o=op): return f'<circle cx="16" cy="16" r="{r}" fill="{fill}" fill-opacity="{o}"/>'
    def core(r):
        return "" if (acc is None or solid) else dot(r,acc,1)
    if state=="normal":
        s=dot(6.2)+core(1.9)
    elif state=="link":
        s=f'<circle cx="16" cy="16" r="10.2" fill="none" stroke="{f}" stroke-opacity="{op*0.95 if not solid else 1}" stroke-width="2.2"/>'+dot(4.6)+core(1.7)
    elif state=="text":
        s=f'<rect x="14.4" y="5.5" width="3.2" height="21" rx="1.6" fill="{f}" fill-opacity="{op}"/>'
        if acc and not solid: s+=f'<rect x="14.4" y="14.6" width="3.2" height="2.8" rx="1.4" fill="{acc}"/>'
    elif state in ("wait","progress"):
        a0=phase*2*math.pi - math.pi/2
        if state=="wait":
            r,w,span=10.0,2.6,1.55*math.pi
            if acc and not solid:
                cf=lambda t: lerp(FEDER[min(int(t*3),2)],FEDER[min(int(t*3),2)+1],(t*3)%1 if t<1 else 1)
            else: cf=lambda t: f
            of=(lambda t:1.0) if solid else (lambda t: op*(0.15+0.85*t))
            s=arc(r,a0,a0+span,w,cf,of)+dot(3.6)+core(1.4)
        else:
            s=dot(5.6)+core(1.7)
            cf=(lambda t: acc) if (acc and not solid) else (lambda t: f)
            of=(lambda t:1.0) if solid else (lambda t: (1.0 if acc else op)*(0.2+0.8*t))
            s+=arc(10.0,a0,a0+0.9*math.pi,2.0,cf,of,n=24)
    elif state in ("ew","ns","nwse","nesw","move"):
        s=dot(4.4)+core(1.5)
        angs={"ew":[0,math.pi],"ns":[math.pi/2,-math.pi/2],"nwse":[math.pi/4,-3*math.pi/4],"nesw":[-math.pi/4,3*math.pi/4],
              "move":[0,math.pi/2,math.pi,-math.pi/2]}[state]
        for a in angs:
            d=10.6
            s+=chevron(16+d*math.cos(a),16+d*math.sin(a),a,3.2,f,op)
    return s

def render_svg(inner,px):
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" viewBox="0 0 32 32">{inner}</svg>'
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert("RGBA")

def cursor(vk,state,scale,phase=0.0):
    v=VAR[vk]; px=32*scale
    img=render_svg(shapes(v,state,phase),px)
    mask=render_svg(shapes(v,state,phase,solid=True),px).split()[3]
    sh=mask.filter(ImageFilter.GaussianBlur(1.1*scale)).point(lambda a:int(a*v["shadow"]))
    off=Image.new("L",(px,px),0); off.paste(sh,(0,round(0.55*scale)))
    shadow=Image.new("RGBA",(px,px),(0,0,0,0)); shadow.putalpha(off)
    out=Image.alpha_composite(shadow,img)
    return out

def font(sz,w="Medium"):
    for p in [f"/usr/share/fonts/opentype/inter/Inter-{w}.otf","/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        try: return ImageFont.truetype(p,sz)
        except: pass

STATES=[("normal","Normal"),("link","Link"),("text","Text"),("wait","Warten"),("progress","Lädt im\nHintergrund"),
        ("ew","Größe ↔"),("ns","Größe ↕"),("nwse","Größe schräg"),("move","Verschieben")]
LIGHT=(244,246,246); DARK=(31,43,45)

def sheet(vk,path):
    col=176; W=40+col*len(STATES)+40; rowh=300
    H=130+2*rowh+40+60
    im=Image.new("RGB",(W,H),(255,255,255)); d=ImageDraw.Draw(im)
    d.text((40,34),"Punkt-Zeiger · Variante "+VAR[vk]["name"],font=font(34,"SemiBold"),fill=(31,43,45))
    d.text((40,82),"Oben vergrößert (4×), darunter in echter Größe (2×-Bildschirm). Klickpunkt ist immer die Mitte.",font=font(19,"Regular"),fill=(100,115,115))
    for r,(bg,fg) in enumerate([(LIGHT,(31,43,45)),(DARK,(238,243,242))]):
        y0=130+r*rowh
        d.rounded_rectangle((24,y0,W-24,y0+rowh-16),radius=28,fill=bg)
        for i,(st,lab) in enumerate(STATES):
            cx=40+col*i+col//2
            big=cursor(vk,st,4,phase=0.08)
            im.paste(big,(cx-64,y0+22),big)
            small=cursor(vk,st,1.5,phase=0.08) if False else cursor(vk,st,2,phase=0.08)
            im.paste(small,(cx-32,y0+162),small)
            d=ImageDraw.Draw(im)
            d.multiline_text((cx,y0+236),lab,font=font(17),fill=fg,anchor="ma",align="center")
    d.text((40,H-66),"Warten und „Lädt im Hintergrund“ drehen sich im fertigen Zeiger.",font=font(17,"Regular"),fill=(100,115,115))
    im.save(path)

def mock(path):
    # echte Größe in einem kleinen Fenster, hell und dunkel, alle drei Varianten
    W,H=1500,760
    im=Image.new("RGB",(W,H),(255,255,255)); d=ImageDraw.Draw(im)
    d.text((40,30),"Punkt-Zeiger im Einsatz (echte Größe, 2×-Bildschirm)",font=font(32,"SemiBold"),fill=(31,43,45))
    for c,vk in enumerate("ABC"):
        x0=40+c*480
        d.text((x0,90),VAR[vk]["name"],font=font(22,"SemiBold"),fill=(31,43,45))
        for r,(bg,fg,btn,btnfg) in enumerate([(LIGHT,(31,43,45),(27,140,145),(255,255,255)),
                                             (DARK,(238,243,242),(27,140,145),(255,255,255))]):
            y0=140+r*300
            d.rounded_rectangle((x0,y0,x0+440,y0+280),radius=24,fill=bg)
            d.text((x0+30,y0+28),"Ordner teilen",font=font(26,"SemiBold"),fill=fg)
            d.text((x0+30,y0+72),"Der Link ist 7 Tage gültig.",font=font(20,"Regular"),fill=fg)
            d.rounded_rectangle((x0+30,y0+190,x0+190,y0+246),radius=28,fill=btn)
            d.text((x0+110,y0+218),"Teilen",font=font(20,"SemiBold"),fill=btnfg,anchor="mm")
            d.rounded_rectangle((x0+30,y0+118,x0+410,y0+166),radius=14,fill=(255,255,255) if r==0 else (47,63,66))
            d.text((x0+48,y0+142),"Name",font=font(20,"Regular"),fill=fg,anchor="lm")
            # Cursor: Text im Feld, Link auf Knopf, normal rechts
            for st,(cx,cy) in [("text",(x0+150,y0+142)),("link",(x0+150,y0+226)),("normal",(x0+330,y0+222))]:
                cimg=cursor(vk,st,2); im.paste(cimg,(cx-32,cy-32),cimg)
            d=ImageDraw.Draw(im)
    im.save(path)

def wait_gif(path):
    frames=[]; n=20
    for k in range(n):
        ph=k/n
        im=Image.new("RGB",(3*260,2*200),LIGHT); d=ImageDraw.Draw(im)
        d.rectangle((0,200,780,400),fill=DARK)
        for c,vk in enumerate("ABC"):
            for r in range(2):
                ci=cursor(vk,"wait",4,phase=ph)
                im.paste(ci,(c*260+130-64,r*200+20),ci)
                d=ImageDraw.Draw(im)
                d.text((c*260+130,r*200+168),"Variante "+vk,font=font(18),fill=(31,43,45) if r==0 else (238,243,242),anchor="mm")
        frames.append(im)
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=55,loop=0)

if __name__=="__main__":
  out=sys.argv[1]
  for vk in "ABC": sheet(vk,f"{out}/Punkt-Zeiger-{vk}.png")
  mock(f"{out}/Punkt-Zeiger-im-Einsatz.png")
  wait_gif(f"{out}/Punkt-Zeiger-Warten.gif")
