#!/usr/bin/env python3
"""Defeito injetado (etapa 4b): gera mutantes do RTL por substituicao de texto
em copias temporarias, compila com iverilog -g2012, roda tb_handshake em uma
configuracao rapida e exige FAIL. O RTL do repositorio nunca e alterado
(hashes conferidos antes e depois). Saida 0 somente se todo mutante nao
equivalente for detectado e o RTL original passar em todos os cenarios."""
import argparse, difflib, hashlib, json, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SV = RAIZ / 'SystemVerilog'
FONTES = ['reset_sync.sv', 'cdc_sync.sv', 'sender.sv', 'receiver.sv', 'handshake_top.sv']
TB = 'tb_handshake.sv'

# (caso, A_HALF, B_HALF, PHASE_A, PHASE_B), seed 1: configuracao rapida.
CENARIOS = [
    ('nominal_complete', 10, 15, 0, 7),
    ('clk_a_faster', 3, 19, 0, 7),
    ('clk_b_faster', 23, 3, 0, 1),
    ('out_ready_long_low', 10, 15, 0, 7),
    ('backpressure_stability', 10, 15, 0, 7),
    ('reset_during_handshake', 10, 15, 0, 7),
    ('reset_during_output', 10, 15, 0, 7),
    ('restart_after_reset', 10, 15, 0, 7),
    ('reset_release_b_first', 10, 15, 0, 7),
]
# backpressure_stability (regressao oficial) segura todas as palavras; ordering_random
# (ready aleatorio) varre seeds 1..12 como estimulo adicional (oficiais: 1, 7 e 42).
CENARIOS += [('ordering_random', 9, 14, 1, 8, s) for s in range(1, 13)]
SEEDS_OFICIAIS = {1, 7, 42}

CDC_1FF = '''
// MUTANTE: sincronizador com 1 FF efetivo (saida = sync_ff1).
module cdc_sync_1ff (
    input  logic CLK, input logic RESET_SYNC, input logic ASYNC_IN, output logic SYNC_OUT);
    logic sync_ff1;
    logic sync_ff2;
    always_ff @(posedge CLK or posedge RESET_SYNC) begin
        if (RESET_SYNC) begin sync_ff1 <= 1'b0; sync_ff2 <= 1'b0; end
        else begin sync_ff1 <= ASYNC_IN; sync_ff2 <= sync_ff1; end
    end
    assign SYNC_OUT = sync_ff1;
endmodule
'''

# id, descricao, [(arquivo, original, novo)], equivalente(bool, justificativa)
# 'APPEND:' no original anexa texto ao fim do arquivo.
M = []
def mut(i, desc, edits, equiv=None):
    M.append(dict(id=i, descricao=desc, edits=edits, equivalente=equiv))

mut('M1a_sync_REQ_1ff', 'REQ sincronizado com 1 FF (so u_req_sync)', [
    ('cdc_sync.sv', 'APPEND', CDC_1FF),
    ('handshake_top.sv', 'cdc_sync u_req_sync', 'cdc_sync_1ff u_req_sync')])
mut('M1b_sync_ACK_1ff', 'ACK sincronizado com 1 FF (so u_ack_sync)', [
    ('cdc_sync.sv', 'APPEND', CDC_1FF),
    ('handshake_top.sv', 'cdc_sync u_ack_sync', 'cdc_sync_1ff u_ack_sync')])
mut('M1c_sync_ambos_1ff', 'REQ e ACK com 1 FF (SYNC_OUT = sync_ff1 em cdc_sync)', [
    ('cdc_sync.sv', 'assign SYNC_OUT = sync_ff2;', 'assign SYNC_OUT = sync_ff1;')])
mut('M2a_dado_muda_REQ_alto', 'DATA_LINK inverte um bit enquanto REQ=1 e antes do ACK', [
    ('sender.sv', '''                S_WAIT_ACK_HIGH: begin
                    if (ACK_SYNC)
                        REQ <= 1'b0;''', '''                S_WAIT_ACK_HIGH: begin
                    DATA_LINK <= DATA_LINK ^ 16'h8000;
                    if (ACK_SYNC)
                        REQ <= 1'b0;''')])
mut('M2b_dado_muda_apos_REQ_baixo', 'DATA_LINK muda na fase 3/4 (REQ=0, ACK ainda alto), apos o Receiver ter capturado', [
    ('sender.sv', '''                    REQ <= 1'b0;
                    // DATA_LINK fica estável também durante o retorno a zero.''', '''                    REQ <= 1'b0;
                    DATA_LINK <= DATA_LINK ^ 16'h8000;
                    // DATA_LINK fica estável também durante o retorno a zero.''')])
mut('M3a_palavra_pulada', 'Sender pula a palavra 5 (carrega storage[6]); a 5 nunca e enviada', [
    ('sender.sv', 'DATA_LINK <= storage[transfer_count[3:0]];',
     'DATA_LINK <= storage[transfer_count[3:0] + ((transfer_count == 5\'d5) ? 4\'d1 : 4\'d0)];')])
mut('M3b_palavra_repetida', 'Sender repete a palavra 6 na posicao 7', [
    ('sender.sv', 'DATA_LINK <= storage[transfer_count[3:0]];',
     'DATA_LINK <= storage[(transfer_count == 5\'d7) ? 4\'d6 : transfer_count[3:0]];')])
mut('M4a_reset_Rx_RX_DONE', 'Reset do Receiver nao limpa RX_DONE (initial=0 so para a 1a partida)', [
    ('receiver.sv', "            RX_DONE       <= 1'b0;\n", ''),
    ('receiver.sv', '    always_ff @(posedge CLK_B or posedge RESET_B) begin',
     "    initial RX_DONE = 1'b0;\n    always_ff @(posedge CLK_B or posedge RESET_B) begin")])
mut('M4b_reset_Rx_OUT_DONE', 'Reset do Receiver nao limpa OUT_DONE (initial=0 so para a 1a partida)', [
    ('receiver.sv', "            OUT_DONE      <= 1'b0;\n", ''),
    ('receiver.sv', '    always_ff @(posedge CLK_B or posedge RESET_B) begin',
     "    initial OUT_DONE = 1'b0;\n    always_ff @(posedge CLK_B or posedge RESET_B) begin")])
mut('M4c_reset_Rx_ambos', 'Reset do Receiver nao limpa RX_DONE nem OUT_DONE (initial=0)', [
    ('receiver.sv', "            RX_DONE       <= 1'b0;\n", ''),
    ('receiver.sv', "            OUT_DONE      <= 1'b0;\n", ''),
    ('receiver.sv', '    always_ff @(posedge CLK_B or posedge RESET_B) begin',
     "    initial begin RX_DONE = 1'b0; OUT_DONE = 1'b0; end\n    always_ff @(posedge CLK_B or posedge RESET_B) begin")])
mut('M4d_reset_Rx_sem_init', 'Igual a M4c, sem initial (RX_DONE/OUT_DONE ficam X apos o reset)', [
    ('receiver.sv', "            RX_DONE       <= 1'b0;\n", ''),
    ('receiver.sv', "            OUT_DONE      <= 1'b0;\n", '')])
mut('M5_ACK_cai_sem_REQ_baixo', 'ACK desce em R_WAIT_REQ_LOW mesmo com REQ_SYNC=1 (viola fase 4)', [
    ('receiver.sv', '''                R_WAIT_REQ_LOW: begin
                    if (!REQ_SYNC) begin
                        ACK <= 1'b0;''', '''                R_WAIT_REQ_LOW: begin
                    ACK <= 1'b0;
                    if (!REQ_SYNC) begin''')])
mut('M6a_OUT_VALID_instavel', 'OUT_VALID alterna com OUT_READY=0 (na palavra 2 da saida)', [
    ('receiver.sv', '''                R_OUTPUT: begin
                    ACK <= 1'b0;''', '''                R_OUTPUT: begin
                    ACK <= 1'b0;
                    if (!OUT_READY && output_count == 5'd2)
                        OUT_VALID <= ~OUT_VALID;''')])
mut('M6b_DATA_OUT_instavel', 'DATA_OUT muda com OUT_VALID=1 e OUT_READY=0 (palavra 2)', [
    ('receiver.sv', '''                R_OUTPUT: begin
                    ACK <= 1'b0;''', '''                R_OUTPUT: begin
                    ACK <= 1'b0;
                    if (OUT_VALID && !OUT_READY && output_count == 5'd2)
                        DATA_OUT <= DATA_OUT ^ 16'h0100;''')])
mut('M6c_OUT_VALID_instavel_1a_palavra', 'OUT_VALID alterna com OUT_READY=0 na 1a palavra (controle: stall inicial dos testes de backpressure)', [
    ('receiver.sv', '''                R_OUTPUT: begin
                    ACK <= 1'b0;''', '''                R_OUTPUT: begin
                    ACK <= 1'b0;
                    if (!OUT_READY && output_count == 5'd0)
                        OUT_VALID <= ~OUT_VALID;''')])
mut('X1_reset_sync_1ff', 'reset_sync libera apos 1 flanco (SYNC_RESET = reset_ff1)', [
    ('reset_sync.sv', 'assign SYNC_RESET = reset_ff2;', 'assign SYNC_RESET = reset_ff1;')])
mut('X2_reset_sync_sincrono', 'reset_sync sem assertion assincrona (sem posedge ASYNC_RESET)', [
    ('reset_sync.sv', 'always_ff @(posedge CLK or posedge ASYNC_RESET) begin',
     'always_ff @(posedge CLK) begin')])
mut('X3_saida_repete_palavra', 'Receiver entrega a palavra 3 duas vezes (storage[2] em vez de [3])', [
    ('receiver.sv', 'DATA_OUT <= storage[output_count[3:0] + 4\'d1];',
     'DATA_OUT <= storage[(output_count == 5\'d2) ? 4\'d2 : output_count[3:0] + 4\'d1];')])
mut('X4_captura_deslocada', 'Receiver captura DATA_LINK com um ciclo de atraso (em R_WAIT_REQ_LOW)', [
    ('receiver.sv', 'if (!RESET_B && (state == R_CAPTURE) && (receive_count < 5\'d16))',
     'if (!RESET_B && (state == R_WAIT_REQ_LOW) && !REQ_SYNC && (receive_count > 5\'d0) && (receive_count < 5\'d17))'),
    ('receiver.sv', 'storage[receive_count[3:0]] <= DATA_LINK;', 'storage[receive_count[3:0] - 4\'d1] <= 16\'h0000;')])


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run(cmd, cwd, tmo):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=tmo)
        return r.returncode, r.stdout + r.stderr, False
    except subprocess.TimeoutExpired as e:
        return -1, '', True


def construir(m, pasta):
    pasta.mkdir(parents=True, exist_ok=True)
    diffs = []
    for f in FONTES:
        texto = (SV / f).read_text(encoding='utf-8')
        novo = texto
        for arq, orig, rep in m['edits'] if m else []:
            if arq != f:
                continue
            if orig == 'APPEND':
                novo += rep
            else:
                if novo.count(orig) != 1:
                    raise ValueError(f"{m['id']}: ponto de injecao nao unico/ausente em {f}: {orig[:50]!r} ({novo.count(orig)})")
                novo = novo.replace(orig, rep)
        (pasta / f).write_text(novo, encoding='utf-8')
        if novo != texto:
            diffs.extend(difflib.unified_diff(texto.splitlines(), novo.splitlines(), f'a/{f}', f'b/{f}', lineterm='', n=1))
    (pasta / TB).write_text((SV / TB).read_text(encoding='utf-8'), encoding='utf-8')
    return '\n'.join(diffs)


def executar(m, base, tmo):
    pasta = base / (m['id'] if m else 'baseline')
    diff = construir(m, pasta)
    out = dict(id=m['id'] if m else 'baseline', descricao=m['descricao'] if m else 'RTL original', diff=diff)
    binario = pasta / 'sim.vvp'
    cmd = ['iverilog', '-g2012', '-s', 'tb_handshake', '-o', str(binario)] + [str(pasta / f) for f in FONTES + [TB]]
    rc, log, _ = run(cmd, pasta, tmo)
    out['comando_compilacao'] = ' '.join(['iverilog', '-g2012', '-s', 'tb_handshake', '-o', 'sim.vvp'] + FONTES + [TB])
    if rc != 0:
        out.update(compilou=False, resultado='ERRO_COMPILACAO', log=log[-500:], cenarios=[])
        return out
    out['compilou'] = True
    cen = []
    for caso, ha, hb, pa, pb, *sd in CENARIOS:
        sd = sd[0] if sd else 1
        args = ['vvp', str(binario), f'+CASE={caso}', f'+SEED={sd}', f'+A_HALF={ha}', f'+B_HALF={hb}',
                f'+PHASE_A={pa}', f'+PHASE_B={pb}', f'+VCD={pasta / "w.vcd"}']
        rc, log, to = run(args, pasta, tmo)
        falhas = [l for l in log.splitlines() if l.startswith('FAIL ')]
        passou = any(l.startswith('PASS ') for l in log.splitlines())
        status = 'TIMEOUT' if to else ('PASS' if rc == 0 and passou and not falhas else 'FAIL')
        cen.append(dict(caso=caso, A_HALF=ha, B_HALF=hb, PHASE_A=pa, PHASE_B=pb, seed=sd, codigo_saida=rc,
                        status=status, mensagem=(falhas[0][:220] if falhas else '')))
        (pasta / f'{caso}_s{sd}.log').write_text(log[-4000:], encoding='utf-8')
        w = pasta / 'w.vcd'
        if w.exists():
            w.unlink()
    out['cenarios'] = cen
    detect = [c for c in cen if c['status'] != 'PASS']
    out['detectado_por'] = [f"{c['caso']}/s{c['seed']}" for c in detect]
    out['detectado_com_seeds_oficiais_1_7_42'] = any(c['seed'] in SEEDS_OFICIAIS for c in detect)
    out['resultado'] = 'FAIL_DETECTADO' if detect else 'SOBREVIVEU'
    if detect:
        out['primeira_mensagem'] = detect[0]['mensagem'] or detect[0]['status']
        out['primeiro_codigo_saida'] = detect[0]['codigo_saida']
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--trabalho', type=Path, default=None,
                    help='diretorio de trabalho (padrao: diretorio temporario novo)')
    ap.add_argument('--saida', type=Path, default=Path(__file__).resolve().parent / 'resumo_defeitos.json')
    ap.add_argument('--timeout', type=int, default=120)
    a = ap.parse_args()
    if a.trabalho is None:
        a.trabalho = Path(tempfile.mkdtemp(prefix='defeitos_'))
    antes = {f: sha(SV / f) for f in FONTES + [TB]}
    base = a.trabalho / 'mutantes'
    base.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as ex:
        res_base = ex.submit(executar, None, base, a.timeout)
        futs = [ex.submit(executar, m, base, a.timeout) for m in M]
        baseline = res_base.result()
        rs = [f.result() for f in futs]
    depois = {f: sha(SV / f) for f in FONTES + [TB]}
    ids = {m['id']: m for m in M}
    base_ok = baseline.get('compilou') and baseline['resultado'] == 'SOBREVIVEU'
    for r in rs:
        r['equivalente'] = ids[r['id']]['equivalente']
    nao_det = [r['id'] for r in rs if r['resultado'] != 'FAIL_DETECTADO' and not r['equivalente']]
    ok = base_ok and not nao_det and antes == depois
    resumo = dict(status='PASS' if ok else 'FAIL', rtl_inalterado=antes == depois,
                  baseline_todos_passam=bool(base_ok), total=len(rs),
                  detectados=sum(r['resultado'] == 'FAIL_DETECTADO' for r in rs),
                  sobreviventes=[r['id'] for r in rs if r['resultado'] == 'SOBREVIVEU'],
                  erros_compilacao=[r['id'] for r in rs if r['resultado'] == 'ERRO_COMPILACAO'],
                  mutantes=[{k: v for k, v in r.items() if k != 'log'} for r in rs])
    a.saida.write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f"baseline: {'PASS' if base_ok else 'FAIL'}; RTL inalterado: {antes == depois}")
    for r in rs:
        print(f"{r['id']:32s} {r['resultado']:16s} {len(r.get('detectado_por', []))} runs; regressao oficial(1,7,42): {r.get('detectado_com_seeds_oficiais_1_7_42')}")
    print(f"detectados {resumo['detectados']}/{resumo['total']}; sobreviventes: {resumo['sobreviventes']}; status {resumo['status']}")
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
