### nangate45: células por categoria (`SinteseLogica/orfs_nangate45/synth_stat.txt`)

| Categoria | Células | Área (µm²) | % da área |
|---|---:|---:|---:|
| Flip-flops | 587 | 2,714.3 | 53.8% |
| Multiplexadores | 1049 | 1,976.6 | 39.1% |
| Buffers e clock | 168 | 176.9 | 3.5% |
| Meio-somadores | 13 | 34.6 | 0.7% |
| Constantes | 1 | 0.5 | 0.0% |
| Lógica combinacional | 138 | 146.8 | 2.9% |
| **Total** | **1956** | **5,049.7** | 100% |

Área = quantidade × área unitária da Liberty; a soma confere com o `Chip area` do Yosys (5,049.744 µm²). Área sequencial informada pelo Yosys: 2,714.264 µm² (53.75%), igual à linha de flip-flops.

### nangate45: flip-flops por registrador do RTL (netlist de síntese: `1_2_yosys.v`)

| Registrador | Bits | Células |
|---|---:|---|
| `u_receiver.storage[i][i]` | 256 | 256× DFF_X1 |
| `u_sender.storage[i][i]` | 256 | 256× DFF_X1 |
| `u_receiver.DATA_OUT[i]` | 16 | 16× DFFR_X1 |
| `u_sender.DATA_LINK[i]` | 16 | 16× DFFR_X1 |
| `u_receiver.output_count[i]` | 5 | 5× DFFR_X1 |
| `u_receiver.receive_count[i]` | 5 | 5× DFFR_X1 |
| `u_receiver.state[i]` | 5 | 4× DFFR_X1, 1× DFFS_X1 |
| `u_sender.capture_count[i]` | 5 | 5× DFFR_X1 |
| `u_sender.state[i]` | 5 | 4× DFFR_X1, 1× DFFS_X1 |
| `u_sender.transfer_count[i]` | 5 | 5× DFFR_X1 |
| `u_ack_sync.sync_ff1` | 1 | 1× DFFR_X1 |
| `u_ack_sync.sync_ff2` | 1 | 1× DFFR_X1 |
| `u_receiver.ACK` | 1 | 1× DFFR_X1 |
| `u_receiver.OUT_DONE` | 1 | 1× DFFR_X1 |
| `u_receiver.OUT_VALID` | 1 | 1× DFFR_X1 |
| `u_receiver.RX_DONE` | 1 | 1× DFFR_X1 |
| `u_req_sync.sync_ff1` | 1 | 1× DFFR_X1 |
| `u_req_sync.sync_ff2` | 1 | 1× DFFR_X1 |
| `u_reset_a.reset_ff1` | 1 | 1× DFFS_X1 |
| `u_reset_a.reset_ff2` | 1 | 1× DFFS_X1 |
| `u_reset_b.reset_ff1` | 1 | 1× DFFS_X1 |
| `u_reset_b.reset_ff2` | 1 | 1× DFFS_X1 |
| `u_sender.REQ` | 1 | 1× DFFR_X1 |
| **Total** | **587** | |

### nangate45: multiplexadores classificados pela carga (netlist de síntese: `1_2_yosys.v`)

| Mux | Função (pela carga da saída) | Quantidade |
|---|---|---:|
| `MUX2_X1` | enable de escrita (D de `storage`) | 512 |
| `MUX2_X1` | árvore de leitura (alimenta outro mux) | 468 |
| `MUX2_X1` | carga de `DATA_LINK`/`DATA_OUT` | 16 |
| `MUX2_X1` | enable de contador | 6 |
| `MUX2_X1` | enable de controle (OUT_VALID) | 1 |
| `MUX2_X1` | enable de controle (ACK) | 1 |
| `MUX2_X1` | enable de controle (REQ) | 1 |
| `MUX2_X2` | árvore de leitura (alimenta outro mux) | 28 |
| `MUX2_X2` | carga de `DATA_LINK`/`DATA_OUT` | 16 |

| Bit | Pinos de seleção de mux alimentados |
|---|---:|
| `u_sender.transfer_count[0]` | 64 |
| `u_sender.transfer_count[1]` | 128 |
| `u_sender.transfer_count[2]` | 16 |
| `u_sender.transfer_count[3]` | 32 |
| `u_receiver.output_count[0]` | 64 |
