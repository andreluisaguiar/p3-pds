# Gera as figuras dos slides reutilizando as funções do notebook (execução das células até a seção 4).
import json, sys, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
nb = json.load(open(os.path.join(raiz, "notebook", "P3_Grupo1_Afinador.ipynb")))
ns = {}
for c in nb["cells"]:
    src = "".join(c["source"])
    if c["cell_type"] == "markdown" and src.startswith("## 5"):
        break
    if c["cell_type"] == "code" and "plt.show" not in src:
        exec(src, ns)
estimar_f0, nota_sintetica, FS, N = ns["estimar_f0"], ns["nota_sintetica"], ns["FS"], ns["N"]
out = os.path.join(raiz, "slides", "figuras")
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})

# Fig 1: espectro da A2 sintética (110 Hz) e zoom no pico
x = nota_sintetica(110.0); r = estimar_f0(x)
fig, ax = plt.subplots(1, 2, figsize=(9, 3.2))
ax[0].plot(r["freqs"], 20*np.log10(r["mag"]+1e-12), lw=.8); ax[0].set_xlim(0, 500)
ax[0].set_xlabel("f (Hz)"); ax[0].set_ylabel("|X| (dB)"); ax[0].set_title("Espectro (A2 sintética)")
k = r["k"]; sl = slice(k-6, k+7)
ax[1].stem(r["freqs"][sl], r["mag"][sl], basefmt=" ")
ax[1].axvline(110, color="C3", ls="--", label="f₀ real = 110 Hz")
ax[1].axvline(r["f_interp"], color="C2", ls=":", label=f"interpolada = {r['f_interp']:.2f} Hz")
ax[1].set_xlabel("f (Hz)"); ax[1].set_title("Zoom: bins ao redor do pico"); ax[1].legend(fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(out, "espectro_a2.pdf")); plt.close(fig)

# Fig 2: E2 com fundamental fraca
x = nota_sintetica(82.41, amps=(0.3, 1.0, 0.6)); r = estimar_f0(x, metodo="hps")
fig, ax = plt.subplots(figsize=(6, 3))
ax.plot(r["freqs"], r["mag"], lw=.9); ax.set_xlim(0, 400)
for f, t, c in ((82.41, "f₀ (HPS)", "C2"), (164.8, "maior pico\n(oitava errada)", "C3")):
    ax.axvline(f, color=c, ls="--"); ax.text(f+4, ax.get_ylim()[1]*.85, t, color=c, fontsize=9)
ax.set_xlabel("f (Hz)"); ax.set_ylabel("|X|"); ax.set_title("E2 com fundamental fraca")
fig.tight_layout(); fig.savefig(os.path.join(out, "e2_hps.pdf")); plt.close(fig)

# Fig 3: erro vs N, só bin x interpolado
ns_ = (1024, 2048, 4096, 8192); eb, ei = [], []
for n_ in ns_:
    rr = estimar_f0(nota_sintetica(110.7, n=n_))
    eb.append(abs(ns["cents"](rr["f_bin"], 110.7))); ei.append(abs(ns["cents"](rr["f_interp"], 110.7)))
fig, ax = plt.subplots(figsize=(5, 3))
ax.plot(ns_, eb, "o-", label="só o bin"); ax.plot(ns_, ei, "s-", label="com interpolação")
ax.set_xscale("log", base=2); ax.set_xticks(ns_); ax.set_xticklabels(ns_)
ax.set_xlabel("N (amostras)"); ax.set_ylabel("|erro| (cents)"); ax.legend(); ax.set_title("Erro × N (f₀ = 110,7 Hz)")
fig.tight_layout(); fig.savefig(os.path.join(out, "erro_vs_n.pdf")); plt.close(fig)
print("figuras ok")
