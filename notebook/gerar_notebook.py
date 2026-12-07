import nbformat as nbf

nb = nbf.v4.new_notebook()
cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md(r"""
# P3 · Afinador de instrumento (violão) com FFT

**UFMA · Processamento Digital de Sinais (EECP0018) · Turma 1 · 2026.2 · Prof. Renan Sousa Freire**

**Equipe:** [NOME DA EQUIPE] · **Projeto:** Afinador de instrumento

| Integrante | Matrícula |
|---|---|
| André Luís Aguiar do Nascimento | ________ |
| João Pedro Miranda Sousa | ________ |
| Manoel Lucas Pacheco Junior | ________ |
| Paulo Eduardo Lima Rabelo | ________ |
| Antônio Marcos Patrício Castro | ________ |

**Objetivo:** estimar a frequência fundamental $f_0$ de uma corda de violão tocada solta e o desvio, em cents, em relação à nota-alvo da afinação padrão.

**Roteiro do notebook**
1. Parâmetros e teoria resumida
2. Funções (leitura de áudio, FFT, detecção do pico, cents)
3. Conferência do cálculo à mão
4. Sinal sintético de controle (com resposta conhecida)
5. Sinal real gravado no celular (antes e depois de afinar)
6. Limitações
""")

md(r"""
## 1. Teoria resumida

Uma corda vibrando gera um sinal quase periódico: o espectro tem picos na fundamental $f_0$ e nos harmônicos $2f_0, 3f_0, \dots$

**DFT/FFT** de um trecho de $N$ amostras, janelado por $w[n]$ (Hann):

$$X[k]=\sum_{n=0}^{N-1} w[n]\,x[n]\,e^{-j2\pi kn/N},\qquad k=0,\dots,N-1$$

O bin $k$ corresponde à frequência $f_k = k\,\Delta f$, com **resolução** $\Delta f = f_s/N$. Só vale até a frequência de **Nyquist**, $f_s/2$.

**Desvio em cents** (1 semitom = 100 cents, 1 oitava = 1200 cents):

$$c = 1200\,\log_2\!\left(\frac{f_0}{f_{\text{alvo}}}\right)$$

**Interpolação parabólica do pico:** com as magnitudes em dB $\alpha=|X[k-1]|$, $\beta=|X[k]|$, $\gamma=|X[k+1]|$ em torno do bin de máximo,

$$p=\frac{1}{2}\,\frac{\alpha-\gamma}{\alpha-2\beta+\gamma},\qquad \hat f_0=(k+p)\,\Delta f,\qquad -\tfrac12\le p\le\tfrac12$$

**Modo corda:** como num afinador com a corda selecionada, procura o pico só entre $f_{\text{alvo}}/\sqrt2$ e $f_{\text{alvo}}\sqrt2$ (±6 semitons). Os harmônicos ficam fora dessa faixa, então não há erro de oitava. É o modo usado nas gravações, porque a corda vem do nome do arquivo.

**Produto harmônico do espectro (HPS):** $H[k]=\prod_{r=1}^{R}|X[rk]|$. Os harmônicos de $f_0$ se somam no bin de $f_0$, o que ajuda quando a fundamental é mais fraca que o 2º ou o 3º harmônico, como acontece na corda Mi grave captada pelo microfone do celular.

| Corda | Nota | $f_{\text{alvo}}$ (Hz) |
|---|---|---|
| 6ª | E2 | 82,41 |
| 5ª | A2 | 110,00 |
| 4ª | D3 | 146,83 |
| 3ª | G3 | 196,00 |
| 2ª | B3 | 246,94 |
| 1ª | E4 | 329,63 |
""")

code(r"""
# ===== Bibliotecas e parâmetros =====
import os, re, glob, subprocess
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.signal import resample_poly, get_window
from scipy.io import wavfile
from math import gcd

SEMENTE = 42                 # semente fixa para o ruído (reprodutibilidade)
FS = 4000                    # taxa de amostragem de análise (Hz), depois da decimação
N = 4096                     # tamanho do trecho analisado (amostras) -> ~1,02 s
DELTA_F = FS / N             # resolução em frequência (Hz)
F_MIN, F_MAX = 60.0, 1000.0  # faixa onde procuramos picos (Hz)

# Afinação padrão do violão (A4 = 440 Hz, temperamento igual)
CORDAS = {"E2": 82.41, "A2": 110.00, "D3": 146.83, "G3": 196.00, "B3": 246.94, "E4": 329.63}

print(f"fs = {FS} Hz | N = {N} | Δf = fs/N = {DELTA_F:.4f} Hz | Nyquist = {FS/2:.0f} Hz | duração do trecho = {N/FS:.3f} s")
""")

md("## 2. Funções")

code(r"""
def cents(f, f_ref):
    # Desvio em cents de f em relação a f_ref
    return 1200.0 * np.log2(f / f_ref)


def corda_mais_proxima(f):
    # Devolve (nome, f_alvo) da corda cuja nota está mais perto de f (em cents)
    nome = min(CORDAS, key=lambda c: abs(cents(f, CORDAS[c])))
    return nome, CORDAS[nome]


def espectro(x, fs=FS):
    # Aplica a janela de Hann e calcula a magnitude da FFT (só freqs. positivas)
    x = x - np.mean(x)                      # remove nível DC
    w = get_window("hann", len(x))
    X = np.fft.rfft(x * w)
    freqs = np.fft.rfftfreq(len(x), d=1/fs)  # f_k = k * fs / N
    return freqs, np.abs(X)


def interp_parabolica(mag, k):
    # Ajusta uma parábola aos 3 bins (em dB) em torno de k; devolve o deslocamento p em bins
    a, b, c = 20*np.log10(mag[k-1:k+2] + 1e-12)
    den = a - 2*b + c
    return 0.0 if den == 0 else 0.5 * (a - c) / den


F0_MIN, F0_MAX = 60.0, 400.0   # faixa das fundamentais do violão (com folga para cordas desafinadas)


def hps_log(mag, R=3):
    # Produto harmônico do espectro, em log (soma de logs = log do produto; evita underflow).
    # O harmônico r de f0 nem sempre cai exatamente no bin r·k, então pegamos o maior |X|
    # numa vizinhança de ±ceil(r/2) bins em torno de r·k.
    L = len(mag) // R
    h = np.log(mag[:L] + 1e-12)
    for r in range(2, R+1):
        tol = int(np.ceil(r/2))
        idx = np.arange(L) * r
        viz = np.stack([mag[np.clip(idx + d, 0, len(mag)-1)] for d in range(-tol, tol+1)])
        h += np.log(viz.max(axis=0) + 1e-12)
    return h


def maior_bin_perto(mag, k, raio=2):
    # Índice do maior |X| entre k-raio e k+raio
    return k - raio + int(np.argmax(mag[k-raio:k+raio+1]))


def estimar_f0(x, fs=FS, metodo="hps", f_alvo=None, R=3, interpolar=True):
    # Estima a frequência fundamental de x. Três modos:
    #   f_alvo dado   -> "modo corda": maior pico entre f_alvo/sqrt(2) e f_alvo*sqrt(2) (±6 semitons),
    #                    como um afinador com a corda escolhida; não sofre erro de oitava.
    #   metodo="pico" -> maior pico do espectro entre F_MIN e F_MAX.
    #   metodo="hps"  -> produto harmônico do espectro + checagem de sub-harmônicos (f0/2, f0/3).
    freqs, mag = espectro(x, fs)
    df = freqs[1] - freqs[0]

    if f_alvo is not None:
        k_min, k_max = int(np.ceil(f_alvo/np.sqrt(2)/df)), int(f_alvo*np.sqrt(2)/df)
        k = k_min + int(np.argmax(mag[k_min:k_max]))
    elif metodo == "pico":
        k_min, k_max = int(np.ceil(F_MIN/df)), int(F_MAX/df)
        k = k_min + int(np.argmax(mag[k_min:k_max]))
    else:
        k_min, k_max = int(np.ceil(F0_MIN/df)), int(F0_MAX/df)
        h = hps_log(mag, R)
        k = maior_bin_perto(mag, k_min + int(np.argmax(h[k_min:k_max])))
        # se houver pico relevante (>10% do escolhido) em k/2 ou k/3, o escolhido era um harmônico
        for d in (3, 2):
            if k // d >= k_min + 2:
                kd = maior_bin_perto(mag, k // d)
                if mag[kd] > 0.1 * mag[k] and abs(kd*d - k) <= d:
                    k = kd
                    break

    f_bin = k * df
    p = interp_parabolica(mag, k) if interpolar else 0.0
    return {"k": int(k), "f_bin": f_bin, "f_interp": (k + p) * df, "freqs": freqs, "mag": mag}


def carregar_audio(caminho, fs_saida=FS):
    # Lê qualquer formato de celular (.m4a do iPhone, .mp3/.ogg/.wav/.aac do Android) via ffmpeg,
    # converte para mono e reamostra para fs_saida com filtro antialiasing (resample_poly).
    tmp = "/tmp/_audio_tmp.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", caminho, "-ac", "1", tmp], check=True)
    fs_in, x = wavfile.read(tmp)
    x = x.astype(np.float64)
    if np.max(np.abs(x)) > 0:
        x /= np.max(np.abs(x))
    g = gcd(int(fs_in), int(fs_saida))
    y = resample_poly(x, fs_saida // g, int(fs_in) // g)   # ex.: 48000 -> 4000 = fator 1/12
    return y, int(fs_in)


def selecionar_trecho(x, n=N, fs=FS, pular_ataque=0.15):
    # Pega n amostras da parte sustentada da nota: começa pular_ataque segundos depois do pico do ataque
    i_pico = int(np.argmax(np.abs(x)))
    ini = i_pico + int(pular_ataque * fs)
    if ini + n > len(x):
        ini = max(0, len(x) - n)
    trecho = x[ini:ini+n]
    if len(trecho) < n:                      # gravação curta demais: completa com zeros
        trecho = np.pad(trecho, (0, n - len(trecho)))
    return trecho, ini
""")

md(r"""
## 3. Conferência do cálculo à mão

Feito no papel (item 6 do briefing):

* $\Delta f = f_s/N = 4000/4096 = 0{,}9766$ Hz; Nyquist $= f_s/2 = 2000$ Hz.
* Para A2 = 110 Hz: $k = 110/0{,}9766 = 112{,}64$, então o pico cai no bin $k=113$, ou seja, em $113 \times 0{,}9766 = 110{,}35$ Hz.
* Erro de quantização: $1200\log_2(110{,}35/110) \approx 5{,}5$ cents.
* Corda simulada em 112 Hz: $1200\log_2(112/110) \approx +31{,}2$ cents.

A célula abaixo refaz essas contas e confere o bin do pico na FFT de uma senoide pura de 110 Hz.
""")

code(r"""
k_teorico = 110 / DELTA_F
k_inteiro = int(round(k_teorico))
f_bin_teorico = k_inteiro * DELTA_F
print(f"Δf          = {DELTA_F:.4f} Hz")
print(f"k = f/Δf    = {k_teorico:.2f}  -> bin {k_inteiro}  -> {f_bin_teorico:.2f} Hz")
print(f"erro do bin = {f_bin_teorico-110:.2f} Hz = {cents(f_bin_teorico,110):.2f} cents")
print(f"112 Hz vs 110 Hz = {cents(112,110):+.2f} cents")

# Conferência com a FFT de verdade
n = np.arange(N)
seno = np.sin(2*np.pi*110*n/FS)
r = estimar_f0(seno, metodo="pico", interpolar=False)
print(f"\nFFT da senoide de 110 Hz: pico no bin k = {r['k']} ({r['f_bin']:.2f} Hz)")
assert r["k"] == k_inteiro, "o bin calculado à mão não confere com o código!"
print("OK: cálculo à mão confere com o código.")
""")

md(r"""
## 4. Sinal sintético de controle

Nota sintética com $f_0$ **conhecida**: fundamental e dois harmônicos (amplitudes 1; 0,5; 0,3), envoltória exponencial (imita o decaimento da corda) e ruído gaussiano com semente fixa, SNR = 20 dB. Mesmos $f_s$ e $N$ do sinal real.

Com o sintético dá para conferir se o código acha a fundamental certa e calcula os cents corretamente **antes** de olhar o sinal real.
""")

code(r"""
def nota_sintetica(f0, amps=(1.0, 0.5, 0.3), fs=FS, n=N, tau=0.8, snr_db=20, semente=SEMENTE):
    # Soma de harmônicos de f0 com envoltória exp(-t/tau) e ruído branco gaussiano na SNR pedida
    rng = np.random.default_rng(semente)
    t = np.arange(n) / fs
    x = sum(a * np.sin(2*np.pi*(h+1)*f0*t) for h, a in enumerate(amps)) * np.exp(-t/tau)
    p_sinal = np.mean(x**2)
    ruido = rng.normal(0, np.sqrt(p_sinal / 10**(snr_db/10)), n)
    return x + ruido

# --- caso principal: A2 afinada (110 Hz) e desafinada (112 Hz) ---
linhas = []
for f_real in (110.0, 112.0):
    x = nota_sintetica(f_real)
    r = estimar_f0(x)
    linhas.append({
        "f0 real (Hz)": f_real,
        "bin k": r["k"],
        "f0 só bin (Hz)": round(r["f_bin"], 3),
        "f0 interpolada (Hz)": round(r["f_interp"], 3),
        "erro só bin (cents)": round(cents(r["f_bin"], f_real), 2),
        "erro interp. (cents)": round(cents(r["f_interp"], f_real), 2),
        "desvio medido vs A2 (cents)": round(cents(r["f_interp"], 110.0), 2),
        "desvio real vs A2 (cents)": round(cents(f_real, 110.0), 2),
    })
tab_sint = pd.DataFrame(linhas)
tab_sint
""")

code(r"""
# Gráfico: sinal no tempo e espectro da A2 sintética
x = nota_sintetica(110.0)
r = estimar_f0(x)
t = np.arange(N) / FS

fig, ax = plt.subplots(1, 2, figsize=(13, 4))
ax[0].plot(t, x, lw=0.6)
ax[0].set(title="A2 sintética (110 Hz + harmônicos + ruído)", xlabel="t (s)", ylabel="amplitude")
ax[1].plot(r["freqs"], 20*np.log10(r["mag"]/r["mag"].max() + 1e-12), lw=0.8)
for h in (1, 2, 3):
    ax[1].axvline(110*h, color="gray", ls=":", lw=0.8)
ax[1].axvline(r["f_interp"], color="r", ls="--", label=f"f0 estimada = {r['f_interp']:.2f} Hz")
ax[1].set(xlim=(0, 500), ylim=(-80, 3), title="Espectro (janela de Hann)", xlabel="f (Hz)", ylabel="|X| (dB)")
ax[1].legend(); plt.tight_layout(); plt.show()
""")

code(r"""
# --- as 6 cordas sintéticas, desafinadas em -30, 0 e +20 cents ---
linhas = []
for nome, f_alvo in CORDAS.items():
    for d in (-30, 0, 20):
        f_real = f_alvo * 2**(d/1200)
        r = estimar_f0(nota_sintetica(f_real))
        c_med = cents(r["f_interp"], f_alvo)
        linhas.append({"corda": nome, "desvio real (c)": d, "desvio medido (c)": round(c_med, 2),
                       "erro (c)": round(c_med - d, 2), "erro (Hz)": round(r["f_interp"] - f_real, 3)})
tab6 = pd.DataFrame(linhas)
print(f"Erro máximo absoluto: {tab6['erro (c)'].abs().max():.2f} cents | {tab6['erro (Hz)'].abs().max():.3f} Hz")
tab6
""")

md(r"""
### 4.1 Caso difícil: fundamental fraca

No celular, a corda E2 (82 Hz) costuma sair com o 2º harmônico **mais forte** que a fundamental, porque o microfone pequeno capta mal os graves. Simulamos isso com amplitudes (0,3; 1,0; 0,6) e comparamos o maior pico simples, o HPS e o modo corda (busca só a ±6 semitons da nota escolhida).
""")

code(r"""
x = nota_sintetica(82.41, amps=(0.3, 1.0, 0.6))
r_pico = estimar_f0(x, metodo="pico")
r_hps = estimar_f0(x, metodo="hps")
r_corda = estimar_f0(x, f_alvo=82.41)
for nome, r in (("maior pico", r_pico), ("HPS", r_hps), ("modo corda", r_corda)):
    f = r["f_interp"]
    print(f"{nome:10s}: f0 = {f:7.2f} Hz -> corda mais próxima {corda_mais_proxima(f)[0]}, erro vs E2 = {cents(f, 82.41):+8.1f} cents")
""")

md(r"""
**Por que o pico certo muda com o HPS?** O maior pico simples olha só $|X[k]|$ e escolhe o 2º harmônico (164,8 Hz), que é o mais forte. O HPS avalia cada candidato $k$ pelo produto $|X[k]|\,|X[2k]|\,|X[3k]|$. Para o candidato 82 Hz, os três fatores caem em picos reais (f₀, 2f₀, 3f₀). Para o candidato 165 Hz, $|X[2k]|$ e $|X[3k]|$ caem em 330 e 495 Hz, onde só há ruído, e o produto despenca. A tabela mostra isso.
""")

code(r"""
freqs_, mag_ = espectro(x)
df_ = freqs_[1] - freqs_[0]
linhas = []
for cand in (82.41, 164.82):   # f0 verdadeira e o 2º harmônico (candidato a "oitava errada")
    k_ = int(round(cand/df_))
    fat = [mag_[maior_bin_perto(mag_, r*k_, raio=int(np.ceil(r/2)))] for r in (1, 2, 3)]
    linhas.append({"candidato (Hz)": cand, "|X[k]|": round(fat[0], 1), "|X[2k]|": round(fat[1], 1),
                   "|X[3k]|": round(fat[2], 1), "produto": f"{np.prod(fat):.3g}"})
pd.DataFrame(linhas)
""")

md(r"""
### 4.2 Compromisso tempo × frequência

Um $N$ maior melhora $\Delta f$, mas exige um trecho mais longo da nota, que vai decaindo. A tabela mostra o erro para A2 = 110,7 Hz (fora da grade de bins) com vários $N$.
""")

code(r"""
f_teste = 110.7
linhas = []
for n_ in (1024, 2048, 4096, 8192):
    r = estimar_f0(nota_sintetica(f_teste, n=n_))
    linhas.append({"N": n_, "duração (s)": round(n_/FS, 3), "Δf (Hz)": round(FS/n_, 3),
                   "erro só bin (c)": round(cents(r["f_bin"], f_teste), 2),
                   "erro interp. (c)": round(cents(r["f_interp"], f_teste), 2)})
pd.DataFrame(linhas)
""")

md(r"""
## 5. Sinal real (gravado no celular)

### Como gravar
* **iPhone:** app *Gravador* (Voice Memos). Em Ajustes → Gravador → Qualidade de Áudio, escolha **Sem Perda** (*Lossless*). O arquivo sai em `.m4a`.
* **Android:** gravador nativo do celular ou o app *Gravador de Voz* (Easy Voice Recorder). Se der para escolher, use WAV, 48 kHz. `.m4a` ou `.mp3` também funcionam.
* Ambiente silencioso, celular a cerca de 30 cm da boca do violão, **uma corda solta por arquivo**, cerca de 3 s. Toque e deixe soar.
* Grave cada corda **duas vezes**: desafinada de propósito (`antes`) e depois de afinada com um app afinador de referência (`depois`, ex.: GuitarTuna). Anote o que o app afinador mostra em cents.

### Nome dos arquivos
`<CORDA>_<antes|depois>.<ext>`, por exemplo `E2_antes.m4a`, `A2_depois.wav`. Cordas: `E2 A2 D3 G3 B3 E4`.

Envie os arquivos na célula abaixo (no Colab) ou arraste-os para a pasta `gravacoes/` no painel de arquivos.
""")

code(r"""
PASTA = "../gravacoes"
os.makedirs(PASTA, exist_ok=True)
try:
    from google.colab import files       # só existe no Colab
    enviados = files.upload()
    for nome, dados in enviados.items():
        with open(os.path.join(PASTA, nome), "wb") as f:
            f.write(dados)
except ImportError:
    print("Fora do Colab: coloque os arquivos manualmente na pasta", PASTA)
print(sorted(os.listdir(PASTA)))
""")

code(r"""
# Leitura do afinador de referência (app), em cents, para cada gravação. Preencham com o que o app mostrou.
# Deixe None se não anotou.
REFERENCIA_CENTS = {
    "E2_antes": None, "E2_depois": None,
    "A2_antes": None, "A2_depois": None,
    "D3_antes": None, "D3_depois": None,
    "G3_antes": None, "G3_depois": None,
    "B3_antes": None, "B3_depois": None,
    "E4_antes": None, "E4_depois": None,
}
""")

code(r"""
padrao = re.compile(r"^(E2|A2|D3|G3|B3|E4)_(antes|depois)\.\w+$", re.IGNORECASE)
arquivos = sorted(f for f in os.listdir(PASTA) if padrao.match(f))

resultados, espectros = [], {}
for arq in arquivos:
    corda, estado = padrao.match(arq).groups()
    corda, estado = corda.upper(), estado.lower()
    x, fs_original = carregar_audio(os.path.join(PASTA, arq))
    trecho, ini = selecionar_trecho(x)
    f_alvo = CORDAS[corda]
    r = estimar_f0(trecho, f_alvo=f_alvo)          # modo corda (a corda vem do nome do arquivo)
    r_auto = estimar_f0(trecho, metodo="hps")      # modo automático, para comparar
    c = cents(r["f_interp"], f_alvo)
    ref = REFERENCIA_CENTS.get(f"{corda}_{estado}")
    resultados.append({"arquivo": arq, "corda": corda, "estado": estado, "fs original (Hz)": fs_original,
                       "f0 estimada (Hz)": round(r["f_interp"], 2),
                       "f0 HPS automático (Hz)": round(r_auto["f_interp"], 2), "f alvo (Hz)": f_alvo,
                       "desvio (cents)": round(c, 1),
                       "app afinador (cents)": ref,
                       "|diferença vs app| (cents)": None if ref is None else round(abs(c - ref), 1)})
    espectros[arq] = r

if not resultados:
    print("Nenhuma gravação encontrada em", PASTA, "- confira os nomes dos arquivos (ex.: A2_antes.m4a).")
    tab_real = pd.DataFrame()
else:
    tab_real = pd.DataFrame(resultados)
tab_real
""")

code(r"""
# Espectro de cada gravação, com a f0 estimada e a nota-alvo
if espectros:
    n_ = len(espectros); cols = 2; lins = int(np.ceil(n_/cols))
    fig, axs = plt.subplots(lins, cols, figsize=(13, 3*lins), squeeze=False)
    for ax, (arq, r) in zip(axs.flat, espectros.items()):
        corda = arq[:2].upper()
        ax.plot(r["freqs"], 20*np.log10(r["mag"]/r["mag"].max() + 1e-12), lw=0.7)
        ax.axvline(CORDAS[corda], color="g", ls=":", label=f"alvo {CORDAS[corda]} Hz")
        ax.axvline(r["f_interp"], color="r", ls="--", label=f"f0 = {r['f_interp']:.2f} Hz")
        ax.set(xlim=(0, 1000), ylim=(-70, 3), title=arq, xlabel="f (Hz)", ylabel="dB")
        ax.legend(fontsize=8)
    for ax in list(axs.flat)[n_:]:
        ax.axis("off")
    plt.tight_layout(); plt.show()
""")

code(r"""
# Antes x depois: desvio em cents por corda e métricas finais
if len(tab_real):
    piv = tab_real.pivot_table(index="corda", columns="estado", values="desvio (cents)")
    piv = piv.reindex([c for c in CORDAS if c in piv.index])
    ax = piv.plot.bar(figsize=(9, 4), rot=0)
    ax.axhspan(-5, 5, color="g", alpha=0.15, label="±5 cents")
    ax.axhline(0, color="k", lw=0.8)
    ax.set(ylabel="desvio (cents)", title="Desvio em relação à nota-alvo: antes e depois de afinar")
    ax.legend(); plt.tight_layout(); plt.show()

    if "depois" in tab_real["estado"].values:
        d = tab_real[tab_real.estado == "depois"]["desvio (cents)"].abs()
        print(f"Depois de afinar: |desvio| médio = {d.mean():.1f} c, máximo = {d.max():.1f} c, "
              f"{(d < 5).sum()}/{len(d)} cordas com |desvio| < 5 c")
    dif = tab_real["|diferença vs app| (cents)"].dropna()
    if len(dif):
        print(f"Diferença para o app afinador: média = {dif.mean():.1f} c, máxima = {dif.max():.1f} c")
""")

md(r"""
## 6. Limitações (preencher com os resultados obtidos)

1. **Resolução × tempo:** $\Delta f = f_s/N$. Com $N=4096$, $\Delta f \approx 0{,}98$ Hz, cerca de 20 cents na corda E2 sem interpolação. Aumentar $N$ melhora a resolução, mas exige um trecho mais longo de uma nota que decai (seção 4.2). A interpolação parabólica reduz o erro, mas supõe um pico isolado e com bom SNR.
2. **Fundamental fraca e harmônicos:** o microfone do celular capta mal os graves, então o maior pico pode ser o 2º harmônico, que daria um erro de uma oitava (+1200 cents). O HPS corrige isso na maioria dos casos (seção 4.1), mas pode falhar quando a fundamental está muito atenuada. O modo corda evita o erro de oitava, mas exige saber qual corda está sendo tocada e só funciona se a corda estiver a menos de ±6 semitons do alvo.
3. **Inarmonicidade e afinação:** em corda real os harmônicos ficam um pouco acima de $h\,f_0$, o que tira o HPS do ponto ideal. Além disso, a altura da nota varia logo após o ataque, por isso o código pula 0,15 s depois do pico.
4. **Referência:** a "verdade" no sinal real é a leitura de um app afinador, que também tem erro próprio (resolução de exibição de alguns cents, estimador e microfone próprios, leitura que oscila com o decaimento da nota). Por isso, diferenças de poucos cents entre o nosso resultado e o app não indicam, sozinhas, qual dos dois está certo. Só o sinal sintético, com f₀ conhecida, mede o erro absoluto do método.
""")

nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nb["metadata"]["colab"] = {"name": "P3_NomeDaEquipe_Afinador.ipynb"}
nbf.write(nb, "P3_NomeDaEquipe_Afinador.ipynb")
print("ok")
