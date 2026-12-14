# Emulação de resolução metaestável nos sincronizadores (etapa 4e)

## O que é
Testbench novo (`tb_metaestabilidade.sv`) que, **sem alterar RTL**, usa `force`/`release`
hierárquico em `dut.u_req_sync.sync_ff1` e `dut.u_ack_sync.sync_ff1` para emular o
primeiro FF resolvendo para **0 ou 1 (nunca X)** quando REQ/ACK muda perto da borda
do clock destino. A janela é simétrica, de meia-largura `WIN_PCT`% do período destino:

- **Setup** (mudança até W antes da borda): com probabilidade `100-P_NEW`% o FF resolve
  para o valor antigo → a saída sincronizada aparece 1 ciclo depois (3 bordas).
- **Hold** (mudança até W depois da borda, **incluindo bordas coincidentes**): com
  probabilidade `P_NEW`% o FF resolve para o valor novo → aparece 1 ciclo antes.

Em termos da borda que "capturou" o valor, a propagação até `sync_ff2` leva 2 ou 3 ciclos.

## Como rodar
```
python3 Verificacao/metaestabilidade/run.py --work /tmp/e4e   # sai != 0 se falhar
```
Copia o RTL para a pasta de trabalho, compila com Icarus (`-g2012`) e roda:
1. controle sem injeção (12 execuções; latência deve ser exatamente 2 bordas);
2. matriz com injeção: 12 pares de clock (1:1, 1:2, 2:1, 14:22, 22:14, 18:28, 10:15, 7:13
   com bordas coincidentes; 10:10,3, 37,1:10 e 10:37,1 com deriva) × janela 10/25/45% ×
   `P_NEW` 0/50/100 × seeds 1–4 (OUT_READY aleatório nas ímpares) = 432 execuções;
3. autoteste: a mesma matriz com um mutante de 1 FF (`SYNC_OUT = sync_ff1`, só na cópia).

Determinístico (mesma saída em execuções repetidas). Saída registrada em `resultado.txt`.
Reproduzir um caso: `vvp -n sim.vvp +SEED=.. +TA_PS=.. +TB_PS=.. +PHA_PS=.. +PHB_PS=.. +WIN_PCT=.. +P_NEW=.. +RDY=..`.

## O que é verificado em cada execução
- 16 palavras: conteúdo e ordem na captura (`DATA_LINK` no estado R_CAPTURE) e na saída.
- Ordem cíclica dos 8 eventos REQ↑, REQs↑, ACK↑, ACKs↑, REQ↓, REQs↓, ACK↓, ACKs↓ (fios reais
  e saídas sincronizadas que alimentam as FSMs), 16 ciclos completos; nenhum X.
- Saída sincronizada só muda após mudança da entrada, com o valor certo (sem glitch).
- RX_DONE só após 16 capturas e REQ sincronizado baixo; OUT_DONE só após 16 entregas;
  ambos não caem; estados finais S_DONE/R_DONE.
- Travamento: sem progresso por 64 ciclos do clock mais lento, ou timeout global.
- Propriedade do sincronizador: latência em 1..3 bordas e nenhum evento metaestável
  visível na FSM no mesmo ciclo (`meta_to_fsm = 0`).

## Resultado (2026-12-12, Icarus 13.x; referência da VM: 12.0; compatibilidade com 12 não comprovada)
- Controle: 12/12 PASS, latência sempre 2 bordas.
- DUT real: **432/432 PASS**. Eventos emulados: 2.485 resoluções para o valor antigo (latência 3),
  5.985 para o valor novo (latência 1 após a mudança), 7.849 mudanças em borda coincidente;
  `meta_to_fsm = 0`.
- Mutante 1 FF: **0/432 falhas funcionais/de protocolo**; 272/432 falham na propriedade
  do sincronizador (8.125 eventos em que o valor recém-resolvido chega à FSM sem nenhum
  ciclo de resolução; latência 0–2 bordas). As 160 restantes: 144 com `P_NEW=0`
  (nunca resolve para o valor novo) e 16 de 1:1 defasado com janela 10/25%
  (mudanças sempre a 25% da borda, fora da janela).
- Verificação extra (ad hoc, não incluída no `run.py`): um mutante de Sender que não espera ACK baixo
  é pego pelo verificador de ordem do protocolo.

## O que isto prova e o que NÃO prova
Prova (no modelo RTL de atraso zero): o protocolo de 4 fases tolera variação de ±1 ciclo
na latência de cada sincronizador, inclusive em bordas coincidentes, sem perder, duplicar
ou reordenar palavras, sem violar a sequência REQ/ACK e sem travar.

**Não prova:**
- ausência de metaestabilidade física nem MTBF (não há modelo elétrico; o FF sempre
  resolve dentro do ciclo, o valor nunca é X e `sync_ff2` nunca fica metaestável);
- que 2 FF bastam na tecnologia alvo (depende de τ, T₀ e das frequências; ver MTBF);
- o modo de falha real do sincronizador de 1 FF: como a emulação resolve sempre para 0/1
  limpo, o mutante passa funcionalmente; ele só é distinguido pela propriedade estrutural
  (valor metaestável sem ciclo de resolução), não por falha observável;
- nada sobre `reset_sync` (não há injeção na liberação do reset), skew do barramento
  `DATA_LINK` em silício, simulação pós-síntese/pós-layout ou com atrasos.
