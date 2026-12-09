#!/usr/bin/env python3
"""Exporta seletivamente um WORK_HOME ORFS concluído, sem executar ferramentas EDA.

Exemplo (dentro da VM):
  python3 Scripts/coletar_resultados_fisicos.py --work-home /caminho/WORK_HOME \
      --platform nangate45 --output-dir /caminho/exportacao_nova

O diretório de saída deve ser novo. Os arquivos de origem não são modificados.
Os números provêm de relatórios reais; ausência de métrica resulta em null.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import sys


STAGE_NAMES = (
    '1_1_yosys_canonicalize', '1_2_yosys', '1_synth',
    '2_1_floorplan', '2_2_floorplan_macro', '2_3_floorplan_tapcell',
    '2_4_floorplan_pdn', '3_1_place_gp_skip_io', '3_2_place_iop',
    '3_3_place_gp', '3_4_place_resized', '3_5_place_dp', '4_1_cts',
    '4_rsz_lec_check', '4_rsz_lec', '5_1_grt', '5_2_route',
    '5_3_fillcell', '6_1_fill', '6_1_merge', '6_final_lec_check',
    '6_final_lec', '6_report',
)
REPORT_NAMES = (
    '2_floorplan_final.rpt', '3_global_place.rpt', '3_resizer.rpt',
    '3_detailed_place.rpt', '4_cts_final.rpt', '5_global_route.rpt',
    '5_route_drc.rpt', '5_route_drc.json', 'drt_antennas.log',
    'grt_antennas.log', '6_finish.rpt', 'synth_check.txt', 'synth_stat.txt',
)
HOOK_NAME = re.compile(r'(cdc|bundled|per_clock|clock_timing|post_timing)|^timing_.+_(max|min)\.(json|rpt)$', re.I)
HOOK_SUFFIXES = {'.rpt', '.json', '.log', '.txt', '.tcl', '.sdc', '.csv'}
TIMING_REPORT_NAME = re.compile(r'^timing_(.+)_(max|min)\.json$')
OPENSTA_JSON_REFERENCE = 'https://github.com/The-OpenROAD-Project/OpenSTA/blob/master/search/ReportPath.cc'
PLATFORM_UNIT_NAMES = dict(timing='time', capacitance='capacitance',
                           resistance='resistance', voltage='voltage',
                           current='current', power='power', distance='distance')


class ObjectPairs(list):
    """Distingue objetos JSON de arrays, preservando chaves repetidas."""


def read_metrics(path: Path) -> tuple[dict, list[dict]]:
    """Reconstrói objetos com última chave vencedora e registra duplicações."""
    parsed = json.loads(path.read_text(encoding='utf-8-sig'),
                        object_pairs_hook=ObjectPairs, parse_constant=str)
    duplicates = []

    def visit(node, location='$'):
        if isinstance(node, ObjectPairs):
            result, occurrences = {}, {}
            for key, value in node:
                item = visit(value, location + '[' + json.dumps(key) + ']')
                occurrences.setdefault(key, []).append(item)
                result[key] = item
            for key, values in occurrences.items():
                if len(values) > 1:
                    duplicates.append(dict(object_path=location, key=key,
                                           occurrences=len(values), values=values,
                                           selected_value=values[-1], rule='last_key_wins'))
            return result
        if isinstance(node, list):
            return [visit(value, f'{location}[{index}]') for index, value in enumerate(node)]
        if isinstance(node, float) and not math.isfinite(node):
            return str(node)
        return node

    data = visit(parsed)
    if not isinstance(data, dict):
        raise ValueError(f'Métricas não são um objeto JSON: {path}')
    return data, duplicates


def number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) else None


def metric(raw, key):
    return number(raw.get(key))


def platform_unit_facts(path: Path, work: Path):
    """Lê unidades publicadas; biblioteca/plataforma não é inferida pelo nome."""
    data, duplicates = read_metrics(path) if path.is_file() else ({}, [])
    source = path.relative_to(work).as_posix()
    facts = {}
    for name, suffix in PLATFORM_UNIT_NAMES.items():
        key = f'run__flow__platform__{suffix}_units'
        raw_value = data.get(key)
        value = raw_value.strip() if isinstance(raw_value, str) and raw_value.strip() else None
        facts[name] = dict(value=value, source=source if path.is_file() else None,
                           key=key, status='reported' if value is not None else 'unavailable')
    return facts, duplicates


def time_unit_to_ns(value):
    if not isinstance(value, str):
        return None
    match = re.fullmatch(r'\s*(\d+(?:\.\d*)?(?:[eE][-+]?\d+)?)\s*(s|ms|us|ns|ps|fs)\s*', value)
    if not match:
        return None
    multiplier = dict(s=1e9, ms=1e6, us=1e3, ns=1, ps=1e-3, fs=1e-6)
    return float(match.group(1)) * multiplier[match.group(2)]


def half_print_quantum(token):
    """Meia unidade da última casa impressa, na unidade do número literal."""
    mantissa, _, exponent = token.lower().partition('e')
    return 0.5 * 10.0 ** (int(exponent or '0') - len(mantissa.partition('.')[2]))


def timing_group(raw, mode):
    prefix = f'finish__timing__{mode}__'
    ws = metric(raw, prefix + 'ws')
    reported_wns = metric(raw, prefix + 'wns')
    return dict(worst_slack=ws, wns=min(0, ws) if ws is not None else None,
                tns=metric(raw, prefix + 'tns'),
                reported_wns=reported_wns,
                wns_rule='min(0, worst_slack); null se WS ausente',
                source_keys=dict(worst_slack=prefix + 'ws', tns=prefix + 'tns'))


def sdc_clocks(path: Path | None):
    result = dict(source=None, period_unit='unidade nativa SDC/OpenSTA, sem conversão',
                  clocks=[], unresolved_commands=[])
    if path is None:
        return result
    result['source'] = path.name
    text = re.sub(r'\\\r?\n', ' ', path.read_text(encoding='utf-8', errors='replace'))
    token = r'(\{[^{}]*\}|"(?:\\.|[^"\\])*"|[^\s;]+)'
    for index, line in enumerate(text.splitlines(), 1):
        if not re.match(r'^\s*create_clock\b', line):
            continue
        command = line.strip()
        name_match = re.search(r'(?:^|\s)-name\s+' + token, command)
        period_match = re.search(r'(?:^|\s)-period\s+' + token, command)
        unwrap = lambda value: value[1:-1] if value[:1] in '{"' else value
        name = unwrap(name_match.group(1)) if name_match else None
        expression = unwrap(period_match.group(1)) if period_match else None
        try:
            period = number(float(expression)) if expression is not None else None
        except ValueError:
            period = None
        if name is None or period is None:
            result['unresolved_commands'].append(dict(source_line=index, command=command,
                                                      reason='nome/período não literais; Tcl não foi executado'))
        result['clocks'].append(dict(name=name, period=period, period_expression=expression,
                                     source_line=index, command=command))
    return result


def per_clock_metrics(raw):
    """Somente dimensões clock: explicitamente publicadas; nunca copia o WS global."""
    clocks = {}
    for key, value in raw.items():
        if not key.startswith('finish__timing__'):
            continue
        dimensions = [part[6:] for part in key.split('__') if part.startswith('clock:')]
        for name in dimensions:
            clock = clocks.setdefault(name, dict(raw_metrics={}, setup={}, hold={}, fmax_hz=None))
            clock['raw_metrics'][key] = value
            if key.startswith('finish__timing__fmax__'):
                clock['fmax_hz'] = number(value)
            for mode in ('setup', 'hold'):
                if key.startswith(f'finish__timing__{mode}__ws__'):
                    ws = number(value)
                    clock[mode][key] = dict(worst_slack=ws, wns=min(0, ws) if ws is not None else None)
                elif key.startswith(f'finish__timing__{mode}__tns__'):
                    clock[mode][key] = dict(tns=number(value))
    return clocks


def path_report_metrics(path: Path, clock: str, delay: str, time_unit_fact=None):
    """OpenSTA report_checks: checks[].slack usa segundos internos, não ns UI.

    A estrutura e a unidade são descritas por ReportPath::reportJson. Nenhum
    slack global é usado. O menor slack por endpoint evita duplicar TNS quando
    o relatório contiver mais de uma aresta/caminho para o mesmo endpoint.
    """
    result = dict(source=path.name, status='unparsed', schema_reference=OPENSTA_JSON_REFERENCE,
                  raw_slack_unit='s (delayAsFloat interno de OpenSTA reportJson)',
                  normalized_slack_unit='ns', group_path_limit=100000,
                  worst_slack_ns=None, wns_ns=None, tns_ns=None)
    # Preserva a precisão disponível: converter s -> ns não recupera dígitos
    # omitidos por report_checks -digits na serialização JSON.
    lexemes = re.findall(r'"slack"\s*:\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)',
                         path.read_text(encoding='utf-8-sig', errors='replace'))
    result['json_slack_precision'] = dict(
        source=path.name,
        mantissa_fraction_digits=sorted({len(re.split('[eE]', value)[0].partition('.')[2]) for value in lexemes}),
        note='Valores conservam o arredondamento do JSON; a conversão para ns não acrescenta precisão. O .rpt pode publicar mais casas.')
    try:
        report, duplicates = read_metrics(path)
    except (OSError, ValueError) as error:
        result.update(status='unsupported_schema', reason=str(error))
        return result
    result['duplicated_json_keys'] = duplicates
    checks = report.get('checks')
    if not isinstance(checks, list):
        result.update(status='unsupported_schema', reason='Esperado objeto JSON com checks[].')
        return result
    result['reported_checks'] = len(checks)
    if not checks:
        result.update(status='no_paths', endpoint_count=0,
                      reason='Nenhum path; não equivale a timing aprovado ou TNS zero.')
        return result
    endpoints = {}
    for check in checks:
        if not isinstance(check, dict):
            result.update(status='unsupported_schema', reason='Check não é objeto JSON.')
            return result
        slack = number(check.get('slack'))
        endpoint = check.get('endpoint')
        if slack is None or not isinstance(endpoint, str) or not endpoint:
            result.update(status='unsupported_schema', reason='Check sem slack numérico finito ou endpoint.')
            return result
        if check.get('path_group') != clock or check.get('path_type') != delay:
            result.update(status='unsupported_schema', reason='Grupo/tipo não coincide com o nome do relatório.')
            return result
        endpoints[endpoint] = min(endpoints.get(endpoint, slack), slack)
    ws = min(endpoints.values())
    tns = sum(min(0, slack) for slack in endpoints.values())
    limit_reached = len(checks) >= result['group_path_limit']
    result.update(status='parsed', endpoint_count=len(endpoints),
                  negative_slack_endpoints=sum(slack < 0 for slack in endpoints.values()),
                  group_path_limit_reached=limit_reached,
                  worst_slack_seconds=ws, wns_seconds=min(0, ws),
                  observed_tns_seconds=tns, worst_slack_ns=ws * 1e9,
                  wns_ns=min(0, ws) * 1e9,
                  tns_ns=None if limit_reached else tns * 1e9,
                  observed_tns_ns=tns * 1e9,
                  tns_definition='soma min(0, pior slack por endpoint reportado); null se limite atingido',
                  coverage_note='hook solicita 1 pior path/endpoint, limite 100000; isto não prova que todos os endpoints do design estão restringidos')
    ws_tokens = [value for value in lexemes if float(value) == ws]
    json_half_quantum_ns = max((half_print_quantum(value) * 1e9 for value in ws_tokens), default=None)
    result['json_slack_precision']['worst_slack_half_print_quantum_ns'] = json_half_quantum_ns
    companion = path.with_suffix('.rpt')
    if companion.is_file():
        pattern = r'^\s*([-+]?\d+(?:\.\d*)?(?:[eE][-+]?\d+)?)\s+slack\s+\((?:MET|VIOLATED)\)'
        rpt_tokens = re.findall(pattern, companion.read_text(encoding='utf-8', errors='replace'), re.M)
        if rpt_tokens:
            rpt_token = min(rpt_tokens, key=float)
            rpt_ws = float(rpt_token)
            unit_value = time_unit_fact.get('value') if time_unit_fact else None
            factor = time_unit_to_ns(unit_value)
            rpt_half_quantum_ns = half_print_quantum(rpt_token) * factor if factor is not None else None
            tolerance = (json_half_quantum_ns + rpt_half_quantum_ns + 1e-12
                         if json_half_quantum_ns is not None and rpt_half_quantum_ns is not None else None)
            rpt_ws_ns = rpt_ws * factor if factor is not None else None
            result['rpt_unit_crosscheck'] = dict(source=companion.name, reported_rpt_unit=unit_value,
                unit_source=time_unit_fact, worst_slack=rpt_ws, worst_slack_ns=rpt_ws_ns,
                tolerance_ns=tolerance, tolerance_basis='soma das meias unidades das últimas casas impressas no JSON e RPT',
                status='unit_or_precision_unavailable' if tolerance is None else (
                    'matched' if abs(rpt_ws_ns - result['worst_slack_ns']) <= tolerance else 'mismatch_check_report_units'))
    return result


def append_hook_metrics(treated, reports_dir, time_unit_fact=None):
    """Integra somente relatórios por clock presentes e grupos identificados."""
    for path in sorted(reports_dir.glob('timing_*_*.json')):
        match = TIMING_REPORT_NAME.fullmatch(path.name)
        if match:
            clock, delay = match.groups()
            clock_metrics = treated['timing']['per_clock'].setdefault(clock, dict(raw_metrics={}, fmax_hz=None))
            clock_metrics['setup' if delay == 'max' else 'hold'] = path_report_metrics(path, clock, delay, time_unit_fact)
    endpoints = reports_dir / 'cdc_endpoints.json'
    if endpoints.is_file():
        data, duplicates = read_metrics(endpoints)
        treated['cdc'] = dict(endpoint_counts={key: len(value) if isinstance(value, list) else None
                                               for key, value in data.items()},
                              source=endpoints.name, duplicated_json_keys=duplicates,
                              interpretation='contagens descobertas pelo hook; não equivale a signoff CDC')


def treated_metrics(raw, platform, design, variant, final_sdc, route_raw):
    area_prefix = 'finish__design__'
    area_keys = dict(instance_area_um2='instance__area', stdcell_area_um2='instance__area__stdcell',
                     macro_area_um2='instance__area__macros', core_area_um2='core__area',
                     die_area_um2='die__area', utilization_fraction='instance__utilization',
                     stdcell_utilization_fraction='instance__utilization__stdcell')
    area = {name: metric(raw, area_prefix + key) for name, key in area_keys.items()}
    util = area['utilization_fraction']
    area['utilization_percent'] = 100 * util if util is not None else None
    area['source_keys'] = {name: area_prefix + key for name, key in area_keys.items()}
    area['utilization_basis'] = 'fração publicada no JSON ORFS; percentual = 100 × fração, sem recalcular pela área'
    instance_prefix = area_prefix + 'instance__count'
    counts = dict(total_instances=metric(raw, instance_prefix),
                  stdcell_instances=metric(raw, instance_prefix + '__stdcell'),
                  macros=metric(raw, instance_prefix + '__macros'),
                  sequential_cells=metric(raw, instance_prefix + '__class:sequential_cell'),
                  clock_buffers=metric(raw, instance_prefix + '__class:clock_buffer'),
                  timing_repair_buffers=metric(raw, instance_prefix + '__class:timing_repair_buffer'),
                  fill_cells=metric(raw, instance_prefix + '__class:fill_cell'),
                  tap_cells=metric(raw, instance_prefix + '__class:tap_cell'),
                  io=metric(raw, area_prefix + 'io'), nets=metric(raw, area_prefix + 'nets'))
    power = {name: metric(raw, key) for name, key in {
        'total_w': 'finish__power__total', 'internal_w': 'finish__power__internal__total',
        'switching_w': 'finish__power__switching__total', 'leakage_w': 'finish__power__leakage__total'}.items()}
    power.update(activity_provenance='estimativa ORFS/OpenSTA com atividade padrão/não especificada; sem evidência VCD/SAIF coletada',
                 post_activity_power_verified=False)
    return dict(schema_version=1, platform=platform, design=design, variant=variant,
                units=dict(area='um^2, convenção das métricas ORFS', power='W, convenção das métricas ORFS',
                           timing='unidade nativa OpenSTA; confirmar report_units, sem conversão', fmax='Hz'),
                timing=dict(setup=timing_group(raw, 'setup'), hold=timing_group(raw, 'hold'),
                            fmax_hz=metric(raw, 'finish__timing__fmax'), per_clock=per_clock_metrics(raw),
                            per_clock_policy='Somente métricas com dimensão clock:; slacks globais não são atribuídos a clocks'),
                area=area, counts=counts, power=power, sdc=sdc_clocks(final_sdc),
                routing=dict(drc_errors=metric(route_raw, 'detailedroute__route__drc_errors'),
                             violating_antenna_nets=metric(route_raw, 'detailedroute__antenna__violating__nets'),
                             violating_antenna_pins=metric(route_raw, 'detailedroute__antenna__violating__pins'),
                             source='logs/.../5_2_route.json, quando disponível'),
                final_flow=dict(errors=metric(raw, 'finish__flow__errors__count'),
                                warnings=metric(raw, 'finish__flow__warnings__count')))


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write_json(path, data):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write('\n')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--work-home', type=Path, required=True)
    parser.add_argument('--platform', choices=('nangate45', 'sky130hd'), required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(argv)
    work = args.work_home.resolve(strict=True)
    output = args.output_dir.resolve()
    if output.exists():
        raise FileExistsError(f'O diretório de exportação deve ser novo: {output}')
    candidates = sorted((work / 'logs' / args.platform).glob('**/6_report.json'))
    if len(candidates) != 1:
        raise ValueError(f'Esperado exatamente um logs/{args.platform}/<design>/<variant>/6_report.json em WORK_HOME; encontrados {len(candidates)}. Use WORK_HOME isolado para cada execução.')
    final_metrics = candidates[0]
    suffix = final_metrics.parent.relative_to(work / 'logs')
    parts = suffix.parts
    if len(parts) != 3:
        raise ValueError(f'Estrutura ORFS inesperada: {suffix}; esperado platform/design/variant')
    _, design, variant = parts
    directories = {name: work / name / suffix for name in ('logs', 'reports', 'results')}
    final_gds = directories['results'] / '6_final.gds'
    if not final_gds.is_file() or final_gds.stat().st_size == 0:
        raise FileNotFoundError(f'GDS final ausente/vazio: {final_gds}')
    raw, duplicates = read_metrics(final_metrics)
    if not any(key.startswith('finish__') for key in raw):
        raise ValueError(f'JSON final não contém métricas finish__: {final_metrics}')
    selected = set()
    missing = []

    def select(path, optional=True):
        if not path.is_file():
            if optional:
                missing.append(path.relative_to(work).as_posix())
                return
            raise FileNotFoundError(path)
        if not path.resolve(strict=True).is_relative_to(work):
            raise ValueError(f'Arquivo selecionado aponta para fora de WORK_HOME: {path}')
        selected.add(path)

    for extension in ('gds', 'def', 'odb', 'v', 'sdc', 'spef'):
        select(directories['results'] / ('6_final.' + extension))
    for name in REPORT_NAMES:
        select(directories['reports'] / name)
    # Imagens produzidas pelo próprio OpenROAD, sem exigir uma sessão GUI Windows.
    for pattern in ('final_*.webp', 'final_*.png', 'cts_*.webp', 'cts_*.png'):
        for image in directories['reports'].glob(pattern):
            select(image)
    for name in STAGE_NAMES:
        for extension in ('.log', '.json'):
            select(directories['logs'] / (name + extension))
    for directory in directories.values():
        if directory.is_dir():
            for path in directory.rglob('*'):
                if path.is_file() and path.suffix.lower() in HOOK_SUFFIXES and HOOK_NAME.search(path.name):
                    select(path)
    route_path = directories['logs'] / '5_2_route.json'
    route_raw, route_duplicates = read_metrics(route_path) if route_path.is_file() else ({}, [])
    sdc_path = directories['results'] / '6_final.sdc'
    treated = treated_metrics(raw, args.platform, design, variant,
                              sdc_path if sdc_path.is_file() else None, route_raw)
    unit_facts, unit_duplicates = platform_unit_facts(directories['logs'] / '2_1_floorplan.json', work)
    # As unidades nativas UI/Liberty são distintas das métricas de API SI:
    # por exemplo power_units=1nW não muda os valores power.*_w já em watts.
    treated['units'].update(timing=unit_facts['timing']['value'],
        capacitance=unit_facts['capacitance']['value'], resistance=unit_facts['resistance']['value'],
        voltage=unit_facts['voltage']['value'], current=unit_facts['current']['value'],
        distance=unit_facts['distance']['value'], platform_power=unit_facts['power']['value'],
        platform_native={name: fact['value'] for name, fact in unit_facts.items()},
        sources=unit_facts, duplicated_unit_json_keys=unit_duplicates,
        note='platform_native contém unidades UI/Liberty publicadas; power.*_w são métricas de API em W e os slacks de report_checks JSON são segundos internos, convertidos explicitamente para ns.')
    treated['sdc']['period_unit'] = unit_facts['timing']['value']
    treated['sdc']['period_unit_source'] = unit_facts['timing']
    for mode in ('setup', 'hold'):
        treated['timing'][mode]['unit'] = unit_facts['timing']['value']
        treated['timing'][mode]['unit_source'] = unit_facts['timing']
    append_hook_metrics(treated, directories['reports'], unit_facts['timing'])
    treated['availability'] = dict(optional_files_absent=missing,
                                   cdc_and_post_timing_files=[p.relative_to(work).as_posix() for p in sorted(selected) if HOOK_NAME.search(p.name)])
    treated['warnings'] = [
        'WNS = min(0, worst slack); WS positivo não é WNS positivo.',
        'Área/contagens usam a última ocorrência de cada chave JSON; duplicações estão registradas.',
        'DRC de detailed routing não constitui signoff DRC/LVS de foundry.',
        'Não foi inferida potência com atividade VCD/SAIF nem temporização por clock a partir de métricas globais.',
    ]
    output.mkdir(parents=True, exist_ok=False)
    for source in sorted(selected):
        destination = output / 'artefatos' / source.relative_to(work)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with source.open('rb') as origin, destination.open('xb') as target:
            shutil.copyfileobj(origin, target)
        shutil.copystat(source, destination)
    write_json(output / 'metricas_raw.json', raw)
    write_json(output / 'chaves_duplicadas.json', dict(rule='last_key_wins',
               final_metrics=dict(source=final_metrics.relative_to(work).as_posix(), keys=duplicates),
               route_metrics=dict(source=route_path.relative_to(work).as_posix(), keys=route_duplicates)))
    write_json(output / 'metricas_tratadas.json', treated)
    write_json(output / 'coleta.json', dict(schema_version=1, status='PASS',
               utc=dt.datetime.now(dt.timezone.utc).isoformat(), platform=args.platform,
               design=design, variant=variant, source_work_home=str(work), output_dir=str(output),
               copied_files=len(selected), source_files_modified=False,
               duplicated_final_keys=len(duplicates), duplicated_route_keys=len(route_duplicates),
               final_metrics_sha256=sha(final_metrics), final_gds_sha256=sha(final_gds),
               collector_sha256=sha(Path(__file__)), physical_signoff_claimed=False))
    manifest_files = []
    for path in sorted(output.rglob('*')):
        if path.is_file():
            manifest_files.append(dict(path=path.relative_to(output).as_posix(), bytes=path.stat().st_size,
                                       sha256=sha(path)))
    write_json(output / 'manifesto_sha256.json', dict(algorithm='SHA-256',
               excludes=['manifesto_sha256.json (o próprio manifesto)'], files=manifest_files))
    print(json.dumps(dict(status='PASS', platform=args.platform, output_dir=str(output),
                          copied_files=len(selected), duplicated_final_keys=len(duplicates),
                          setup_ws=treated['timing']['setup']['worst_slack'],
                          setup_wns=treated['timing']['setup']['wns'],
                          cell_area_um2=treated['area']['instance_area_um2']), ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f'ERRO_COLETA: {type(error).__name__}: {error}', file=sys.stderr)
        sys.exit(1)
