import csv
import numpy as np
import scipy.io.wavfile as wf
import torch
from huggingface_hub import hf_hub_download
from transformers import AutoTokenizer, VitsModel

REPO = "ananddey/torongo-tts-as"
hf_hub_download(REPO, "assamese_normalizer.py", local_dir=".")
from assamese_normalizer import normalize_assamese_text

tok = AutoTokenizer.from_pretrained(REPO)
model = VitsModel.from_pretrained(REPO).eval()
model.config.speaking_rate = 0.9
sr = model.config.sampling_rate

def speak(text):
    ids = tok(normalize_assamese_text(text), return_tensors="pt")
    with torch.no_grad():
        return model(**ids).waveform.squeeze().numpy()

rows = list(csv.DictReader(open("questions.csv", encoding="utf-8")))[:3]
gap = np.zeros(int(sr * 0.6), dtype=np.float32)
parts = []
for n, r in enumerate(rows, 1):
    parts.append(speak(f"প্ৰশ্ন {n}। {r['question']}")); parts.append(gap)
    for letter, key in zip("কখগঘ", ["correct", "wrong1", "wrong2", "wrong3"]):
        parts.append(speak(f"{letter}। {r[key]}")); parts.append(gap)
    parts.append(speak(f"শুদ্ধ উত্তৰ, {r['correct']}")); parts.append(gap * 2)

audio = np.concatenate(parts)
audio = np.clip(audio * 32767, -32768, 32767).astype(np.int16)
wf.write("sample.wav", sr, audio)
print("done", len(audio) / sr, "seconds")
