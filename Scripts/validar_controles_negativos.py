#!/usr/bin/env python3
"""Injeta erros SOMENTE em copias novas para confirmar que os scoreboards falham."""
import argparse
import json
from pathlib import Path
import sys

from executar_simulacao import command_run, sha, write_json


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-dir',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args()
    root=args.project_dir.resolve(strict=True)
    output=args.output_dir.resolve()
    output.mkdir(parents=True,exist_ok=False)
    files=[root/'SystemVerilog'/name for name in ('sender.sv','receiver.sv','handshake_top.sv','cdc_sync.sv','reset_sync.sv')]
    before={p.name:sha(p) for p in files}
    results=[]
    cases=[('sender','capture_consecutive','DATA_LINK <= storage[transfer_count[3:0]];',"DATA_LINK <= storage[transfer_count[3:0]] ^ 16'h0001;"),
           ('receiver','receive_consecutive','DATA_OUT <= storage[0];',"DATA_OUT <= storage[0] ^ 16'h0001;")]
    for bench,case,original,mutation in cases:
        folder=output/bench
        folder.mkdir()
        text=(root/'SystemVerilog'/(bench+'.sv')).read_text(encoding='utf-8')
        if text.count(original)!=1:
            raise ValueError('Ponto de injecao nao e unico: '+bench)
        mutant=folder/(bench+'_erro_injetado.sv')
        mutant.write_text(text.replace(original,mutation),encoding='utf-8')
        binary=folder/'controle.vvp'
        compile_result=command_run(['iverilog','-g2012','-Wall','-s','tb_'+bench,'-o',str(binary),str(mutant),
            str(root/'SystemVerilog'/'Testbenches'/('tb_'+bench+'.sv'))],root,folder/'compile',30)
        execution=command_run(['vvp',str(binary),'+CASE='+case,'+SEED=1','+VCD=waveform.vcd'],folder,folder/'simulation',30)
        stdout=(folder/'simulation.stdout.log').read_text(encoding='utf-8')
        lines=[line[10:] for line in stdout.splitlines() if line.startswith('TB_RESULT ')]
        metrics=json.loads(lines[0]) if len(lines)==1 else None
        caught=compile_result['exit_code']==0 and execution['exit_code']==1 and not execution['timeout'] and isinstance(metrics,dict) and metrics.get('status')=='FAIL' and metrics.get('checks',0)>0
        result=dict(bench=bench,injection=mutation,original_rtl_sha256=before[bench+'.sv'],
                    mutant_sha256=sha(mutant),compile=compile_result,execution=execution,
                    expected='FAIL do testbench e exit 1 por erro de dados injetado',metrics=metrics,
                    checker_detected_injection=caught,status='PASS' if caught else 'FAIL')
        write_json(folder/'resultado_controle.json',result)
        results.append(result)
    after={p.name:sha(p) for p in files}
    passed=all(r['checker_detected_injection'] for r in results) and before==after
    report=dict(status='PASS' if passed else 'FAIL',purpose='Controles negativos; nao sao falhas do RTL original nem execucoes da regressao final',
                original_sources_preserved=before==after,original_sha256=before,results=results)
    write_json(output/'resumo_controles.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 0 if passed else 1


if __name__=='__main__':
    sys.exit(main())
