# python sincronia.py <demo.mp4> <demo.vtt>; erro máximo em s
import re, subprocess, sys
mp4, vtt = sys.argv[1:3]
r = subprocess.run(['ffmpeg', '-hide_banner', '-i', mp4, '-vf', 'blackdetect=d=0.15:pix_th=0.05', '-an', '-f', 'null', '-'],
                   capture_output=True, text=True)
pretos = [float(x) for x in re.findall(r'black_start:([0-9.]+)', r.stderr)]
def s(t): h, m, rest = t.split(':'); return int(h) * 3600 + int(m) * 60 + float(rest)
falas = [s(a) for a in re.findall(r'^(\d\d:\d\d:\d\d\.\d{3}) -->', open(vtt).read(), re.M)]
assert len(pretos) >= len(falas), (pretos, falas)
print(round(max(abs(p - f) for p, f in zip(pretos, falas)), 3))
