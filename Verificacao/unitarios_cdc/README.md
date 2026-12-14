# Testbenches unitarios: reset_sync e cdc_sync

- `tb_reset_sync.sv`: assertion assincrona imediata, liberacao so apos 2 flancos de CLK (varias fases), glitch de 1 ns, reassertion durante a liberacao, ausencia de X.
- `tb_cdc_sync.sv`: latencia de 2 flancos (subida/descida, 38 fases de 0,5 ns), nivel estavel, pulso de 1 ciclo, reset assincrono limpando ff1/ff2, glitch de reset, ausencia de X.

Autochecantes (`$fatal` no primeiro erro, `PASS` ao final). Delays e `$fatal` apenas nos TBs.

```
./run.sh              # compila (iverilog -g2012) numa copia em $WORK e roda; exit != 0 se falhar
./run.sh --mutantes   # alem disso injeta 13 mutantes (copias) e exige que todos falhem
```

`WORK` padrao: diretorio temporario novo (`mktemp -d`); defina `WORK=<dir>` para fixar (o diretorio e recriado). Os modulos em `SystemVerilog/` nao sao alterados.
