### sky130hd: células por categoria (`SinteseLogica/orfs_sky130hd/synth_stat.txt`)

| Categoria | Células | Área (µm²) | % da área |
|---|---:|---:|---:|
| Flip-flops | 587 | 17,259.1 | 75.8% |
| Multiplexadores | 162 | 3,245.6 | 14.3% |
| Buffers e clock | 64 | 310.3 | 1.4% |
| Meio-somadores | 13 | 162.7 | 0.7% |
| Constantes | 1 | 3.8 | 0.0% |
| Lógica combinacional | 332 | 1,775.5 | 7.8% |
| **Total** | **1159** | **22,756.8** | 100% |

Área = quantidade × área unitária da Liberty; a soma confere com o `Chip area` do Yosys (22,756.826 µm²). Área sequencial informada pelo Yosys: 17,259.053 µm² (75.84%), igual à linha de flip-flops.

### sky130hd: flip-flops por registrador do RTL (netlist de síntese: `1_2_yosys.v`)

| Registrador | Bits | Células |
|---|---:|---|
| `u_receiver.storage[i][i]` | 256 | 256× edfxtp_1 |
| `u_sender.storage[i][i]` | 256 | 256× edfxtp_1 |
| `u_receiver.DATA_OUT[i]` | 16 | 16× dfrtp_1 |
| `u_sender.DATA_LINK[i]` | 16 | 16× dfrtp_1 |
| `u_receiver.output_count[i]` | 5 | 5× dfrtp_1 |
| `u_receiver.receive_count[i]` | 5 | 5× dfrtp_1 |
| `u_receiver.state[i]` | 5 | 4× dfrtp_1, 1× dfstp_2 |
| `u_sender.capture_count[i]` | 5 | 5× dfrtp_1 |
| `u_sender.state[i]` | 5 | 4× dfrtp_1, 1× dfstp_2 |
| `u_sender.transfer_count[i]` | 5 | 5× dfrtp_1 |
| `u_ack_sync.sync_ff1` | 1 | 1× dfrtp_1 |
| `u_ack_sync.sync_ff2` | 1 | 1× dfrtp_1 |
| `u_receiver.ACK` | 1 | 1× dfrtp_1 |
| `u_receiver.OUT_DONE` | 1 | 1× dfrtp_1 |
| `u_receiver.OUT_VALID` | 1 | 1× dfrtp_1 |
| `u_receiver.RX_DONE` | 1 | 1× dfrtp_1 |
| `u_req_sync.sync_ff1` | 1 | 1× dfrtp_1 |
| `u_req_sync.sync_ff2` | 1 | 1× dfrtp_1 |
| `u_reset_a.reset_ff1` | 1 | 1× dfstp_2 |
| `u_reset_a.reset_ff2` | 1 | 1× dfstp_2 |
| `u_reset_b.reset_ff1` | 1 | 1× dfstp_2 |
| `u_reset_b.reset_ff2` | 1 | 1× dfstp_2 |
| `u_sender.REQ` | 1 | 1× dfrtp_1 |
| **Total** | **587** | |

### sky130hd: multiplexadores classificados pela carga (netlist de síntese: `1_2_yosys.v`)

| Mux | Função (pela carga da saída) | Quantidade |
|---|---|---:|
| `mux2_2` | alimenta lógica (o22ai_1) | 16 |
| `mux2_2` | enable de controle (ACK) | 1 |
| `mux2_2` | enable de controle (REQ) | 1 |
| `mux2i_1` | alimenta lógica (a31oi_1) | 16 |
| `mux4_2` | árvore de leitura (alimenta outro mux) | 64 |
| `mux4_2` | alimenta lógica (nand2_1) | 32 |
| `mux4_2` | alimenta lógica (o22ai_1) | 32 |

| Bit | Pinos de seleção de mux alimentados |
|---|---:|
| `u_sender.transfer_count[0]` | 64 |
| `u_sender.transfer_count[1]` | 64 |
| `u_sender.transfer_count[2]` | 32 |
| `u_receiver.output_count[0]` | 64 |
