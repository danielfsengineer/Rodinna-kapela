"""Namluví věty z texty.json umělým českým hlasem Supertonic 3 (F5, licence OpenRAIL-M) do hlas/*.mp3.
Každou větu zpětně přepíše rozpoznávání řeči; nesrozumitelná se zkusí znovu a vybere se nejlepší pokus."""
import json, os, re, subprocess, unicodedata
from supertonic import TTS
from faster_whisper import WhisperModel

HLAS = "F5"
T = json.load(open("tools/hlas/texty.json", encoding="utf-8"))
os.makedirs("hlas", exist_ok=True)
STAV = "hlas/stav.json"
stav = json.load(open(STAV)) if os.path.exists(STAV) else {}
if stav.get("hlas") != HLAS:
    stav = {"hlas": HLAS, "chyby": {}}
    for f in os.listdir("hlas"):
        if f.endswith(".mp3"):
            os.remove("hlas/" + f)
for f in os.listdir("hlas"):
    if f.endswith(".mp3") and f[:-4] not in T:
        os.remove("hlas/" + f)
tts = TTS(auto_download=True)
st = tts.get_voice_style(voice_name=HLAS)
w = WhisperModel("small", device="cpu", compute_type="int8")
P = {"ce": "c", "de": "d", "ef": "f", "ge": "g", "ha": "h", "be": "b"}
def n(s):
    s = unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()
    return "".join(P.get(x, x) for x in re.sub(r"[^a-z ]", " ", s).split()).replace("y", "i")
def cer(a, b):
    a, b = n(a), n(b); d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1] / max(1, len(a))
made = 0
for key, text in T.items():
    out = f"hlas/{key}.mp3"
    if os.path.exists(out):
        continue
    best = None
    for k in range(4):
        wav, _ = tts.synthesize(text, voice_style=st, lang="cs", total_steps=16, speed=0.95)
        f = f"/tmp/{key}{k}.wav"; tts.save_audio(wav, f)
        h = " ".join(s.text for s in w.transcribe(f, language="cs", beam_size=2)[0]).strip()
        e = cer(text, h)
        if best is None or e < best[0]:
            best = (e, f, h)
        if e < 0.1:
            break
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", best[1], "-af",
                    "loudnorm=I=-16:TP=-1.5,adelay=40,apad=pad_dur=0.12", "-ac", "1", "-ar", "24000", "-b:a", "40k", out], check=True)
    if best[0] >= 0.1:
        stav["chyby"][key] = [round(best[0], 2), text, best[2]]
    made += 1
json.dump(stav, open(STAV, "w"), ensure_ascii=False, indent=0)
print("nove:", made, "celkem:", len(T), "ke kontrole:", len(stav["chyby"]))

