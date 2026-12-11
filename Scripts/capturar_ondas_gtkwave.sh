#!/usr/bin/env bash
# Captura da visualizacao REAL do GTKWave, sem login grafico nem instalacao.
# Uso: bash capturar_ondas_gtkwave.sh VCD GTKW OUT_DIR_NOVO
# Reutiliza o compositor privado validado na Etapa 1. Nao remove diretorios.
set -u
set -o pipefail
umask 077

if [[ ${1:-} == --inside ]]; then
    shift
    [[ $# == 4 && $EUID != 0 ]] || exit 2
    vcd=$1; gtkw=$2; out_dir=$3; tcl_script=$4
    shell_pid=''
    cleanup() {
        # Nunca encerra uma sessao existente: apenas o PID iniciado abaixo.
        if [[ -n "$shell_pid" ]] && kill -0 "$shell_pid" 2>/dev/null; then
            kill -TERM "$shell_pid" 2>/dev/null || true
            for ((i=0; i<30; i++)); do
                kill -0 "$shell_pid" 2>/dev/null || break
                sleep 0.1
            done
            if kill -0 "$shell_pid" 2>/dev/null; then
                kill -KILL "$shell_pid" 2>/dev/null || true
            fi
        fi
        [[ -z "$shell_pid" ]] || wait "$shell_pid" 2>/dev/null || true
    }
    trap cleanup EXIT
    trap 'exit 143' TERM
    trap 'exit 130' INT

    unset DISPLAY XAUTHORITY WAYLAND_SOCKET SESSION_MANAGER
    export WAYLAND_DISPLAY=pcid-gtkwave-capture
    # Selecao Mesa limitada a estes processos; nao altera permissao de GPU.
    export LIBGL_ALWAYS_SOFTWARE=true
    gnome-shell --wayland --headless --virtual-monitor 1920x1200 \
        --wayland-display "$WAYLAND_DISPLAY" --no-x11 --sm-disable \
        >"$out_dir/gnome-shell.stdout.log" 2>"$out_dir/gnome-shell.stderr.log" &
    shell_pid=$!
    printf 'GNOME_SHELL_PID=%s\n' "$shell_pid"
    for ((i=0; i<150; i++)); do
        [[ -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" ]] && break
        kill -0 "$shell_pid" 2>/dev/null || {
            printf 'Compositor encerrou prematuramente.\n' >&2; exit 20;
        }
        sleep 0.2
    done
    [[ -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" ]] || {
        printf 'Socket Wayland ausente apos 30 s.\n' >&2; exit 21;
    }
    export GDK_BACKEND=wayland
    export PCID_CAPTURE_OUT_DIR="$out_dir"

    timeout --signal=TERM --kill-after=3s 10s gtkwave --version \
        >"$out_dir/gtkwave-version.stdout.log" 2>"$out_dir/gtkwave-version.stderr.log"
    printf 'VERSION_EXIT=%s\n' "$?"
    # GTKW define sinais, formatos e intervalo. Nao usar --exit: o Tcl exporta.
    timeout --signal=TERM --kill-after=3s 40s \
        gtkwave "$vcd" "$gtkw" --script "$tcl_script" \
        >"$out_dir/gtkwave.stdout.log" 2>"$out_dir/gtkwave.stderr.log"
    app_rc=$?
    printf 'GTKWAVE_EXIT=%s\n' "$app_rc"
    [[ "$app_rc" == 0 ]] || exit "$app_rc"
    grep -Fxq PCID_GTKWAVE_OK "$out_dir/gtkwave.stdout.log" || {
        printf 'Marcador de exportacao PS ausente.\n' >&2; exit 22;
    }
    [[ -s "$out_dir/waveform.ps" ]] || {
        printf 'PS obrigatorio ausente ou vazio.\n' >&2; exit 23;
    }
    printf 'PCID_GTKWAVE_CAPTURA_PS_VALIDADA\n'
    exit 0
fi

[[ $# == 3 ]] || {
    printf 'Uso: bash %s VCD GTKW OUT_DIR_NOVO\n' "$0" >&2; exit 2;
}
[[ $EUID != 0 ]] || { printf 'Executar como usuario normal, sem sudo.\n' >&2; exit 2; }
for tool in bash dbus-run-session gnome-shell gtkwave timeout mktemp realpath grep sha256sum; do
    command -v "$tool" >/dev/null || { printf 'Ausente: %s\n' "$tool" >&2; exit 3; }
done
vcd=$(realpath -e -- "$1") || exit 2
gtkw=$(realpath -e -- "$2") || exit 2
[[ -f "$vcd" && -r "$vcd" && -s "$vcd" ]] || {
    printf 'VCD ilegivel ou vazio.\n' >&2; exit 2;
}
[[ -f "$gtkw" && -r "$gtkw" && -s "$gtkw" ]] || {
    printf 'GTKW ilegivel ou vazio.\n' >&2; exit 2;
}
script=$(realpath -e -- "${BASH_SOURCE[0]}") || exit 2
tcl_script="${script%/*}/capturar_ondas_gtkwave.tcl"
[[ -f "$tcl_script" && -r "$tcl_script" ]] || {
    printf 'Tcl ausente ou ilegivel: %s\n' "$tcl_script" >&2; exit 2;
}
mkdir -- "$3" || { printf 'OUT_DIR deve ser novo, com pasta pai existente.\n' >&2; exit 2; }
out_dir=$(realpath -e -- "$3") || exit 2
runtime_dir=$(mktemp -d /tmp/pcid-gtkwave-capture.XXXXXX) || exit 2
mkdir -- "$runtime_dir/config" "$runtime_dir/cache" "$runtime_dir/data" || exit 2
printf 'VCD=%s\nGTKW=%s\nOUT_DIR=%s\nRUNTIME_TEMPORARIO=%s\nBACKEND=wayland\nPS_REQUIRED=1\nPNG_OPTIONAL=1\nVISUAL_INSPECTION_REQUIRED=1\n' \
    "$vcd" "$gtkw" "$out_dir" "$runtime_dir" >"$out_dir/contexto.log"
sha256sum -- "$vcd" "$gtkw" "$script" "$tcl_script" >"$out_dir/inputs.sha256" || exit 2
export XDG_RUNTIME_DIR="$runtime_dir"
export XDG_CONFIG_HOME="$runtime_dir/config"
export XDG_CACHE_HOME="$runtime_dir/cache"
export XDG_DATA_HOME="$runtime_dir/data"
export GSETTINGS_BACKEND=memory
export NO_AT_BRIDGE=1
export LC_ALL=C.UTF-8
# D-Bus e compositor privados; nenhuma sessao GDM, servico ou configuracao alterada.
# O timeout externo inclui compositor (30 s), versao (10 s), GTKWave (40 s) e cleanup.
timeout --signal=TERM --kill-after=8s 95s \
    dbus-run-session -- bash "$script" --inside "$vcd" "$gtkw" "$out_dir" "$tcl_script" \
    >"$out_dir/sessao.stdout.log" 2>"$out_dir/sessao.stderr.log"
rc=$?
printf '%s\n' "$rc" >"$out_dir/exit-code.txt"
printf 'EXIT=%s\nPS_PRESENT=%s\nPNG_PRESENT=%s\nVISUAL_INSPECTION_REQUIRED=1\n' \
    "$rc" "$([[ -s "$out_dir/waveform.ps" ]] && printf 1 || printf 0)" \
    "$([[ -s "$out_dir/waveform.png" ]] && printf 1 || printf 0)" >"$out_dir/status.txt"
printf 'EXIT=%s OUT_DIR=%s RUNTIME_TEMPORARIO=%s\n' "$rc" "$out_dir" "$runtime_dir"
exit "$rc"
