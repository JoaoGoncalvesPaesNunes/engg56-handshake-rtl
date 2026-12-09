# Nangate45: clocks nominais e hipoteses explicitas de interface.
# Unidade confirmada no ORFS Nangate45: tempo1ns, capacitancia1fF.
# A carga de10.0 representa a hipotese externa de10fF por saida.
set ::PCID_CLK_A_PERIOD 20.0
set ::PCID_CLK_B_PERIOD 30.0
set ::PCID_BUNDLED_MAX_DELAY 10.0
set ::PCID_SETUP_UNCERTAINTY 0.10
set ::PCID_HOLD_UNCERTAINTY 0.05
set ::PCID_CLOCK_TRANSITION 0.10
set ::PCID_INPUT_TRANSITION 0.10
set ::PCID_OUTPUT_LOAD 10.0
# Orcamento I/O: 20% do periodo maximo e0,50ns minimo; escolhas academicas,
# nao especificacoes eletricas externas fornecidas pelo professor.
set ::PCID_IO_A_MAX 4.0
set ::PCID_IO_B_MAX 6.0
set ::PCID_IO_MIN 0.50
# ORFS copia este SDC para results/1_2_yosys.sdc antes de source/read_sdc.
# Por isso, a origem nao pode depender somente de info script nessa copia.
set pcid_common_candidates {}
if {[info exists ::env(PCID_CDC_COMMON)]} {
    lappend pcid_common_candidates $::env(PCID_CDC_COMMON)
}
if {[info exists ::env(PCID_PROJECT_DIR)]} {
    lappend pcid_common_candidates [file join $::env(PCID_PROJECT_DIR) SinteseFisica comum restricoes_cdc.tcl]
}
foreach variable {SDC_FILE DESIGN_CONFIG} {
    if {[info exists ::env($variable)]} {
        lappend pcid_common_candidates [file join [file dirname $::env($variable)] .. comum restricoes_cdc.tcl]
    }
}
lappend pcid_common_candidates [file join [file dirname [info script]] .. comum restricoes_cdc.tcl]
set pcid_common_found 0
foreach candidate $pcid_common_candidates {
    if {[file isfile $candidate]} {
        source $candidate
        set pcid_common_found 1
        break
    }
}
if {!$pcid_common_found} {
    error "CDC: restricoes_cdc.tcl nao encontrado; exporte PCID_CDC_COMMON no config.mk"
}
