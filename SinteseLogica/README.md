# Síntese lógica (Etapa 3)

Análise da síntese lógica do módulo de topo `handshake_top` com o Yosys, mapeada para as duas plataformas do fluxo físico: **Nangate45** e **Sky130HD**.

## Origem dos dados

Todos os arquivos desta pasta foram **gerados pelo script versionado** [`scripts/sintese_logica.sh`](scripts/sintese_logica.sh) (2026-12-12), rodando no Docker `openroad/orfs:latest` (Yosys 0.68+post, sha1 a5af9d690, o mesmo das execuções da VM) com os mesmos cinco RTL de `SystemVerilog/` e o `config.mk`/SDC de [`SinteseFisica/<plataforma>/`](../SinteseFisica/). Só roda a etapa `synth` do ORFS; o fluxo físico não é executado. A fonte de cada arquivo é, portanto, uma só: o script, a partir do RTL e do `config.mk` deste repositório.

Os `synth_stat.txt` regenerados são idênticos aos produzidos pela síntese do ORFS nas execuções físicas da VM (`SinteseFisica/*/evidencias`); só mudou a numeração do passo no título (23 em vez de 21).

| Item | Nangate45 | Sky130HD |
|---|---|---|
| Ferramenta | Yosys 0.68+post (sha1 a5af9d690), ABC com `abc_speed.script` | idem |
| Biblioteca | `NangateOpenCellLibrary_typical.lib` | `sky130_fd_sc_hd__tt_025C_1v80.lib` |
| Restrições da síntese | `abc.constr`: driver `BUF_X1`, carga 3,898 | `abc.constr`: driver `buf_1`, carga 5 |
| Pasta | [`orfs_nangate45/`](orfs_nangate45/) | [`orfs_sky130hd/`](orfs_sky130hd/) |

Em cada pasta de plataforma estão `synth_stat.txt` (células e área), `synth_check.txt` (0 problemas), `1_2_yosys.log`, `abc.constr`, `areas_liberty.txt` (área unitária de cada célula, extraída da Liberty), a **netlist de síntese `1_2_yosys.v`** e dois inventários gerados por [`Scripts/analisar_sintese.py`](../Scripts/analisar_sintese.py): `inventario.md` (a partir da netlist de síntese, é a referência deste README) e `inventario_pos_fisico.md` (a partir da `6_final.v` de [`SinteseFisica/`](../SinteseFisica/), só para comparação). Em [`generica/`](generica/) estão as saídas da síntese genérica.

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

Área = quantidade × área unitária da Liberty (o `stat` do Yosys imprime a coluna de área arredondada a 3 algarismos nas linhas grandes, como `2.32E+03`, o que não serve para somar). O script confere que as categorias somam o `Chip area` do Yosys e que a categoria de flip-flops é igual à "área usada em elementos sequenciais".

| Categoria | Nangate45: células | Nangate45: área (µm²) | Sky130HD: células | Sky130HD: área (µm²) |
|---|---:|---:|---:|---:|
| Flip-flops | 587 | 2.714,3 (53,8%) | 587 | 17.259,1 (75,8%) |
| Multiplexadores | 1.049 | 1.976,6 (39,1%) | 162 | 3.245,6 (14,3%) |
| Buffers | 168 | 176,9 (3,5%) | 64 | 310,3 (1,4%) |
| Meio-somadores | 13 | 34,6 (0,7%) | 13 | 162,7 (0,7%) |
| Outras portas lógicas | 139 | 147,3 (2,9%) | 333 | 1.779,3 (7,8%) |
| **Total** | **1.956** | **5.049,7** | **1.159** | **22.756,8** |

"Outras portas lógicas" inclui a célula de constante (`LOGIC0_X1` / `conb_1`). As tabelas completas estão em `orfs_*/inventario.md` e, célula por célula, em `orfs_*/synth_stat.txt`.

### Flip-flops por registrador do RTL

Os 587 flip-flops aparecem com o nome do registrador do RTL na **netlist de síntese** (`1_2_yosys.v`), o que permite conferir cada um (as contagens são as mesmas na `6_final.v` pós-físico, exceto o tamanho de dois FFs, ver "Limitações"):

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

Ler uma palavra do banco pelo índice do contador é um multiplexador 16:1 em cada um dos 16 bits, e há dois bancos (Sender: `DATA_LINK <= storage[transfer_count]`; Receiver: `DATA_OUT <= storage[0]` em `R_PREP_OUTPUT` e `DATA_OUT <= storage[output_count[3:0] + 1]` em `R_OUTPUT`, `receiver.sv`). Cada `MUX2` da Nangate45 foi classificado pelo que sua saída alimenta (atravessando buffers e inversores) na netlist de síntese; o resultado é o mesmo na `6_final.v`:

| Função dos 1.049 `MUX2` da Nangate45 | Quantidade |
|---|---:|
| Enable de escrita: saída no D de um bit de `storage` | 512 |
| Árvores de leitura 16:1: saída em outro mux (468 `MUX2_X1` + 28 `MUX2_X2`) | 496 |
| Carga de `DATA_LINK` / `DATA_OUT`: saída no D de um desses 32 FFs (16 `X1` + 16 `X2`) | 32 |
| Enable dos contadores (2 em cada um de `capture_count`, `transfer_count`, `receive_count`) | 6 |
| Enable de controle (`REQ`, `ACK`, `OUT_VALID`, 1 cada) | 3 |

O mínimo de uma árvore 16:1 pura é 15 `MUX2`, ou 480 nas 32 árvores; as classes "árvore" e "carga" somam 528, 48 a mais. A decomposição é compatível com o RTL (aritmética, não medida mux a mux): Sender, 240 (árvore 15 × 16, igual ao fanout de seleção medido de `transfer_count`) + 16 (hold de `DATA_LINK`) = 256; Receiver, 240 (árvore sobre `storage[output_count+1]`) + 16 (escolha entre `storage[0]` e a árvore) + 16 (hold de `DATA_OUT`) = 272; total 528. Os 9 muxes de enable de contadores e controle não fazem parte das árvores de leitura.

- **Sky130HD**: a árvore usa `mux4_2` (128 = 4 por bit × 16 bits × 2 bancos no primeiro nível; 64 deles alimentam outro mux4 e os demais portas `nand2`/`o22ai`), completada por `mux2`, `mux2i` e portas `a221o`/`o22ai`. Isso explica o número maior de "outras portas lógicas" nesta plataforma. Dos 18 `mux2_2`, 2 são enables de `REQ` e `ACK`; os outros 16 e os 16 `mux2i_1` alimentam portas `o22ai`/`a31oi`.

Os **buffers** (168 na Nangate45) são inseridos pelo ABC para distribuir sinais com muitas cargas. Medido na netlist de síntese (seguindo os buffers até os pinos `S` dos muxes): **`transfer_count[1]` seleciona 128 muxes**, `transfer_count[0]` seleciona 64, `[3]` seleciona 32 e `[2]` seleciona 16 (soma 240 = 15 × 16, a árvore de leitura do Sender). No Receiver os bits de `output_count` **não** selecionam muxes diretamente: o índice é `output_count + 1`, calculado por um somador (`HA_X1`), e só `output_count[0]` chega aos pinos `S` (64) por buffer/inversor; os bits 1 a 3 alimentam `HA_X1`/`NAND3_X1`/`INV_X1` na netlist de síntese. Cada enable de escrita alcança os 16 bits de uma palavra.

### Contadores

Os quatro contadores de 5 bits (`capture_count`, `transfer_count`, `receive_count`, `output_count`) viraram 20 flip-flops com reset assíncrono. O incremento de +1 foi mapeado em **meio-somadores** (13 `HA_X1` / `ha_1`) e portas XOR/XNOR, e as comparações do RTL (`== 15`, `< 16`) viraram pequenas redes de NAND/NOR/AOI. Por isso a lógica dos contadores é menos de 1% da área.

### Máquinas de estados

No RTL, os dois `state` são enums de 3 bits (6 estados cada, valores 0 a 5). O Yosys **recodifica as duas FSMs em one-hot de 6 bits**: o passo `fsm` extrai a máquina, `FSM_RECODE` escolhe a codificação `auto → one-hot` e `FSM_INFO` documenta o resultado. A saída integral está em [`generica/fsm_info.txt`](generica/fsm_info.txt) (reproduzida pelo `sintese_generica.ys`); o trecho essencial, do Sender (o Receiver é idêntico):

```text
Recoding FSM `$fsm$\u_sender.state$411' ... mapping auto encoding to `one-hot` for this FSM.
  000 -> -----1      (3'd0  S_CAPTURE, estado de reset)   -> bit 0
  100 -> ----1-      (3'd4  S_WAIT_ACK_LOW)               -> bit 1
  010 -> ---1--      (3'd2  S_ASSERT_REQ)                 -> bit 2
  001 -> --1---      (3'd1  S_LOAD)                       -> bit 3
  101 -> -1----      (3'd5  S_DONE)                       -> bit 4
  011 -> 1-----      (3'd3  S_WAIT_ACK_HIGH)              -> bit 5
  Number of state bits: 6        State encoding: 0: 6'-----1 <RESET STATE> ...
```

Receiver: `000 R_WAIT_REQ` (reset) → bit 0, `100 R_OUTPUT` → bit 1, `010 R_WAIT_REQ_LOW` → bit 2, `001 R_CAPTURE` → bit 3, `101 R_DONE` → bit 4, `011 R_PREP_OUTPUT` → bit 5.

**Por que 5 flip-flops e não 6.** Na tabela de transições do `fsm_info`, o estado `S_DONE`/`R_DONE` (bit 4) só tem a transição para si mesmo e todas as saídas de controle em 0. Nenhuma saída observável depende dele, então o flip-flop do bit 4 não tem carga, é removido pelo `opt_clean` e a netlist fica com os bits `state[0,1,2,3,5]` (conferido em [`generica/bits_de_estado.txt`](generica/bits_de_estado.txt) e na netlist de síntese). O estado DONE passa a ser representado implicitamente por "todos os bits em 0" (o FF de `state[0]`, o do estado de reset, vai a 1 no reset; por isso é o `DFFS`/`dfstp` com set). A conta, com e sem o passo `fsm`, está na seção "Síntese genérica × mapeada" abaixo: 3 bits por FSM sem `fsm`, 5 com `fsm`, dando 583 contra 587 flip-flops.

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

- **Dados (bundled-data)**: o barramento `data_link[15:0]` é o único cruzamento de dados sem sincronizador. Na netlist de síntese, `data_link[i]` é o `Q` de `u_sender.DATA_LINK[i]` (`DFFR_X1`/`dfrtp_1`, `CLK_A`). Na Nangate45 ele passa por um único `BUF_X1` por bit e chega ao pino `B` de 16 `MUX2_X1` de enable (um por palavra), cada um no D de um FF de `u_receiver.storage` (`CLK_B`), e ao próprio hold-mux de `DATA_LINK`; na Sky130HD vai direto ao pino `D` dos 16 `edfxtp_1` de cada bit (256 no total; também alimenta o `o22ai` do hold). Entre o registrador de origem e o FF de captura só há buffer e mux de enable, sem lógica de origem. Exemplo: `u_receiver.storage[5][3]` tem D = `MUX2_X1(A = storage[5][3], B = data_link[3])`. A segurança do cruzamento vem do protocolo (o dado fica estável durante o handshake); o tratamento no SDC está em `SinteseFisica/comum/restricoes_cdc.tcl`.

O atributo `ASYNC_REG` do RTL não muda o mapeamento no Yosys; o que garante a cadeia é a própria estrutura, que nenhuma otimização tinha como fundir. O tratamento desses caminhos no SDC está em `SinteseFisica/comum/restricoes_cdc.tcl`.

## Síntese genérica × mapeada

O Guia do professor (§4.1 e §4.2) distingue a **síntese genérica** (`view_rtl`: o RTL já em recursos inferidos, sem biblioteca) do **mapeamento tecnológico** (`view_mapped`: células da Liberty). O script [`scripts/sintese_generica.ys`](scripts/sintese_generica.ys) faz a primeira com o mesmo Yosys, em `synth -top handshake_top -flatten`, com e sem o passo `fsm` (`-nofsm`); o mapeamento é a etapa `synth` do ORFS (seções anteriores). Saídas em [`generica/`](generica/). Os esquemáticos gráficos equivalentes (`view_rtl`/`view_mapped`) foram gerados em arquivo em [`esquematicos/`](esquematicos/) por `bash SinteseLogica/scripts/gerar_esquematicos.sh` (ver [`esquematicos/README.md`](esquematicos/README.md)); a comparação abaixo é numérica.

**Recursos inferidos de nível de palavra** (`synth -run begin:fine`, depois de `proc`, `fsm`, `opt`, `alumacc`, `share`; [`generica_A1_coarse_com_fsm.txt`](generica/generica_A1_coarse_com_fsm.txt) e [`generica_A2_coarse_sem_fsm.txt`](generica/generica_A2_coarse_sem_fsm.txt)):

| Recurso | Com `fsm` | Sem `fsm` |
|---|---:|---:|
| `$adff` (FF com reset assíncrono) | 10 | 8 |
| `$adffe` (FF com reset assíncrono e enable) | 10 | 12 |
| `$mem_v2` (os 2 bancos `storage` 16×16, ainda como memória) | 2 | 2 |
| `$alu` (incrementos dos contadores) | 10 | 10 |
| `$eq` / `$ne` (comparações) | 5 / 7 | 10 / 11 |
| `$mux` / `$pmux` | 19 / 5 | 31 / 7 |
| `$logic_and`, `$logic_not`, `$and`, `$not`, `$reduce_*` | 14, 5, 20, 12, 21 | 14, 5, 0, 6, 15 |
| Células (sem contar 6 `$scopeinfo`) | 140 | 131 |

Não aparece `$lt`: o passo `alumacc` converte as comparações `< 16` em `$alu`, que por isso soma 10 (os incrementos +1 dos contadores e as comparações). Sem `fsm`, a lógica de próximo estado fica em `$eq`/`$ne`/`$pmux` sobre os registradores `state` de 3 bits (`$adff`); com `fsm`, o Yosys já a refez sobre o estado one-hot de 6 bits, daí as contagens diferentes.

**Portas genéricas** (síntese completa sem Liberty: `$_DFF_*`, `$_MUX_`, `$_AND_` ...; [`generica_B1_portas_com_fsm.txt`](generica/generica_B1_portas_com_fsm.txt), [`generica_B2_portas_sem_fsm.txt`](generica/generica_B2_portas_sem_fsm.txt)) e o mapeamento:

| Medida | Genérica sem `fsm` | Genérica com `fsm` | Mapeada Nangate45 | Mapeada Sky130HD |
|---|---:|---:|---:|---:|
| Células (sem `$scopeinfo`) | 1.798 | 1.769 | 1.956 | 1.159 |
| Flip-flops | 583 | 587 | 587 | 587 |
| `$_DFFE_PP_` (storage, enable embutido) | 512 | 512 | (vira `DFF_X1` + `MUX2_X1`) | `edfxtp_1` |
| `$_DFFE_PP0P_` / `$_DFF_PP0_` / `$_DFF_PP1_` | 63 / 4 / 4 | 57 / 12 / 6 | | |
| `$_MUX_` / multiplexadores da biblioteca | 121 | 124 | 1.049 | 162 |
| Área (µm²) | n/a (sem biblioteca) | n/a | 5.049,7 | 22.756,8 |

O que o mapeamento acrescenta: (1) a biblioteca decide como realizar o enable: a Nangate45 não tem FF com enable, então cada um dos 512 `$_DFFE_PP_` vira `DFF_X1` + `MUX2_X1` de realimentação (a contagem de FFs não muda, a de muxes sobe de 124 para 1.049); a Sky130HD tem `edfxtp_1` e quase não adiciona muxes; (2) o ABC re-sintetiza a lógica combinacional com as células da Liberty (daí 1.769 portas genéricas virarem 1.956 ou 1.159 células); (3) só aqui existe área. O número de flip-flops (587) já está definido na síntese genérica com `fsm`: o mapeamento não cria nem remove FFs.

**583 contra 587.** Sem o passo `fsm`, cada `state` é um registrador de 3 bits (6 no total) e a conta é 512 (`storage`) + 16 (`DATA_LINK`) + 16 (`DATA_OUT`) + 20 (4 contadores de 5 bits) + 6 (`state`) + 5 (`REQ`, `ACK`, `OUT_VALID`, `RX_DONE`, `OUT_DONE`) + 4 (sincronizadores) + 4 (`reset_sync`) = **583**, o valor da checagem preliminar (`LOGS/precheck_02`). Com `fsm`, `state` passa a 5 bits por FSM (ver "Máquinas de estados"): +4, dando **587**. O stat acima confirma: 63+512+4+4 = 583 sem `fsm` e 57+512+12+6 = 587 com `fsm`.

## Nangate45 × Sky130HD

| Métrica | Nangate45 | Sky130HD | Razão |
|---|---:|---:|---:|
| Células | 1.956 | 1.159 | 0,59× |
| Área das células (µm²) | 5.049,7 | 22.756,8 | 4,5× |
| Área sequencial (µm²) | 2.714,3 (53,8%) | 17.259,1 (75,8%) | 6,4× |
| Flip-flops | 587 | 587 | igual |
| Multiplexadores | 1.049 | 162 | 0,15× |

O número de flip-flops é idêntico, porque vem direto do RTL. A Sky130HD usa **menos células** porque tem flip-flops com enable e mux de 4 entradas, mas cada célula é bem maior (nó de 130 nm contra 45 nm), então a área total é 4,5 vezes maior.

## Relação com as restrições de clock

O que o ABC recebe como restrição é só o arquivo `abc.constr` de cada plataforma (conteúdo na tabela de "Origem dos dados": célula de driver e carga de saída). **Nesta versão do ORFS o período de clock não é passado ao ABC**: o comando `abc -script abc_speed.script ... -constr abc.constr` (ver `1_2_yosys.log`) não tem `-D`, e o script termina em `buffer -c; topo; stime -c; upsize -c; dnsize -c`, sem meta de atraso. Logo, o ABC não vê o período: ele otimiza velocidade de forma genérica, sem alvo de timing derivado do SDC. Os clocks do projeto (CLK_A = 20 ns, CLK_B = 30 ns, em `SinteseFisica/<plataforma>/handshake_top.sdc`) só entram na análise de timing da etapa física. Por isso esta análise **não traz estimativa de caminho crítico**: a síntese não gera um relatório de timing, e a verificação de setup/hold e CDC é feita na STA pós-síntese física (`SinteseFisica/`). Também não há meta de área na especificação para comparar; os números acima são o resultado, não a conferência de um orçamento.

## Limitações

- **Esquemáticos e Makefile.synth**: o `Makefile.synth` desta entrega fica em `SinteseLogica/scripts/Makefile.synth` (não na raiz, e não é o do professor); não há alvos `view_rtl`/`view_mapped`; os esquemáticos correspondentes são gerados em arquivo por `bash SinteseLogica/scripts/gerar_esquematicos.sh`, em [`esquematicos/`](esquematicos/). A reprodução é por `bash SinteseLogica/scripts/sintese_logica.sh` (ou `make -f SinteseLogica/scripts/Makefile.synth synth`, que só chama o script). A síntese genérica e o mapeamento foram feitos pelo Yosys e documentados numericamente (seção "Síntese genérica × mapeada").
- **Netlist usada nos inventários**: `inventario.md` vem da **netlist de síntese** (`1_2_yosys.v`). O `inventario_pos_fisico.md` vem da `6_final.v` (pós-físico) e só difere em um ponto: dois bits de `transfer_count` na Sky130HD aparecem como `dfrtp_2` (3× `dfrtp_1` + 2× `dfrtp_2`), um redimensionamento do fluxo físico; na síntese são 5× `dfrtp_1`. As contagens de FF e a classificação dos muxes são idênticas nas duas.
- **Sem estimativa de timing** na síntese (ver "Relação com as restrições de clock").

## Como reproduzir

Requer Docker e a imagem `openroad/orfs:latest`. Na raiz do repositório:

```bash
bash SinteseLogica/scripts/sintese_logica.sh
# equivalente: make -f SinteseLogica/scripts/Makefile.synth synth
```

O script (1) roda `sintese_generica.ys` no Yosys da imagem, com o repositório montado só para leitura; (2) roda `make synth` do ORFS nas duas plataformas com o `config.mk` de `SinteseFisica/` e copia relatórios, log, `abc.constr`, netlist e as áreas da Liberty para `orfs_*/`; (3) gera `inventario.md` e `inventario_pos_fisico.md` com `Scripts/analisar_sintese.py`. Leva cerca de 15 s.
