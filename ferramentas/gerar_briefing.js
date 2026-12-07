const fs = require('fs');
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType, AlignmentType, BorderStyle } = require('docx');

const FONT = "Arial";
const SZ = 21; // 10.5 pt
const W = 9638; // A4 width minus 2 cm margins each side
const C1 = 2300, C2 = W - C1;
const border = { style: BorderStyle.SINGLE, size: 4, color: "999999" };
const borders = { top: border, bottom: border, left: border, right: border };

const t = (text, o = {}) => new TextRun({ text, font: FONT, size: SZ, ...o });
const p = (runs, o = {}) => new Paragraph({ children: Array.isArray(runs) ? runs : [t(runs)], spacing: { before: 0, after: 60 }, ...o });

function row(label, paras) {
  return new TableRow({
    cantSplit: true,
    children: [
      new TableCell({ width: { size: C1, type: WidthType.DXA }, borders,
        shading: { fill: "E8EEF4", type: ShadingType.CLEAR, color: "auto" },
        margins: { top: 80, bottom: 80, left: 110, right: 110 },
        children: [p([t(label, { bold: true })])] }),
      new TableCell({ width: { size: C2, type: WidthType.DXA }, borders,
        margins: { top: 80, bottom: 80, left: 110, right: 110 },
        children: paras.map(x => p(x)) }),
    ],
  });
}

const membros = [
  "André Luís Aguiar do Nascimento",
  "João Pedro Miranda Sousa",
  "Manoel Lucas Pacheco Junior",
  "Paulo Eduardo Lima Rabelo",
  "Antônio Marcos Patrício Castro",
];

const rows = [
  row("1. Projeto e problema", [
    "Afinador de violão: identificar a frequência fundamental de uma corda tocada solta e informar o desvio, em cents, em relação à nota-alvo da afinação padrão (E2 82,41 Hz · A2 110,00 Hz · D3 146,83 Hz · G3 196,00 Hz · B3 246,94 Hz · E4 329,63 Hz). O problema real é afinar sem ouvido treinado nem afinador comercial, usando só o microfone do celular e o Colab.",
  ]),
  row("2. Técnica", [
    "FFT. A corda vibrando é um sinal quase periódico: o espectro tem picos na fundamental f₀ e nos harmônicos 2f₀, 3f₀… A FFT de um trecho janelado (janela de Hann, para reduzir o vazamento espectral) mostra esses picos; o pico da fundamental dá f₀ e o desvio é c = 1200·log₂(f₀/f_alvo). Para melhorar a precisão além de Δf, vamos testar interpolação parabólica nos três bins em torno do pico.",
  ]),
  row("3. Sinal real", [
    "Gravação, com o gravador do celular em WAV mono (a confirmar o app: Gravador do Android ou Voice Record Pro), das 6 cordas soltas de um violão, 3 s por corda, a cerca de 30 cm do microfone. Cada corda é gravada duas vezes: desafinada de propósito (“antes”) e depois de afinada com um afinador de referência (“depois”).",
    "Taxa de gravação fs = 48 000 Hz, decimada por 12 com scipy.signal.decimate (que já aplica filtro antialiasing) para fs = 4000 Hz. Trecho analisado: N = 4096 amostras (≈ 1,02 s), tirado da parte sustentada da nota, logo após o ataque.",
  ]),
  row("4. Sinal sintético", [
    "Nota A2 sintética em NumPy com os mesmos fs = 4000 Hz e N = 4096: senoides em 110, 220 e 330 Hz com amplitudes 1, 0,5 e 0,3, envoltória exponencial decrescente (imita o decaimento da corda) e ruído gaussiano com semente fixa (np.random.seed(42)), SNR de 20 dB. Uma segunda versão em 112 Hz simula a corda desafinada (+31,2 cents).",
    "Como f₀ é conhecida, o sintético confere se o código acha o pico certo (e não um harmônico) e se o cálculo de cents está correto, antes de usar o sinal real.",
  ]),
  row("5. Métrica e resultado esperado", [
    "Erro absoluto |f̂₀ − f₀| em Hz e em cents. No sintético: sem interpolação, erro ≤ Δf/2 ≈ 0,49 Hz (≈ 7,7 cents em 110 Hz); com interpolação parabólica, esperamos < 0,1 Hz (< 2 cents).",
    "No sinal real: comparar a f₀ estimada com a leitura do afinador de referência (app GuitarTuna ou afinador clip-on). “Antes”: desvio grande e de sinal correto (ex.: −30 cents se a corda estiver frouxa). “Depois”: |desvio| < 5 cents nas 6 cordas.",
  ]),
  row("6. Cálculo à mão", [
    "Resolução: Δf = fs/N = 4000/4096 = 0,9766 Hz. Nyquist: fs/2 = 2000 Hz (cobre até o 6º harmônico da corda E4).",
    "Para A2 = 110 Hz: k = f/Δf = 110/0,9766 = 112,64 → o pico cai no bin k = 113, que corresponde a 113 × 0,9766 = 110,35 Hz. Erro de quantização: 0,35 Hz, ou seja, 1200·log₂(110,35/110) ≈ 5,5 cents. Desvio da corda simulada em 112 Hz: 1200·log₂(112/110) ≈ +31,2 cents.",
    "Esses números serão conferidos no notebook (índice do pico de np.fft.rfft e valor em cents).",
  ]),
  row("7. Divisão e plano", [
    "André Luís: implementação da FFT, detecção do pico, interpolação e modo corda no Colab. João Pedro: geração do sinal sintético e cálculo das métricas. Manoel Lucas: gravações das 6 cordas (antes/depois) e leituras do afinador de referência. Paulo Eduardo: teoria e cálculo à mão, conferido contra o código. Antônio Marcos: relatório, Apêndices A e B e slides. Apresentadores: a definir (mínimo dois).",
    "Até 29/11: gravações feitas e sintético gerado. Até 01/12: FFT, detecção de f₀ e cents funcionando no sintético. Até 03/12: resultados no sinal real, figuras de espectro e tabela antes/depois. Até 04/12: relatório, apêndices e revisão do notebook do início ao fim. Entrega: sáb 05/12, 23h59.",
  ]),
  row("8. Dúvidas", [
    "Na corda E2 (82 Hz) o 2º ou 3º harmônico pode ser mais forte que a fundamental no microfone do celular: usar o produto harmônico do espectro (HPS) para escolher o pico conta como parte da técnica FFT?",
    "A interpolação parabólica do pico pode entrar no projeto, ou devemos ficar só com a resolução da FFT (aumentando N ou usando zero-padding)?",
    "Usar a leitura de um app afinador como “valor verdadeiro” do sinal real é aceitável como referência para a métrica?",
  ]),
];

const header = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 40 },
    children: [t("UFMA · Engenharia da Computação · Processamento Digital de Sinais (EECP0018) · Turma 1 · 2026.2 · Prof. Renan Sousa Freire", { size: 16, color: "555555" })] }),
  new Paragraph({ spacing: { before: 60, after: 40 }, children: [t("P3 · Briefing do projeto", { bold: true, size: 30 })] }),
  p([t("Equipe: ", { bold: true }), t("[NOME DA EQUIPE]"), t("   ·   Projeto: ", { bold: true }), t("Afinador de instrumento (violão) com FFT")]),
  p([t("Integrantes (nome completo e matrícula):", { bold: true })], { spacing: { before: 40, after: 20 } }),
  ...membros.map(m => p([t(`${m} — matrícula: ____________`)], { spacing: { before: 0, after: 10 }, indent: { left: 280 } })),
  new Paragraph({ spacing: { after: 100 }, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "1F4E79", space: 2 } }, children: [] }),
];

const doc = new Document({
  styles: { default: { document: { run: { font: FONT, size: SZ } } } },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1000, bottom: 1000, left: 1134, right: 1134 } } },
    children: [...header, new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [C1, C2], rows })],
  }],
});

Packer.toBuffer(doc).then(b => fs.writeFileSync(process.argv[2] || "P3_NomeDaEquipe_Briefing.docx", b));
