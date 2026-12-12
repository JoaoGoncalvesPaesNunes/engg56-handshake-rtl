# Síntese lógica (Etapa 3)

Análise da síntese lógica do módulo de topo `handshake_top` com o Yosys, mapeada para as duas plataformas do fluxo físico: **Nangate45** e **Sky130HD**.

## Origem dos dados

A síntese analisada é a que o ORFS executa no início do fluxo físico (`make -f Makefile.physical synth`), que é a netlist efetivamente usada no floorplan, placement e roteamento (Guia de utilização, §4.3 e §5.1). Ela foi rodada na VM da disciplina pelo João nos PRs #9 e #10, com os mesmos cinco RTL de `SystemVerilog/`.

| Item | Nangate45 | Sky130HD |
|---|---|---|
| Ferramenta | Yosys 0.68+ (sha1 a5af9d690), ABC com `abc_speed.script` | idem |
| Biblioteca | `NangateOpenCellLibrary_typical.lib` | `sky130_fd_sc_hd` (ORFS) |
| Execução de origem | branch `etapa4/nangate45`, commit 37ec4b5 | branch `etapa4/sky130hd`, commit 005af96 |
| Arquivos copiados para cá | [`orfs_nangate45/`](orfs_nangate45/) | [`orfs_sky130hd/`](orfs_sky130hd/) |

Em cada pasta estão o relatório `synth_stat.txt` (células e área), `synth_check.txt` (0 problemas), o log `1_2_yosys.log` e o `inventario.md` gerado por [`Scripts/analisar_sintese.py`](../Scripts/analisar_sintese.py).

## Passos executados pelo Yosys

Pelo `1_2_yosys.log`, o script de síntese do ORFS faz, nesta ordem:

1. **Leitura e elaboração**: `read` do SystemVerilog e `hierarchy -check -top handshake_top`.
2. **Síntese genérica** (`synth`): `proc` converte os `always_ff`/`always_comb` em flip-flops e multiplexadores; `flatten` achata a hierarquia; `opt` remove lógica redundante; `fsm` extrai e recodifica as máquinas de estados; `wreduce`, `alumacc` e `share` tratam os somadores e comparadores dos contadores.
3. **Mapeamento dos flip-flops** (`dfflibmap`): cada flip-flop genérico vira uma célula sequencial da biblioteca.
4. **Mapeamento da lógica combinacional** (`abc` com a Liberty da plataforma).
5. **Acabamento**: `hilomap` (constantes), `insbuf`, `check` e `stat -liberty`.

O `check` final não encontrou problemas, e nenhum latch foi inferido.

## Resultados

### Células por categoria

| Categoria | Nangate45: células | Nangate45: área (µm²) | Sky130HD: células | Sky130HD: área (µm²) |
|---|---:|---:|---:|---:|
| Flip-flops | 587 | 2.719,0 (53,8%) | 587 | 17.287,7 (76,0%) |
| Multiplexadores | 1.049 | 1.976,6 (39,1%) | 162 | 3.242,8 (14,3%) |
| Buffers | 168 | 176,9 (3,5%) | 64 | 310,3 (1,4%) |
| Meio-somadores | 13 | 34,6 (0,7%) | 13 | 162,7 (0,7%) |
| Outras portas lógicas | 139 | 147,3 (2,9%) | 333 | 1.779,3 (7,8%) |
| **Total** | **1.956** | **5.049,7** | **1.159** | **22.756,8** |

"Outras portas lógicas" inclui a célula de constante (`LOGIC0_X1` / `conb_1`). As tabelas completas, célula por célula, estão em `orfs_*/synth_stat.txt` e `orfs_*/inventario.md`.

### Flip-flops por registrador do RTL

Os 587 flip-flops aparecem com o nome do registrador do RTL na netlist, o que permite conferir cada um:

| Registrador | Bits | Nangate45 | Sky130HD |
|---|---:|---|---|
| `u_sender.storage` (banco de 16×16) | 256 | `DFF_X1` | `edfxtp_1` |
| `u_receiver.storage` (banco de 16×16) | 256 | `DFF_X1` | `edfxtp_1` |
| `u_sender.DATA_LINK` (barramento bundled-data) | 16 | `DFFR_X1` | `dfrtp_1` |
| `u_receiver.DATA_OUT` | 16 | `DFFR_X1` | `dfrtp_1` |
| `capture_count`, `transfer_count`, `receive_count`, `output_count` | 4 × 5 | `DFFR_X1` | `dfrtp` |
| `u_sender.state`, `u_receiver.state` | 2 × 5 | 4 `DFFR_X1` + 1 `DFFS_X1` cada | 4 `dfrtp_1` + 1 `dfstp_2` cada |
| `REQ`, `ACK`, `OUT_VALID`, `RX_DONE`, `OUT_DONE` | 5 | `DFFR_X1` | `dfrtp_1` |
| `u_req_sync.sync_ff1/ff2`, `u_ack_sync.sync_ff1/ff2` | 4 | `DFFR_X1` | `dfrtp_1` |
| `u_reset_a.reset_ff1/ff2`, `u_reset_b.reset_ff1/ff2` | 4 | `DFFS_X1` | `dfstp_2` |
| **Total** | **587** | | |

`DFFR` / `dfrtp` têm reset assíncrono (zera); `DFFS` / `dfstp` têm set assíncrono (vai a 1); `DFF_X1` não tem reset; `edfxtp` é um flip-flop com enable embutido e sem reset.

## Discussão

### Registradores de armazenamento

Os dois bancos `storage[0:15]` de 16 bits somam **512 flip-flops**, a maior parte do circuito: 54% da área na Nangate45 e 76% na Sky130HD. Eles foram mapeados **sem reset** (`DFF_X1` / `edfxtp_1`), como previsto no RTL: o reset não apaga os bancos, só zera os contadores, e o conteúdo antigo fica inválido até um bloco novo ser completado (ver `Documentacao/RESET_E_CDC.md`). Isso economiza área, porque o flip-flop sem reset é menor.

Cada palavra só é gravada quando o contador aponta para ela, então cada bit precisa de um **enable**. As duas bibliotecas resolvem isso de formas diferentes:

- **Nangate45** não tem flip-flop com enable. O Yosys usa `DFF_X1` com um `MUX2` na entrada que realimenta a saída quando não há escrita. Na netlist, os **512 muxes de enable** estão ligados direto ao pino D de cada bit de `storage`; por exemplo, `storage[5][3]` recebe um `MUX2_X1` com entradas `storage[5][3]` (mantém) e `data_link[3]` (grava).
- **Sky130HD** tem `edfxtp_1`, um flip-flop com enable embutido. Por isso a Sky130HD tem só 162 multiplexadores contra 1.049 da Nangate45, mas cada `edfxtp_1` ocupa cerca de 30 µm² contra 4,5 µm² do `DFF_X1` (ver tabela de área por célula).

### Leitura dos bancos (multiplexadores)

Ler uma palavra do banco pelo índice do contador é um multiplexador 16:1 em cada um dos 16 bits, e há dois bancos (`DATA_LINK <= storage[transfer_count]` e `DATA_OUT <= storage[output_count]`).

- **Nangate45**: os muxes restantes se dividem em **505 nas árvores de leitura** (mux alimentando mux; o mínimo seria 2 × 16 × 15 = 480 `MUX2`) e **32 na carga de `DATA_LINK` e `DATA_OUT`**. Os 44 `MUX2_X2` são versões de maior força escolhidas pelo ABC.
- **Sky130HD**: a árvore usa `mux4_2` (128 = 4 por bit × 32 bits no primeiro nível), completada por `mux2`, `mux2i` e portas `a221o`/`o22ai`. Isso explica o número maior de "outras portas lógicas" nesta plataforma.

Os **buffers** (168 na Nangate45) são inseridos pelo ABC para distribuir os sinais de seleção e de enable, que têm muitas cargas: o bit menos significativo de `transfer_count` seleciona 128 muxes do primeiro nível da árvore de leitura do Sender (8 por bit × 16 bits), e cada enable de escrita alcança os 16 bits de uma palavra.

### Contadores

Os quatro contadores de 5 bits (`capture_count`, `transfer_count`, `receive_count`, `output_count`) viraram 20 flip-flops com reset assíncrono. O incremento de +1 foi mapeado em **meio-somadores** (13 `HA_X1` / `ha_1`) e portas XOR/XNOR, e as comparações do RTL (`== 15`, `< 16`) viraram pequenas redes de NAND/NOR/AOI. Por isso a lógica dos contadores é menos de 1% da área.

### Máquinas de estados

No RTL, os dois `state` são enums de 3 bits (6 estados cada). Na netlist, cada um tem **5 flip-flops**, e o bit `state[0]` é um flip-flop com **set** (`DFFS_X1` / `dfstp_2`) em vez de reset. Isso indica que o passo `fsm` do Yosys reconheceu as duas FSMs e as **recodificou**: o estado inicial (`S_CAPTURE` / `R_WAIT_REQ`) passou a ser representado por um bit que vai a 1 no reset, típico de codificação one-hot.

O log do ORFS é resumido e não traz o relatório `fsm_info`, então não dá para afirmar daqui qual foi a codificação exata, nem por que ficaram 5 bits e não 6. A recodificação explica a diferença em relação à checagem preliminar (`LOGS/precheck_02`), que não rodava o passo `fsm`: lá eram 583 bits sequenciais, aqui são 587 (+2 bits em cada FSM).

`IN_READY` não aparece entre os flip-flops porque é combinacional no RTL (`always_comb` do Sender).

### Sincronizadores

As quatro cadeias de dois flip-flops foram **preservadas** com os nomes do RTL, o que permite identificá-las na netlist e no SDC:

```verilog
// Nangate45, 6_final.v (trecho)
DFFR_X1 \u_req_sync.sync_ff1$_DFF_PP0_  (.D(req), .CK(clknet_leaf_33_CLK_B), .Q(\u_req_sync.sync_ff1 ), ...);
DFFR_X1 \u_req_sync.sync_ff2$_DFF_PP0_  (.D(\u_req_sync.sync_ff1 ), ...);
DFFR_X1 \u_ack_sync.sync_ff1$_DFF_PP0_  (.D(ack), .CK(clknet_leaf_33_CLK_A), .Q(\u_ack_sync.sync_ff1 ), ...);
```

- **REQ e ACK**: `sync_ff1` recebe o sinal do outro domínio direto no pino D e é clocado pelo clock de destino (`req` em `CLK_B`, `ack` em `CLK_A`); `sync_ff2` recebe só `sync_ff1`, sem lógica no meio. É a estrutura exigida no §3.3 do enunciado.
- **Reset**: os quatro flip-flops dos `reset_sync` são `DFFS` / `dfstp`, com set assíncrono ligado a `RESET`. Assim o reset interno vai a 1 na hora (assertion assíncrona) e só volta a 0 depois de duas bordas do clock local (deassertion síncrona), como pede o §3.5.

O atributo `ASYNC_REG` do RTL não muda o mapeamento no Yosys; o que garante a cadeia é a própria estrutura, que nenhuma otimização tinha como fundir. O tratamento desses caminhos no SDC está nos PRs #9 e #10.

## Nangate45 × Sky130HD

| Métrica | Nangate45 | Sky130HD | Razão |
|---|---:|---:|---:|
| Células | 1.956 | 1.159 | 0,59× |
| Área das células (µm²) | 5.049,7 | 22.756,8 | 4,5× |
| Área sequencial | 53,8% | 75,8% | |
| Flip-flops | 587 | 587 | igual |
| Multiplexadores | 1.049 | 162 | 0,15× |

O número de flip-flops é idêntico, porque vem direto do RTL. A Sky130HD usa **menos células** porque tem flip-flops com enable e mux de 4 entradas, mas cada célula é bem maior (nó de 130 nm contra 45 nm), então a área total é 4,5 vezes maior.

## Limitações

- **Não foi rodada a síntese independente** do Guia (`make -f Makefile.synth view_rtl` e `view_mapped`), nem foram tirados prints dos esquemáticos, porque a VM não estava acessível durante esta etapa. A síntese analisada é a do ORFS, que é a que alimenta o fluxo físico. Para completar na VM: copiar o `Makefile.synth` do `ENGG56/Exemplo`, trocar os fontes e o topo para `handshake_top`, e rodar os dois alvos.
- **O inventário de flip-flops usa a netlist final** (`6_final.v`) do fluxo físico, porque a netlist de saída da síntese (`1_synth.v`) não foi guardada no repositório. O conjunto de flip-flops é o mesmo (587 nas duas, iguais ao `synth_stat.txt`), mas o redimensionamento do fluxo físico pode ter trocado o tamanho de algumas células (por exemplo, dois bits de `transfer_count` aparecem como `dfrtp_2` na Sky130HD).

## Como reproduzir as tabelas

```bash
# netlists finais dos PRs #9 e #10
git show origin/etapa4/nangate45:SinteseFisica/nangate45/evidencias/artefatos/results/nangate45/handshake_top/base/6_final.v > /tmp/nangate45_6_final.v
git show origin/etapa4/sky130hd:SinteseFisica/sky130hd/evidencias/artefatos/results/sky130hd/handshake_top/base/6_final.v > /tmp/sky130hd_6_final.v

python Scripts/analisar_sintese.py --plataforma nangate45 \
  --stat SinteseLogica/orfs_nangate45/synth_stat.txt --netlist /tmp/nangate45_6_final.v \
  --saida SinteseLogica/orfs_nangate45/inventario.md
python Scripts/analisar_sintese.py --plataforma sky130hd \
  --stat SinteseLogica/orfs_sky130hd/synth_stat.txt --netlist /tmp/sky130hd_6_final.v \
  --saida SinteseLogica/orfs_sky130hd/inventario.md
```
