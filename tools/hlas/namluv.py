"""Namluví věty z texty.json volným českým hlasem Piper (cs_CZ-jirka-medium, CC0) do hlas/*.mp3."""
import json, os, subprocess, tempfile, wave
from piper import PiperVoice, SynthesisConfig

T = json.load(open("tools/hlas/texty.json", encoding="utf-8"))
os.makedirs("hlas", exist_ok=True)
for f in os.listdir("hlas"):
    if f.endswith(".mp3") and f[:-4] not in T:
        os.remove("hlas/" + f)
voice = PiperVoice.load("cs_CZ-jirka-medium.onnx")
cfg = SynthesisConfig(length_scale=1.12, noise_scale=0.5, noise_w_scale=0.6)
made = 0
for key, text in T.items():
    out = f"hlas/{key}.mp3"
    if os.path.exists(out):
        continue
    with tempfile.NamedTemporaryFile(suffix=".wav") as w:
        with wave.open(w.name, "wb") as f:
            voice.synthesize_wav(text, f, syn_config=cfg)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", w.name, "-af",
                        "loudnorm=I=-16:TP=-1.5,adelay=40,apad=pad_dur=0.12", "-ac", "1", "-ar", "22050", "-b:a", "40k", out], check=True)
    made += 1
print("nove:", made, "celkem:", len(T))
