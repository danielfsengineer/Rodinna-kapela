import inspect, os, subprocess, re, unicodedata, json
from supertonic import TTS
from faster_whisper import WhisperModel
V = [("Vítej v Rodinné kapele!"),
     ("Palec dej na cé, ukazovák na dé a prostředník na é. Jdou hezky vedle sebe."),
     ("Zahraju ti dva tóny. Když je druhý výš, zmáčkni šipku nahoru. Když je níž, zmáčkni šipku dolů."),
     ("Vlk jde za ovečkou! Zahraj tón, který vidíš na cedulce, a vlk uteče kousek dál."),
     ("Výborně, tyhle noty už znáš.")]
tts = TTS(auto_download=True)
sig = inspect.signature(tts.synthesize); print("SIG", sig)
print("HLASY", getattr(tts, "voice_style_names", None))
os.makedirs("ukazky", exist_ok=True)
w = WhisperModel("small", device="cpu", compute_type="int8")
n = lambda s: re.sub(r"[^a-z ]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()).split()
def wer(a, b):
    a, b = n(a), n(b); d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1] / max(1, len(a))
kw = {k: v for k, v in dict(speed=0.95, total_steps=16).items() if k in sig.parameters}
R = {}
for name in ["F1", "F2", "F3", "F4", "F5", "M1", "M2", "M3", "M4", "M5"]:
    try: st = tts.get_voice_style(voice_name=name)
    except Exception as e: print(name, "chybi", e); continue
    L = []; E = []
    for i, t in enumerate(V):
        wav, dur = tts.synthesize(t, voice_style=st, lang="cs", **kw)
        f = f"/tmp/{name}{i}.wav"; tts.save_audio(wav, f); L.append(f)
        h = " ".join(s.text for s in w.transcribe(f, language="cs")[0]); e = wer(t, h); E.append(round(e, 2)); print(name, i, round(e, 2), h)
    R[name] = E
    open("/tmp/l.txt", "w").write("".join(f"file '{f}'\n" for f in L))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "/tmp/l.txt", "-af", "loudnorm=I=-16:TP=-1.5", "-ac", "1", "-b:a", "96k", f"ukazky/{name}.mp3"], check=True)
json.dump(R, open("ukazky/chyby.json", "w"))
print(R)
