# Estresse de clock (etapa 4a)

Exercita o handshake com clocks mais agressivos que os 7 pares fixos do runner/regressão
(razões até 1:20 e 20:1, períodos quase coprimos, fases variadas, bordas coincidentes).
Usa o `SystemVerilog/tb_handshake.sv` sem alterá-lo, chamando `vvp` direto com
`+A_HALF +B_HALF +PHASE_A +PHASE_B` (unidades: ns; HALF = meio período) e `+SEED`.

Execução (determinística: 20 configurações x 2 CASEs x 3 seeds = 120 execuções):

    python3 Scripts/estresse/executar_estresse.py --workdir <dir fora do repo>

- CASEs: `nominal_complete` (transferência completa) e `ordering_random` (ordenação com valid/ready aleatórios).
- Opções: `--seeds 1,7,42`, `--cases ...`, `--jobs 4`, `--out` (padrão `Scripts/estresse/resultados/`).
- `--workdir` recebe a cópia do RTL/TB, o binário, logs por execução e VCDs (VCD só é mantido em falha). Nada disso vai ao repo.
- Saída no repo: `resultados/resumo.json` e `resultados/resumo.log` (pequenos).
- Código de saída: 0 se tudo passa; 1 se alguma execução falha (PASS exige `PASS CASE=` no log, sem linha `FAIL`, exit 0); 2 se a compilação falhar.
- Timeout de parede por execução: máx(`--timeout-min`, escala pelo período mais lento + maior fase). O testbench tem
  watchdog interno de 2 ms simulados (`#2000000`), que não é alterado: períodos lentos acima de ~centenas de ns
  consomem esse orçamento (a maior configuração, 97/101, passa com folga).
