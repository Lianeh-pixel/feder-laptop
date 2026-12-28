# Feder Assistant: macht aus dem Anmeldebild die weichgezeichnete, abgedunkelte Fassung für die anderen Monitore.
# Aufruf (als root durch den Helfer): python3 -I weich.py QUELLE.jpg ZIEL.jpg
import sys
import gi
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import GdkPixbuf

src, dst = sys.argv[1], sys.argv[2]
pb = GdkPixbuf.Pixbuf.new_from_file(src)
w, h = pb.get_width(), pb.get_height()
W = min(w, 1920)
H = max(1, round(h * W / w))
# Weichzeichnen: stufenweise klein und wieder groß (jede Stufe glättet), ergibt einen weichen Verlauf ohne Kanten
small = pb
for s in (4, 8, 16, 32):
    small = small.scale_simple(max(8, W // s), max(8, H // s), GdkPixbuf.InterpType.BILINEAR)
big = small
for s in (16, 8, 4, 2, 1):
    big = big.scale_simple(max(8, W // s), max(8, H // s), GdkPixbuf.InterpType.BILINEAR)
if big.get_has_alpha():
    big = big.composite_color_simple(W, H, GdkPixbuf.InterpType.BILINEAR, 255, 64, 0x1d1d20, 0x1d1d20)
black = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, big.get_width(), big.get_height())
black.fill(0x000000ff)
black.composite(big, 0, 0, big.get_width(), big.get_height(), 0, 0, 1, 1, GdkPixbuf.InterpType.NEAREST, 90)
big.savev(dst, 'jpeg', ['quality'], ['88'])
