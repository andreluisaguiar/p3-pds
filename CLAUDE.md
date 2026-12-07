# P3 de PDS: Afinador de instrumento (violão) com FFT

Projeto da 3ª avaliação de **Processamento Digital de Sinais (EECP0018)**, UFMA, Engenharia da Computação, Turma 1, 2026.2, Prof. Renan Sousa Freire.
Idioma de tudo (código, comentários, documentos): **português do Brasil**.

## Equipe

Nome da equipe: **Grupo 1**. Matrículas preenchidas no notebook e no cálculo à mão (briefing já entregue, não alterado).

| Integrante | Responsabilidade |
|---|---|
| André Luís Aguiar do Nascimento | FFT, detecção do pico, interpolação e modo corda (seção 2 do notebook) |
| João Pedro Miranda Sousa | Sinal sintético e métricas (seção 4) |
| Manoel Lucas Pacheco Junior | Gravações das 6 cordas (antes/depois) e leituras do app afinador (seção 5) |
| Paulo Eduardo Lima Rabelo | Teoria e cálculo à mão |
| Antônio Marcos Patrício Castro | Relatório, Apêndices A e B, slides |

Detalhes e exemplos de cada função: `entregaveis/P3_Grupo1_Tarefas.pdf`.

## O que a especificação exige (resumo de `enunciado/PDS_P3-especificacao.pdf`)

- Pelo menos uma técnica (aqui: **FFT**); **sinal real** gravado pela equipe e **sinal sintético de controle**; **cálculo à mão** de um caso pequeno; comparação **antes/depois com métrica**; **≥ 2 limitações** justificadas.
- Entrega: **notebook Colab** executável do início ao fim, com os sinais incluídos ou por link, código comentado e semente fixa; **relatório PDF** de até 2 páginas (objetivo, teoria, cálculo à mão (pode ir em anexo), resultados com figura e métrica, conclusões e limitações, referências reais); **Apêndice A** (uso de IA: ferramenta, o que foi pedido, o que a equipe alterou ou validou); **Apêndice B** (divisão do trabalho e quem apresenta).
- Identificação (equipe, projeto, nomes completos e matrículas) no texto da entrega, na 1ª página do relatório e na 1ª célula do notebook. Nome dos arquivos: `P3_Grupo1_Projeto`.
- Apresentação: problema e sinais → teoria → cálculo à mão → implementação → resultados com métrica → limitações. No mínimo 2 falam; arguição individual vale 2,0 de 4,0.
- Nota: entrega 6,0 (teoria 1,5; cálculo à mão 1,5; código 1,5; resultados 1,0; relatório 0,5) + apresentação 4,0.
- Prazo da entrega na especificação: sáb 05/12, 23h59 (confirmar no SIGAA).
- Uso de IA permitido **se declarado**, e a equipe precisa saber explicar tudo.

**Slides (Google Slides):** https://docs.google.com/presentation/d/1LqU6cPVrQfa0nzjYP9ZWLiIxv2YrjzazduGOwlssYy4/edit?usp=sharing

## Estrutura

```
enunciado/      PDFs originais do professor (especificação + modelo do briefing). Não editar.
entregaveis/    Arquivos prontos: briefing (.docx/.pdf), cálculo à mão, tarefas por integrante
notebook/       P3_Grupo1_Codigo.ipynb (ENTREGÁVEL) + gerar_notebook.py (gera o .ipynb)
latex/          Fontes .tex do cálculo à mão e do PDF de tarefas
ferramentas/    gerar_briefing.js (docx-js) e simular_gravacoes.py (só para teste)
gravacoes/      Onde entram as gravações reais: <CORDA>_<antes|depois>.<ext>
```

**Fonte de verdade do notebook:** o próprio `notebook/P3_Grupo1_Codigo.ipynb` (salvo com as saídas). O `gerar_notebook.py` ficou desatualizado em 07/12 (não tem a leitura do app em Hz, a correção do clique final nem o download das gravações) e não deve ser rodado de novo.

## Decisões técnicas (já implementadas e validadas)

- Gravação no celular a 48 kHz → `resample_poly` para **fs = 4000 Hz** (fator 12, com filtro antialiasing). Nyquist de 2000 Hz cobre até o 6º harmônico do E4 (1977,78 Hz).
- Trecho de **N = 4096** amostras (1,024 s), escolhido 0,15 s depois do pico do ataque. **Δf = 0,9766 Hz**.
- **Janela de Hann** → `np.fft.rfft` → magnitude.
- **Interpolação parabólica** em dB nos 3 bins do pico: p = ½(α−γ)/(α−2β+γ).
- **Modo corda** (padrão para as gravações, a corda vem do nome do arquivo): busca o pico só entre f_alvo/√2 e f_alvo·√2. Evita erro de oitava.
- **HPS automático** (comparação): produto harmônico em log, R = 3, tolerância ±ceil(r/2) bins por harmônico, busca de f₀ entre 60 e 400 Hz, checagem de sub-harmônicos f/2 e f/3 (> 10% do pico).
- Desvio em cents: c = 1200·log₂(f/f_alvo). Afinação padrão: E2 82,41 · A2 110,00 · D3 146,83 · G3 196,00 · B3 246,94 · E4 329,63 Hz.
- Leitura de áudio via `ffmpeg` (aceita .m4a do iPhone, .mp3/.ogg/.wav do Android).
- Sinal sintético: harmônicos com amplitudes 1, 0,5 e 0,3; envoltória e^(−t/0,8); ruído gaussiano com SNR de 20 dB; `SEMENTE = 42`.

## Resultados já obtidos (validação)

- Cálculo à mão conferido por `assert`: 110 Hz cai no bin k = 113 (110,35 Hz), erro de +5,52 c; 112 Hz equivale a +31,19 c; interpolação dá 109,986 Hz (−0,22 c).
- Sintético, 6 cordas × {−30, 0, +20} cents: erro máximo de **0,27 cents**.
- E2 com fundamental fraca (0,3 / 1,0 / 0,6): o maior pico erra +1200 c (oitava); HPS e modo corda acertam (+0,4 c).
- Gravações **simuladas** (Karplus-Strong + passa-altas de 150 Hz, codificadas em m4a/mp3/wav): o modo corda bate com a f₀ verdadeira em ≤ 0,03 Hz nos 12 arquivos; o HPS falhou só em `E2_antes`.
- **Gravações reais** (Manoel, 12 arquivos `.mp4` a 48 kHz em `gravacoes/`; referência: app afinador do Cifra Club, que mostra **Hz**, guardado em `REFERENCIA_HZ` e convertido para cents no código): depois de afinar, |desvio| médio de **4,5 c** (máx. 10,7 c); MAE vs app de **6,1 c** no "depois" e 20,8 c no "antes" (maior diferença: E2_antes, 61 c).
- Em 4 gravações (A2_depois, B3_antes, D3_antes, E4_depois) o maior pico era o clique do botão de parar no fim do arquivo. `selecionar_trecho` procura o ataque ignorando os últimos 0,5 s; sem isso a A2_depois dava 114,37 Hz (+67 c) em vez de 109,50 Hz (−8 c).

## Pendências

Feitos em 07/12: gravações reais no notebook, download automático das gravações (`URL_BASE` aponta para `gravacoes/` deste repositório), seção 6 com números reais, relatório (`relatorio/main.tex`, PDF em `entregaveis/P3_Grupo1_Projeto.pdf`).

1. ~~Anexo do cálculo à mão no relatório~~ (feito: `entregaveis/P3_Grupo1_CalculoAMao.pdf` agora é o cálculo manuscrito digitalizado, e o `P3_Grupo1_Projeto.pdf` tem 6 páginas com ele como anexo).
2. Slides (Google Slides, link acima): atualizar com os números reais.
3. Entrega no SIGAA: ZIP com `P3_Grupo1_Projeto.pdf` e `P3_Grupo1_Codigo.ipynb` (+ pasta `gravacoes/`).

## Como rodar e testar localmente

```bash
pip install -r requirements.txt          # precisa de ffmpeg no PATH
cd notebook && python gerar_notebook.py  # regera o .ipynb
# teste com gravações simuladas (NÃO entregar como sinal real):
python ../ferramentas/simular_gravacoes.py gravacoes
jupyter nbconvert --to notebook --execute P3_Grupo1_Codigo.ipynb --output /tmp/exec.ipynb
```

- Para usar o modo corda nos testes, a pasta `gravacoes/` precisa estar ao lado do notebook (o código usa `PASTA = "gravacoes"`). Ajuste `PASTA` se for usar a pasta da raiz.
- PDFs LaTeX: `cd latex && pdflatex <arquivo>.tex`. O babel em português pode não estar instalado; o `.tex` do cálculo cai no padrão se não houver.
- Briefing .docx: `cd ferramentas && node gerar_briefing.js ../entregaveis/P3_Grupo1_Briefing.docx` (requer `npm install docx`).

## Convenções

- Notação dos slides e livro: ω = frequência digital (rad/amostra), f em Hz, fs = taxa de amostragem; Δf = fs/N.
- O notebook deve continuar simples e comentado, porque todos os integrantes precisam conseguir explicá-lo na arguição. Evitar bibliotecas além de numpy/scipy/matplotlib/pandas.
- Nunca apresentar gravações simuladas como sinal real.
