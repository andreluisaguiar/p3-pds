# SÓ PARA TESTE (não entregar como sinal real!): simula gravações de celular com Karplus-Strong a 48 kHz, codifica em m4a/mp3/wav
import numpy as np, subprocess, os, sys
from scipy.io import wavfile
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
fs = 48000
rng = np.random.default_rng(1)
CORDAS = {"E2": 82.41, "A2": 110.00, "D3": 146.83, "G3": 196.00, "B3": 246.94, "E4": 329.63}
def ks(f, dur=3.0):
    # Karplus-Strong com atraso fracionário (allpass) para frequência exata
    n = int(dur*fs); P = fs/f; L = int(np.floor(P - 0.5)); frac = P - 0.5 - L
    a = (1-frac)/(1+frac)
    buf = rng.uniform(-1, 1, L); y = np.zeros(n); prev_in = prev_out = 0.0
    for i in range(n):
        s = buf[i % L]
        avg = 0.5*(s + (buf[(i+1) % L]))
        out_ap = a*avg + prev_in - a*prev_out; prev_in, prev_out = avg, out_ap
        y[i] = s; buf[i % L] = 0.996*out_ap
    # microfone de celular: atenua graves (passa-altas 1ª ordem em ~150 Hz)
    from scipy.signal import butter, lfilter
    b, aa = butter(1, 150/(fs/2), "high"); y = lfilter(b, aa, y)
    y = np.concatenate([np.zeros(int(0.3*fs)), y]); y += rng.normal(0, 0.01*np.std(y), len(y))
    return y/np.max(np.abs(y))
desv = {}
for i, (c, f) in enumerate(CORDAS.items()):
    for est, d in (("antes", -35 + 12*i), ("depois", rng.uniform(-3, 3))):
        y = ks(f*2**(d/1200)); w = f"/tmp/{c}_{est}.wav"
        desv[f"{c}_{est}"] = (d, f*2**(d/1200))
        wavfile.write(w, fs, (y*30000).astype(np.int16))
        ext = ["m4a", "mp3", "wav"][i % 3]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", w, os.path.join(out, f"{c}_{est}.{ext}")], check=True)
# Obs.: o Karplus-Strong sai alguns cents agudo; a f0 'verdadeira' de cada arquivo deve ser medida
# com FFT longa no WAV de 48 kHz (/tmp/<corda>_<estado>.wav), não pela f nominal abaixo.
with open(os.path.join(out, "verdade_nominal.csv"), "w") as fcsv:
    fcsv.write("arquivo,desvio_nominal_cents,f_nominal_hz\n")
    for k, (d, fn) in desv.items():
        fcsv.write(f"{k},{d:.2f},{fn:.4f}\n"); print(k, round(d, 1), round(fn, 3))
