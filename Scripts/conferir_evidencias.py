"""Confere as evidências finais publicadas; não executa nova simulação."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / 'Simulacao/etapa2_reg_02'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def require(condition, description):
    if not condition:
        raise ValueError(description)


def main():
    summary = read(RUN / 'resumo.json')
    require(summary['status'] == 'PASS' and summary['passed'] == 60, 'Resumo sem 60 PASS')
    require(summary['failed'] == summary['ignored'] == 0, 'Há falhas ou omissões')
    require(len(summary['results']) == 60, 'Número de resultados incorreto')
    require(len({row['case'] for row in summary['results']}) == 18, 'Cenários incompletos')
    require(summary['seeds'] == [1, 7, 42], 'Seeds diferentes da referência')
    sources = read(RUN / 'fontes_antes.json')
    require(sources == read(RUN / 'fontes_depois.json'), 'Fontes mudaram durante a execução')
    for name, record in sources.items():
        # O TB evoluiu desde a referencia; a referencia de 2026-12-08 continua auditada
        # contra seus bytes originais, sem alterar hashes ou resultados antigos.
        source = (ROOT / 'Documentacao/Referencias/BaselineEtapa2' / name
                  if name == 'tb_handshake.sv' else ROOT / 'SystemVerilog' / name)
        require(sha(source) == record['sha256'], 'Hash alterado na referencia: ' + name)
    require((RUN / 'compile.stderr.log').stat().st_size == 0, 'Compilação possui stderr')
    for row in summary['results']:
        folder = RUN / row['label']
        require(read(folder / 'resultado.json') == row, 'Resultado divergente: ' + row['label'])
        require(row['status'] == 'PASS' and row['execution']['exit_code'] == 0 and not row['execution']['timeout'], 'Execução não aprovada')
        require(sha(folder / 'waveform.vcd') == row['vcd_sha256'], 'VCD alterado: ' + row['label'])
        require((folder / 'waveform.gtkw').is_file(), 'Configuração GTKWave ausente')
        messages = [line[10:] for line in (folder / 'simulation.stdout.log').read_text().splitlines() if line.startswith('TB_RESULT ')]
        require(bool(messages) and json.loads(messages[-1]) == row['metrics'], 'Log e métricas divergentes')
        require(all(row['metrics'][k] == 16 for k in ['accepted', 'captured', 'delivered', 'req_rises', 'ack_rises', 'handshake_cycles', 'sender_completed']), 'Contagens finais incorretas')
    print('PASS: 5 RTL atuais e TB historico identicos aos simulados; 60 resultados e hashes VCD conferidos; 18 cenarios; 0 falhas/omissoes.')
    print('O TB de integracao atual foi ampliado; seus resultados novos sao auditados separadamente.')
    print('Esta é uma conferência de evidências preservadas, sem nova simulação ou análise física.')


if __name__ == '__main__':
    main()
