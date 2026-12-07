# Áudio de violão da web (SÓ PARA TESTE)

**Não é gravação da equipe.** Não usar como sinal real no relatório, nos slides nem em `gravacoes/`.

- **Original:** `Guitar_Standard_Tuning.ogg`, as 6 cordas soltas em sequência (E2 A2 D3 G3 B3 E4), 44,1 kHz estéreo, 14,7 s.
- **Fonte:** https://commons.wikimedia.org/wiki/File:Guitar_Standard_Tuning.ogg (Wikimedia Commons)
- **Licença:** CC BY-SA 3.0. Se aparecer em algum entregável, citar a fonte e a licença.
- **`notas/`:** as 6 notas cortadas do original (ataque − 0,05 s até ataque + 0,98 s), nomeadas `<CORDA>_antes.wav`. Só há "antes", sem leitura de app afinador.

## Como testar o notebook

No notebook, troque a pasta na célula da seção 5 e rode as células seguintes:

```python
PASTA = "../testes/audio_web/notas"   # caminho a partir de notebook/
```

Lembre de voltar para `PASTA = "gravacoes"` depois.

## Resultado esperado (modo corda, medido em 06/12/2026)

E2 −2,0 c · A2 +0,3 c · D3 −1,6 c · G3 +0,9 c · B3 −0,5 c · E4 +0,4 c.
Na A2, D3 e G3 o maior pico do espectro é o 2º harmônico (erro de oitava no método "pico"); o modo corda e o HPS acertam.
