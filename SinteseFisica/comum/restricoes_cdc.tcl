# ENGG56: restricoes de dois dominios, sem exclusao geral entre clocks.
# Fontes: RTL preservado e Documentacao/RESET_E_CDC.md.
# Carregar apenas depois de link_design/read_db. Os nomes reais sao conferidos
# em runtime: nenhuma colecao vazia e aceita como uma excecao bem aplicada.
namespace eval ::pcid_cdc {
    variable endpoints [dict create]
}

proc ::pcid_cdc::require_count {label objects expected} {
    set objects [lsort -unique $objects]
    if {[llength $objects] != $expected} {
        set names {}
        foreach object $objects { lappend names [get_full_name $object] }
        error "CDC: $label: esperado=$expected encontrado=[llength $objects]; nomes=$names"
    }
    return $objects
}

proc ::pcid_cdc::nets_matching {expression} {
    set result {}
    foreach net [get_nets -hierarchical -quiet *] {
        if {[regexp $expression [get_full_name $net]]} { lappend result $net }
    }
    return [lsort -unique $result]
}

proc ::pcid_cdc::data_pin {cell} {
    # D e o pino de dados nas bibliotecas Nangate45 e sky130_fd_sc_hd.
    set result [get_pins -quiet "[get_full_name $cell]/D"]
    return [require_count "pino D de [get_full_name $cell]" $result 1]
}

proc ::pcid_cdc::q_pin {cell} {
    set result [get_pins -quiet "[get_full_name $cell]/Q"]
    return [require_count "pino Q de [get_full_name $cell]" $result 1]
}

proc ::pcid_cdc::cells_driving_nets {label nets expected} {
    set result {}
    foreach net $nets {
        set drivers [get_pins -quiet -of_objects $net -filter {direction==output}]
        if {[llength $drivers] != 1} {
            error "CDC: $label: rede [get_full_name $net] nao tem exatamente um driver"
        }
        set cell [get_cells -quiet -of_objects $drivers]
        if {[llength $cell] != 1} { error "CDC: driver sem celula unica em $label" }
        # Falha deliberadamente se uma mudanca de sintese/rename deixou um buffer
        # ou outro tipo de celula no lugar do registrador identificado pela rede.
        data_pin $cell
        q_pin $cell
        lappend result {*}$cell
    }
    return [require_count $label $result $expected]
}

proc ::pcid_cdc::first_stage_cell {instance_name signal_name} {
    set expression [format {(^|[/.])%s[/.]%s$} $instance_name $signal_name]
    set nets [nets_matching $expression]
    if {[llength $nets] == 0} {
        error "CDC: rede de $instance_name/$signal_name ausente; conferir netlist real"
    }
    return [cells_driving_nets "$instance_name/$signal_name" $nets 1]
}

proc ::pcid_cdc::second_stage_cell {label first} {
    set first_q [q_pin $first]
    set sinks [get_fanout -from $first_q -flat -endpoints_only]
    set result {}
    foreach sink $sinks {
        set cells [get_cells -quiet -of_objects $sink]
        if {[llength $cells] != 1} { error "CDC: $label FF1 alimenta endpoint sem FF" }
        set data [data_pin $cells]
        if {[get_full_name $sink] ne [get_full_name $data]} {
            error "CDC: $label FF1 alimenta pino funcional inesperado [get_full_name $sink]"
        }
        lappend result {*}$cells
    }
    set result [require_count "$label FF2 e fanout exclusivo de FF1" $result 1]
    if {[get_full_name $first] eq [get_full_name $result]} {
        error "CDC: $label perdeu a separacao dos dois estagios"
    }
    return $result
}

proc ::pcid_cdc::raw_reset_pin {cell} {
    set result {}
    foreach pin [get_pins -quiet -of_objects $cell -filter {direction==input}] {
        set name [get_full_name $pin]
        if {![regexp {/(RN|SN|RESET_B|SET_B|RESET|SET|CLR|PRE)$} $name]} { continue }
        set raw_input 0
        foreach source [get_fanin -to $pin -flat -startpoints_only] {
            if {[get_full_name $source] eq "RESET"} { set raw_input 1 }
        }
        if {$raw_input} { lappend result $pin }
    }
    return [require_count "reset assincrono externo de [get_full_name $cell]" $result 1]
}

proc ::pcid_cdc::discover {} {
    variable endpoints
    set endpoints [dict create]
    set synchronizer_cells {}
    set raw_reset_pins {}
    foreach {label instance first_name} {
        req u_req_sync sync_ff1
        ack u_ack_sync sync_ff1
        reset_a u_reset_a reset_ff1
        reset_b u_reset_b reset_ff1
    } {
        set first [first_stage_cell $instance $first_name]
        set second [second_stage_cell $label $first]
        dict set endpoints ${label}_ff1_q [q_pin $first]
        dict set endpoints ${label}_ff1_d [data_pin $first]
        dict set endpoints ${label}_ff2_q [q_pin $second]
        dict set endpoints ${label}_ff2_d [data_pin $second]
        lappend synchronizer_cells {*}$first {*}$second
        if {$label in {reset_a reset_b}} {
            lappend raw_reset_pins {*}[raw_reset_pin $first] {*}[raw_reset_pin $second]
        }
    }
    dict set endpoints synchronizer_cells [require_count "oito FF das quatro cadeias" $synchronizer_cells 8]
    dict set endpoints raw_reset_pins [require_count "quatro pinos de reset externo" $raw_reset_pins 4]
    set link_nets [nets_matching {(^|[/.])(u_sender[/.]DATA_LINK|data_link)\[[0-9]+\]$}]
    set link_cells [cells_driving_nets "dezesseis lancadores DATA_LINK" $link_nets 16]
    set bank_nets [nets_matching {(^|[/.])u_receiver[/.]storage\[[0-9]+\](\[[0-9]+\])?$}]
    set bank_cells [cells_driving_nets "256 registradores storage Receiver" $bank_nets 256]
    set link_q {}
    foreach cell $link_cells { lappend link_q {*}[q_pin $cell] }
    set bank_d {}
    foreach cell $bank_cells { lappend bank_d {*}[data_pin $cell] }
    # Drivers reais, sem presumir qual saida Q/QN foi utilizada.
    set link_q {}
    foreach net $link_nets {
        lappend link_q {*}[get_pins -quiet -of_objects $net -filter {direction==output}]
    }
    dict set endpoints data_link_cells $link_cells
    dict set endpoints data_link_q [require_count "DATA_LINK drivers reais Q/QN" $link_q 16]
    dict set endpoints receiver_storage_d [require_count "storage Receiver D" $bank_d 256]
    foreach label [lsort [dict keys $endpoints]] {
        set names {}
        foreach object [dict get $endpoints $label] { lappend names [get_full_name $object] }
        puts "PCID_CDC_ENDPOINTS $label count=[llength $names] names=$names"
    }
    return $endpoints
}

proc ::pcid_cdc::apply {} {
    variable endpoints
    foreach {name default_value} {
        PCID_CLK_A_PERIOD 20.0 PCID_CLK_B_PERIOD 30.0
        PCID_BUNDLED_MAX_DELAY 10.0 PCID_SETUP_UNCERTAINTY 0.10
        PCID_HOLD_UNCERTAINTY 0.05 PCID_CLOCK_TRANSITION 0.10
        PCID_INPUT_TRANSITION 0.10 PCID_OUTPUT_LOAD 0.01
        PCID_IO_A_MAX 4.0 PCID_IO_B_MAX 6.0 PCID_IO_MIN 0.50
    } {
        if {![info exists ::$name]} { set ::$name $default_value }
    }
    if {$::PCID_BUNDLED_MAX_DELAY <= 0.0 ||
        $::PCID_BUNDLED_MAX_DELAY >= $::PCID_CLK_A_PERIOD + 3.0*$::PCID_CLK_B_PERIOD} {
        error "CDC: max_delay do barramento precisa ser positivo e menor que TA+3TB"
    }
    # Unidades de tempo/capacitancia sao as carregadas pela Liberty. O wrapper
    # adota ns; a carga usa a unidade de capacitancia confirmada de cada plataforma.
    create_clock -name CLK_A -period $::PCID_CLK_A_PERIOD [get_ports CLK_A]
    create_clock -name CLK_B -period $::PCID_CLK_B_PERIOD [get_ports CLK_B]
    require_count "dois clocks independentes" [get_clocks {CLK_A CLK_B}] 2
    set_clock_uncertainty -setup $::PCID_SETUP_UNCERTAINTY [get_clocks {CLK_A CLK_B}]
    set_clock_uncertainty -hold $::PCID_HOLD_UNCERTAINTY [get_clocks {CLK_A CLK_B}]
    set_clock_transition $::PCID_CLOCK_TRANSITION [get_clocks {CLK_A CLK_B}]
    set input_a [get_ports {DATA_IN* IN_VALID}]
    set input_b [get_ports OUT_READY]
    set output_a [get_ports IN_READY]
    set output_b [get_ports {DATA_OUT* OUT_VALID RX_DONE OUT_DONE}]
    set_input_delay -clock CLK_A -max $::PCID_IO_A_MAX $input_a
    set_input_delay -clock CLK_A -min $::PCID_IO_MIN $input_a
    set_input_delay -clock CLK_B -max $::PCID_IO_B_MAX $input_b
    set_input_delay -clock CLK_B -min $::PCID_IO_MIN $input_b
    set_output_delay -clock CLK_A -max $::PCID_IO_A_MAX $output_a
    set_output_delay -clock CLK_A -min $::PCID_IO_MIN $output_a
    set_output_delay -clock CLK_B -max $::PCID_IO_B_MAX $output_b
    set_output_delay -clock CLK_B -min $::PCID_IO_MIN $output_b
    set_input_transition $::PCID_INPUT_TRANSITION [get_ports {DATA_IN* IN_VALID OUT_READY RESET}]
    set_load $::PCID_OUTPUT_LOAD [get_ports {IN_READY DATA_OUT* OUT_VALID RX_DONE OUT_DONE}]
    discover
    # Somente as DUAS entradas D assincronas dos primeiros estagios de controle.
    set_false_path -to [dict get $endpoints req_ff1_d]
    set_false_path -to [dict get $endpoints ack_ff1_d]
    # RESET e assincrono e nao pertence a nenhum dominio. O atraso de entrada e
    # declarado so para o check_setup nao acusar porta sem set_input_delay; nao
    # tem efeito de temporizacao, pois todos os caminhos de RESET estao no
    # set_false_path abaixo.
    set_input_delay -clock CLK_A 0.0 [get_ports RESET]
    # Ambos FF de reset recebem RESET cru no pino assincrono. Esta excecao e
    # distinta dos controles REQ/ACK e lista somente quatro pinos exatos.
    # Nao corta FF2 de reset -> resets funcionais: recovery/removal ficam ativos.
    set_false_path -from [get_ports RESET] -to [dict get $endpoints raw_reset_pins]
    # Instancias sequenciais sao startpoints legais do OpenSTA: o orcamento
    # inclui CK->Q/QN mais a rota ate D. Evita STA-1554 de Q como startpoint
    # interno, sem esconder avisos ou afrouxar o limite de10ns.
    # O dado e estavel pelo protocolo antes/depois da captura. 10ns e um limite
    # conservador de implementacao, nao os110ns ideais nem prova de MTBF.
    set_max_delay $::PCID_BUNDLED_MAX_DELAY -ignore_clock_latency \
        -from [dict get $endpoints data_link_cells] -to [dict get $endpoints receiver_storage_d]
    # Sem relacao de fase entre clocks: evitar hold baseado em fase periodica
    # ficticia; a retencao pos-captura vem do handshake e sera discutida no STA.
    set_min_delay 0.0 -ignore_clock_latency \
        -from [dict get $endpoints data_link_cells] -to [dict get $endpoints receiver_storage_d]
    puts "PCID_CDC_CONSTRAINTS clocks=$::PCID_CLK_A_PERIOD/$::PCID_CLK_B_PERIOD bundled_max=$::PCID_BUNDLED_MAX_DELAY"
}

if {![info exists ::PCID_CDC_DEFINE_ONLY] || !$::PCID_CDC_DEFINE_ONLY} {
    ::pcid_cdc::apply
}
