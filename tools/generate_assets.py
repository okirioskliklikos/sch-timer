from pathlib import Path
from PIL import Image, ImageDraw
import wave, math, struct
root = Path(__file__).resolve().parents[1] / "src/sch_timer/assets"
root.mkdir(exist_ok=True)
# shared mathematically concentric circle, separated quadrant
ring = "M 48 10 A 40 40 0 1 0 90 52 L 80 52 A 30 30 0 1 1 48 20 Z"
sector = "M 52 10 A 40 40 0 0 1 90 48 L 52 48 Z"
schemes = {
    "app": ("#FFFFFF", "#83D8A5", True),
    "tray-dark": ("#36BC81", "#9BE9BA", False),
    "tray-light": ("#126B44", "#39A96C", False),
}
for name,(c1,c2,tile) in schemes.items():
    bg = '<defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="#073F2D"/><stop offset="1" stop-color="#126B44"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#g)"/>' if tile else ''
    (root/f"{name}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">{bg}<path d="{ring}" fill="{c1}"/><path d="{sector}" fill="{c2}"/></svg>\n', encoding="utf-8")
    n=1024
    im=Image.new("RGBA",(n,n))
    d=ImageDraw.Draw(im)
    if tile:
        mask=Image.new("L",(n,n)); md=ImageDraw.Draw(mask);md.rounded_rectangle((0,0,n-1,n-1),radius=round(n*.2),fill=255)
        grad=Image.new("RGBA",(n,n))
        gp=grad.load()
        for y in range(n):
            for x in range(n):
                t=(x+y)/(2*(n-1))
                gp[x,y]=tuple(round(a+(b-a)*t) for a,b in zip((7,63,45),(18,107,68)))+(255,)
        im.paste(grad,(0,0),mask)
    layer=Image.new("RGBA",(n,n)); d=ImageDraw.Draw(layer)
    def box(a): return tuple(round(v*n/100) for v in a)
    d.ellipse(box((10,10,90,90)),fill=c1)
    d.ellipse(box((20,20,80,80)),fill=(0,0,0,0))
    d.rectangle(box((48,0,100,52)),fill=(0,0,0,0))
    d.pieslice(box((10,10,90,90)),270,360,fill=c2)
    d.rectangle(box((48,0,52,52)),fill=(0,0,0,0))
    d.rectangle(box((48,48,100,52)),fill=(0,0,0,0))
    im=Image.alpha_composite(im,layer)
    im.resize((256,256),Image.Resampling.LANCZOS).save(root/f"{name}.png")
    if tile:
        im.resize((256,256),Image.Resampling.LANCZOS).save(root/"app.ico",sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
# Original two-note WAV: short attack, audible sustain, smooth decay.
rate = 22050
with wave.open(str(root / "expire.wav"), "wb") as w:
    w.setparams((1, 2, rate, 0, "NONE", "not compressed"))
    frames = []
    for frequency, duration in ((660, .24), (880, .32)):
        for i in range(round(rate * duration)):
            t = i / rate
            envelope = min(t / .025, 1, (duration - t) / .11)
            sample = round(14000 * max(0, envelope) * math.sin(2 * math.pi * frequency * t))
            frames.append(struct.pack("<h", sample))
    w.writeframes(b"".join(frames))
