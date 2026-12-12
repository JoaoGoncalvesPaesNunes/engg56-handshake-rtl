#!/usr/bin/env python3
"""Desenha estados reais do VCD, sem GUI, interpolacao ou sobrescrita."""
from __future__ import annotations

import argparse
from bisect import bisect_right
import datetime as dt
from contextlib import ExitStack
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


NOTICE = 'Gráfico derivado do VCD real; não é captura do GTKWave'
SENDER = {0: 'CAPTURE', 1: 'LOAD', 2: 'ASSERT_REQ', 3: 'WAIT_ACK_HIGH', 4: 'WAIT_ACK_LOW', 5: 'DONE'}
RECEIVER = {0: 'WAIT_REQ', 1: 'CAPTURE', 2: 'WAIT_REQ_LOW', 3: 'PREP_OUTPUT', 4: 'OUTPUT', 5: 'DONE'}


def signals(bench):
    # Caminhos completos evitam confundir portas com copias old_* dos monitores.
    if bench == 'sender':
        top = 'tb_sender'
        names = ['CLK_A', 'RESET_A', 'IN_VALID', 'IN_READY', 'DATA_IN', 'REQ',
                 'ACK_SYNC', 'DATA_LINK', 'dut.state', 'dut.capture_count',
                 'dut.transfer_count', 'accepted', 'transferred']
    elif bench == 'receiver':
        top = 'tb_receiver'
        names = ['CLK_B', 'RESET_B', 'REQ_SYNC', 'ACK', 'DATA_LINK', 'RX_DONE',
                 'OUT_VALID', 'OUT_READY', 'DATA_OUT', 'OUT_DONE', 'dut.state',
                 'dut.receive_count', 'dut.output_count', 'received', 'delivered']
    else:
        top = 'tb_handshake'
        names = ['CLK_A', 'CLK_B', 'RESET', 'dut.reset_sender', 'dut.reset_receiver',
                 'IN_VALID', 'IN_READY', 'DATA_IN', 'dut.req', 'dut.req_sync_b',
                 'dut.ack', 'dut.ack_sync_a', 'dut.data_link', 'RX_DONE',
                 'OUT_VALID', 'OUT_READY', 'DATA_OUT', 'OUT_DONE',
                 'dut.u_sender.state', 'dut.u_sender.capture_count',
                 'dut.u_sender.transfer_count', 'dut.u_receiver.state',
                 'dut.u_receiver.receive_count', 'dut.u_receiver.output_count']
    return [(top + '.' + name, name) for name in names]


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def parse_vcd(path, wanted):
    declarations, aliases, events = {}, {}, {}
    with path.open(encoding='utf-8', errors='strict') as stream:
        header_lines = []
        end_definitions_seen = False
        for line in stream:
            header_lines.append(line)
            end_definitions_seen = end_definitions_seen or '$enddefinitions' in line
            if end_definitions_seen and re.search(r'\$end\b', line):
                break
        else:
            raise ValueError('VCD sem $enddefinitions.')
        header = ''.join(header_lines)
        scopes, unit, date, version = [], None, None, None
        for match in re.finditer(r'\$(scope|upscope|var|timescale|date|version|enddefinitions)\b(.*?)\$end', header, re.S):
            directive, payload = match.groups()
            parts = payload.split()
            if directive == 'scope':
                if len(parts) < 2:
                    raise ValueError('Declaracao $scope invalida.')
                scopes.append(parts[1])
            elif directive == 'upscope':
                if not scopes:
                    raise ValueError('$upscope sem escopo pai.')
                scopes.pop()
            elif directive == 'timescale':
                scale = re.fullmatch(r'\s*(\d+)\s*(s|ms|us|ns|ps|fs)\s*', payload)
                if not scale:
                    raise ValueError('Timescale VCD nao reconhecido: ' + payload.strip())
                magnitude, suffix = int(scale.group(1)), scale.group(2)
                if magnitude <= 0:
                    raise ValueError('Timescale deve ser positivo.')
                factor = dict(s=1e9, ms=1e6, us=1e3, ns=1, ps=.001, fs=.000001)[suffix]
                unit = dict(magnitude=magnitude, unit=suffix, ns_per_tick=magnitude * factor)
            elif directive == 'date':
                date = payload.strip()
            elif directive == 'version':
                version = payload.strip()
            elif directive == 'var':
                if len(parts) < 4:
                    raise ValueError('Declaracao $var incompleta.')
                kind, width, code, reference = parts[:4]
                full = '.'.join([*scopes, reference])
                item = dict(path=full, code=code, width=int(width), kind=kind,
                            range=''.join(parts[4:]))
                if full in declarations and declarations[full] != item:
                    raise ValueError('Declaracao ambigua: ' + full)
                declarations[full] = item
                aliases.setdefault(code, []).append(full)
        if unit is None:
            raise ValueError('VCD sem $timescale explicito; nao sera presumida uma unidade.')
        missing = [name for name in wanted if name not in declarations]
        if missing:
            raise ValueError('Sinais essenciais ausentes: ' + ', '.join(missing))
        widths = {}
        for name in wanted:
            item = declarations[name]
            if item['code'] in widths and widths[item['code']] != item['width']:
                raise ValueError('Aliases com larguras inconsistentes: ' + name)
            widths[item['code']] = item['width']
            events.setdefault(item['code'], [])
        tick = 0
        last_tick = 0
        for line in stream:
            line = line.strip()
            if not line or line.startswith('$'):
                continue
            if line.startswith('#'):
                new_tick = int(line[1:])
                if new_tick < tick:
                    raise ValueError('Timestamp VCD fora de ordem.')
                tick = new_tick
                last_tick = max(last_tick, tick)
                continue
            if line[0].lower() in '01xz':
                value, code = line[0].lower(), line[1:].strip()
            elif line[0].lower() == 'b':
                pieces = line[1:].split()
                if len(pieces) != 2:
                    raise ValueError('Mudanca binaria VCD invalida: ' + line)
                value, code = pieces[0].lower(), pieces[1]
            else:
                # Reais/strings de instrumentacao nao sao usados como sinais digitais.
                continue
            if code not in events:
                continue
            if not value or any(char not in '01xz' for char in value):
                raise ValueError('Valor digital VCD invalido.')
            width = widths[code]
            value = value.rjust(width, value[0] if value[0] in 'xz' else '0')
            if len(value) != width:
                raise ValueError('Valor maior que a largura declarada do sinal: ' + code)
            history = events[code]
            if history and history[-1][0] == tick:
                history[-1] = (tick, value)  # ultima mudanca no mesmo timestamp
            elif not history or history[-1][1] != value:
                history.append((tick, value))
        for name in wanted:
            if not events[declarations[name]['code']]:
                raise ValueError('Sinal essencial sem valores no VCD: ' + name)
    return declarations, aliases, events, unit, last_tick, date, version


def intervals(history, start_ns, end_ns, factor):
    times = [tick * factor for tick, _ in history]
    index = bisect_right(times, start_ns) - 1
    value = history[index][1] if index >= 0 else None
    cursor = start_ns
    result = []
    for i in range(index + 1, len(history)):
        when = times[i]
        if when >= end_ns:
            break
        if when > cursor:
            result.append(dict(start_ns=cursor, end_ns=when, binary=value))
        cursor, value = when, history[i][1]
    if cursor < end_ns:
        result.append(dict(start_ns=cursor, end_ns=end_ns, binary=value))
    return result


def display_value(value, width, name, bench):
    if value is None:
        return 'ND'
    if any(char in 'xz' for char in value):
        return 'X' if set(value) == {'x'} else 'Z' if set(value) == {'z'} else 'X/Z'
    number = int(value, 2)
    if name.endswith('.state'):
        names = SENDER if bench == 'sender' or '.u_sender.' in name else RECEIVER
        return names.get(number, str(number))
    if width == 1 or 'count' in name or name.split('.')[-1] in {'accepted', 'transferred', 'received', 'delivered'}:
        return str(number)
    return '0x' + format(number, f'0{(width + 3) // 4}X')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vcd', type=Path, required=True)
    parser.add_argument('--bench', choices=('sender', 'receiver', 'integration'), required=True)
    parser.add_argument('--output-prefix', type=Path, required=True)
    parser.add_argument('--start-ns', type=float)
    parser.add_argument('--end-ns', type=float)
    args = parser.parse_args()
    source = args.vcd.resolve(strict=True)
    source_sha256 = digest(source)
    targets = {kind: Path(str(args.output_prefix.resolve()) + '.' + kind) for kind in ('png', 'svg', 'json')}
    if any(path.exists() for path in targets.values()):
        raise FileExistsError('Prefixo ja utilizado; PNG/SVG/JSON existentes nao serao sobrescritos.')
    selected = signals(args.bench)
    decl, aliases, events, unit, last_tick, vcd_date, version = parse_vcd(source, [name for name, _ in selected])
    full_end = last_tick * unit['ns_per_tick']
    start = args.start_ns if args.start_ns is not None else 0.0
    end = args.end_ns if args.end_ns is not None else full_end
    if not math.isfinite(start) or not math.isfinite(end) or not 0 <= start < end <= full_end:
        raise ValueError(f'Intervalo deve atender 0 <= inicio < fim <= {full_end:g} ns.')
    created = dt.datetime.now(dt.timezone.utc).isoformat()
    figure, axes = plt.subplots(len(selected), 1, figsize=(18, max(7, len(selected) * .48)),
                                sharex=True, squeeze=False)
    records = []
    span = end - start
    for ax, (name, label) in zip(axes[:, 0], selected):
        item = decl[name]
        spans = intervals(events[item['code']], start, end, unit['ns_per_tick'])
        ax.set_ylim(-.28, 1.28)
        ax.set_yticks([])
        ax.set_ylabel(label, rotation=0, ha='right', va='center', fontsize=8)
        ax.grid(axis='x', alpha=.16)
        for edge in ('top', 'right', 'left'):
            ax.spines[edge].set_visible(False)
        if item['width'] == 1:
            x = [segment['start_ns'] for segment in spans] + [end]
            y = [int(segment['binary']) if segment['binary'] in ('0', '1') else math.nan for segment in spans]
            ax.step(x, y + [y[-1]], where='post', color='#145da0', linewidth=1.05)
        for segment in spans:
            value = segment['binary']
            text = display_value(value, item['width'], name, args.bench)
            segment['display'] = text
            undefined = value is None or any(char in 'xz' for char in value)
            left, right = segment['start_ns'], segment['end_ns']
            if undefined:
                ax.axvspan(left, right, facecolor='#f7dddd', edgecolor='#b35b5b', hatch='///', alpha=.75)
            elif item['width'] > 1:
                ax.plot([left, right], [.15, .15], color='#235c44', linewidth=.8)
                ax.plot([left, right], [.85, .85], color='#235c44', linewidth=.8)
                ax.plot([left, left], [.15, .85], color='#235c44', linewidth=.6)
            # Estima espaco fisico do rotulo; nomes longos de FSM nao podem
            # invadir os intervalos vizinhos. O JSON sempre preserva o nome.
            available_inches = (right - left) / span * figure.get_figwidth() * .85
            label_text = text
            needed_inches = (len(label_text) * 6.5 * .55 + 7) / 72
            if name.endswith('.state') and not undefined and available_inches < needed_inches:
                label_text = str(int(value, 2))
                needed_inches = (len(label_text) * 6.5 * .55 + 7) / 72
            segment['plot_label'] = label_text if available_inches >= needed_inches else None
            if (item['width'] > 1 or undefined) and available_inches >= needed_inches:
                ax.text((left + right) / 2, .5, label_text, ha='center', va='center', fontsize=6.5, clip_on=True)
        records.append(dict(path=name, label=label, width=item['width'], range=item['range'], code=item['code'],
                            aliases=aliases[item['code']], source_change_count=len(events[item['code']]), intervals=spans))
    axes[-1, 0].set_xlabel('Tempo de simulação (ns); estados mantidos até o próximo evento VCD')
    axes[-1, 0].set_xlim(start, end)
    figure.suptitle(f'{args.bench} — {source.parent.name}\n{NOTICE}', fontsize=12, y=.995)
    figure.text(.01, .008, 'Hachura = X/Z ou ND (ainda não definido no VCD). Rótulos estreitos são omitidos; todos os intervalos ficam no JSON.', fontsize=8)
    figure.tight_layout(rect=(.02, .027, 1, .955), h_pad=.16)
    if digest(source) != source_sha256:
        raise ValueError('VCD mudou durante a leitura/renderizacao; use uma execucao ja encerrada.')
    args.output_prefix.parent.mkdir(parents=True, exist_ok=True)
    # Os tres arquivos sao reservados em modo exclusivo antes de salvar.
    with ExitStack() as stack:
        handles = {kind: stack.enter_context(path.open('xb')) for kind, path in targets.items()}
        figure.savefig(handles['png'], format='png', dpi=160, metadata={'Description': NOTICE})
        figure.savefig(handles['svg'], format='svg', metadata={'Title': NOTICE, 'Description': str(source), 'Date': created})
        for kind in ('png', 'svg'):
            handles[kind].flush()
        metadata = dict(schema_version=1, notice=NOTICE, generated_utc=created, bench=args.bench,
                        source=dict(path=str(source), bytes=source.stat().st_size, sha256=source_sha256,
                                    vcd_date_as_reported=vcd_date, vcd_version=version),
                        timebase=unit, full_interval_ns=[0, full_end], plotted_interval_ns=[start, end],
                        last_vcd_tick=last_tick, interpolation=False, value_at_same_timestamp='last change wins',
                        undefined_policy='X/Z preservados em binary e hachurados; ND indica ausencia de valor anterior',
                        signals=records,
                        outputs={kind: dict(path=str(targets[kind]), bytes=targets[kind].stat().st_size,
                                             sha256=digest(targets[kind])) for kind in ('png', 'svg')})
        handles['json'].write((json.dumps(metadata, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    plt.close(figure)
    print(json.dumps(dict(status='PASS', bench=args.bench, signals=len(records), interval_ns=[start, end],
                          outputs={kind: str(path) for kind, path in targets.items()}), ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as error:
        print(f'ERRO_PLOT: {type(error).__name__}: {error}', file=sys.stderr)
        sys.exit(1)
