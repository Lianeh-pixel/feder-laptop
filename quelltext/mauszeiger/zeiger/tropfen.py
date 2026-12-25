import os, re, sys, io, glob
import xml.etree.ElementTree as ET
import cairosvg
from PIL import Image, ImageFilter
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from build import xcursor

SRC=sys.argv[1]; OUT=sys.argv[2]
THEME=sys.argv[3] if len(sys.argv)>3 else "Tropfen"
ARROW=None
if len(sys.argv)>4:
    from zeiger import ARROWS
    ARROW=ARROWS[sys.argv[4]][1]
DROP=("M 4.7890625,5.675784","M 4.7890625,5.09375","M 5.1895565,6.0107849")
NOMS=[24,30,36,48,60,72,96]   # Bildgröße = nominal*4/3 wie im Original (32..128 px)
SVGNS="http://www.w3.org/2000/svg"
WHITE_STOPS={"#cd2ec5","#21c4d6"}

def clean_svg(path):
    b=os.path.basename(path); spin=b.startswith("wait") or b.startswith("progress")
    ET.register_namespace("","http://www.w3.org/2000/svg")
    ET.register_namespace("xlink","http://www.w3.org/1999/xlink")
    tree=ET.parse(path); root=tree.getroot()
    parent={c:p for p in root.iter() for c in p}
    for el in list(root.iter()):
        st=el.get("style","")
        if "filter:url" in st or el.get("filter"):
            parent[el].remove(el)
    if ARROW:
        for p_ in list(root.iter()):
            for i,c in enumerate(list(p_)):
                if (c.get("d") or "").startswith(DROP):
                    if not any(x.get("id")=="feder-pfeil" for x in p_):
                        a=ET.Element("{%s}path"%SVGNS,{"id":"feder-pfeil","d":ARROW,"fill":"#ffffff","stroke":"#ffffff","stroke-width":"2.6","stroke-linejoin":"round"})
                        p_.insert(list(p_).index(c),a)
                    p_.remove(c)
    for stop in root.iter("{%s}stop"%SVGNS):
        st=stop.get("style","")
        m=re.search(r"stop-color:(#[0-9a-fA-F]{6})",st)
        if m and m.group(1).lower() in WHITE_STOPS:
            st2=st.replace(m.group(1),"#ffffff")
            # drehende Ringe: Verlauf als Deckkraft behalten, sonst sieht man keine Bewegung
            if spin and m.group(1).lower()=="#21c4d6":
                st2=re.sub(r"stop-opacity:[0-9.]+","",st2).rstrip(";")+";stop-opacity:0.15"
            stop.set("style",st2)
    return ET.tostring(root)

def render(svg,px):
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg,output_width=px,output_height=px))).convert("RGBA")

def with_shadow(img):
    px=img.size[0]; scale=px/32
    mask=img.split()[3]
    sh=mask.filter(ImageFilter.GaussianBlur(1.4*scale)).point(lambda a:min(255,int(a*0.75)))
    off=Image.new("L",(px,px),0); off.paste(sh,(0,round(0.8*scale)))
    L=Image.new("RGBA",(px,px),(0,0,0,0)); L.putalpha(off)
    return Image.alpha_composite(L,img)

cache={}
def frame(name,px):
    k=(name,px)
    if k not in cache:
        svg=clean_svg(os.path.join(SRC,"svg-white",name+".svg"))
        cache[k]=(with_shadow(render(svg,px)),b"feder-pfeil" in svg)
    return cache[k]

cur=os.path.join(OUT,THEME,"cursors"); os.makedirs(cur,exist_ok=True)
for cfg in sorted(glob.glob(os.path.join(SRC,"config","*.cursor"))):
    base=os.path.basename(cfg)[:-7]
    lines=[l.split() for l in open(cfg) if l.strip()]
    x1=[l for l in lines if l[3].startswith("x1/")]
    imgs=[]
    for nom in NOMS:
        px=nom*4//3
        for l in x1:
            hx,hy=int(l[1]),int(l[2]); name=os.path.basename(l[3])[:-4]
            delay=int(l[4]) if len(l)>4 else 0
            img,isarrow=frame(name,px)
            if isarrow: hx,hy=4,3   # Spitze des Pfeils
            imgs.append((nom,img,delay,round(hx*px/32),round(hy*px/32)))
    xcursor(imgs,os.path.join(cur,base))
for line in open(os.path.join(SRC,"cursorList")):
    if not line.strip(): continue
    to,frm=line.split()
    p=os.path.join(cur,to)
    if not os.path.lexists(p): os.symlink(frm,p)
EXTRA={"ew-resize":"sb_h_double_arrow","ns-resize":"sb_v_double_arrow","X_cursor":"x-cursor","dnd-link":"link","dnd-ask":"dnd-copy",
       "pointer-move":"default","top_left_arrow":"default","default-arrow":"default","size-ver":"sb_v_double_arrow","size-hor":"sb_h_double_arrow"}
for to,frm in EXTRA.items():
    p=os.path.join(cur,to)
    if not os.path.lexists(p) and os.path.lexists(os.path.join(cur,frm)): os.symlink(frm,p)
open(os.path.join(OUT,THEME,"index.theme"),"w").write(
 f"[Icon Theme]\nName={THEME}\nComment="+("Abgerundeter Pfeil (Feder); weitere Zeiger aus Layan cursors (weiß) von vinceliuice, GPL-3" if ARROW else "Layan cursors (weiß) von vinceliuice, GPL-3; ohne Rand, mit Schatten (Feder)")+"\nInherits=Adwaita\n")
import shutil; shutil.copy(os.path.join(SRC,"..","LICENSE"),os.path.join(OUT,THEME,"LICENSE"))
print("ok",len(os.listdir(cur)))
