# Executado pelo GTKWave 3.3.116 apos carregar VCD e GTKW pela linha de comando.
# Fonte do PS: exemplo oficial instalado /usr/share/doc/gtkwave/examples/des.tcl.
# Fonte do PNG: menu.c (Grab To File) + argumentos de menu em tcl_helper.c.
# A captura e da propria janela privada; nao acessa a sessao grafica do usuario.
# PS e obrigatorio. PNG pode falhar por limitacao do backend e fica registrado.

proc pcid_require_file {path prefix} {
    if {![file exists $path] || ![file isfile $path] || [file size $path] <= 0} {
        error "Arquivo ausente ou vazio: $path"
    }
    set stream [open $path rb]
    set header [read $stream [string length $prefix]]
    close $stream
    if {$header ne $prefix} {error "Assinatura inesperada: $path"}
}

if {[catch {
    puts "PCID_GTKWAVE_CAPTURA_INICIO"
    puts "TCL_VERSION=[info patchlevel]"
    puts "DUMP=[gtkwave::getDumpFileName]"
    puts "DUMP_TYPE=[gtkwave::getDumpType]"
    set nfacs [gtkwave::getNumFacs]
    puts "NUM_FACS=$nfacs"
    if {$nfacs <= 0} {error "VCD sem sinais"}
    foreach cmd {getTotalNumTraces getDisplayedSignals getMinTime getMaxTime} {
        if {![llength [info commands gtkwave::$cmd]]} {
            error "Comando ausente nesta compilacao: $cmd"
        }
    }
    set ntraces [gtkwave::getTotalNumTraces]
    set displayed [gtkwave::getDisplayedSignals]
    puts "TOTAL_TRACES=$ntraces"
    puts "DISPLAYED_SIGNALS=[llength $displayed]"
    puts "DISPLAYED_SIGNAL_NAMES=$displayed"
    puts "MIN_TIME=[gtkwave::getMinTime]"
    puts "MAX_TIME=[gtkwave::getMaxTime]"
    if {$ntraces <= 0 || ![llength $displayed]} {
        error "GTKW nao carregou sinais na visualizacao"
    }
    gtkwave::/Time/Zoom/Zoom_Full
    foreach cmd {getFromEntry getToEntry} {
        if {[llength [info commands gtkwave::$cmd]]} {
            puts "$cmd=[gtkwave::$cmd]"
        }
    }
    if {![info exists ::env(PCID_CAPTURE_OUT_DIR)]} {
        error "PCID_CAPTURE_OUT_DIR ausente"
    }
    set out $::env(PCID_CAPTURE_OUT_DIR)
    if {![file isdirectory $out]} {error "Pasta de captura ausente"}
    set ps [file join $out waveform.ps]
    set png [file join $out waveform.png]
    set metadata [file join $out tcl-result.txt]
    foreach path [list $ps $png $metadata] {
        if {[file exists $path]} {error "Saida ja existe; nao sobrescrever: $path"}
    }
    # Preserva sinais/formatacao do GTKW e mostra a transacao inteira.
    if {[llength [info commands gtkwave::nop]]} {gtkwave::nop}
    for {set i 0} {$i < 10} {incr i} {
        after 100
        gtkwave::nop
    }
    # Ajuste final apos mapear/redimensionar a janela: o resize inicial pode
    # substituir o zoom solicitado antes do primeiro desenho.
    gtkwave::/Time/Zoom/Zoom_Full
    after 100
    gtkwave::nop
    gtkwave::/File/Print_To_File PS {Letter (8.5" x 11")} Full $ps
    pcid_require_file $ps {%!PS}
    puts "PCID_GTKWAVE_PS_OK"
    puts "PS_BYTES=[file size $ps]"

    set png_status FAILED
    set png_message "Comando Grab_To_File ausente"
    if {[llength [info commands gtkwave::/File/Grab_To_File]]} {
        if {[catch {
            if {[llength [info commands gtkwave::nop]]} {gtkwave::nop}
            gtkwave::/File/Grab_To_File $png
            pcid_require_file $png "\x89PNG\r\n\x1a\n"
        } png_message]} {
            puts stderr "PCID_GTKWAVE_PNG_FALHOU=$png_message"
        } else {
            set png_status OK
            set png_message "Arquivo PNG nao vazio, assinatura valida; conferir visualmente"
            puts "PCID_GTKWAVE_PNG_OK"
            puts "PNG_BYTES=[file size $png]"
        }
    } else {
        puts stderr "PCID_GTKWAVE_PNG_FALHOU=$png_message"
    }

    set stream [open $metadata {WRONLY CREAT EXCL}]
    puts $stream "PS_STATUS=OK"
    puts $stream "PS_BYTES=[file size $ps]"
    puts $stream "PNG_STATUS=$png_status"
    puts $stream "PNG_MESSAGE=$png_message"
    puts $stream "NUM_FACS=$nfacs"
    puts $stream "TOTAL_TRACES=$ntraces"
    puts $stream "DISPLAYED_SIGNALS=[llength $displayed]"
    puts $stream "VISUAL_INSPECTION_REQUIRED=1"
    close $stream
    # Este marcador afirma somente o PS valido; PNG tem status independente.
    puts "PCID_GTKWAVE_OK"
    flush stdout
    flush stderr
} message]} {
    puts stderr "PCID_GTKWAVE_CAPTURA_FALHOU=$message"
    flush stderr
    exit 2
}
gtkwave::/File/Quit
