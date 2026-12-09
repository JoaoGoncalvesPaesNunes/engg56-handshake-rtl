# Hook apos leitura da base/SDC/SPEF finais. Nao recria clocks nem excecoes.
if {[llength [info commands ::pcid_cdc::discover]] == 0} {
    set ::PCID_CDC_DEFINE_ONLY 1
    source [file join [file dirname [info script]] restricoes_cdc.tcl]
    unset ::PCID_CDC_DEFINE_ONLY
}
puts "PCID_CDC_FINAL_AUDIT_READ_ONLY no_clock_or_exception_redefinition=1"
set pcid_endpoints [::pcid_cdc::discover]
if {![info exists ::env(REPORTS_DIR)]} { error "CDC: REPORTS_DIR nao definido no hook final" }
set pcid_report_dir $::env(REPORTS_DIR)
file mkdir $pcid_report_dir

proc ::pcid_cdc::json_string {value} {
    return "\"[string map [list \\ \\\\ \" \\\" \n \\n \r \\r \t \\t] $value]\""
}
proc ::pcid_cdc::json_names {objects} {
    set names {}
    foreach object $objects { lappend names [json_string [get_full_name $object]] }
    return "\[[join $names ,]\]"
}
set pcid_json [open [file join $pcid_report_dir cdc_endpoints.json] w]
puts $pcid_json "\{"
set pcid_fields {}
foreach label [lsort [dict keys $pcid_endpoints]] {
    lappend pcid_fields "  [::pcid_cdc::json_string $label]: [::pcid_cdc::json_names [dict get $pcid_endpoints $label]]"
}
puts $pcid_json [join $pcid_fields ",\n"]
puts $pcid_json "\}"
close $pcid_json

# Relatorios completos por grupo permitem ao coletor calcular WS/WNS/TNS por
# endpoint sem copiar indevidamente o TNS global para cada dominio.
foreach clock {CLK_A CLK_B} {
    if {[llength [get_clocks -quiet $clock]] != 1} { error "CDC: clock $clock ausente no finish" }
    foreach delay {max min} {
        report_checks -path_group $clock -path_delay $delay -group_path_count 100000 \
            -endpoint_path_count 1 -format json -digits 9 > [file join $pcid_report_dir "timing_${clock}_${delay}.json"]
        report_checks -path_group $clock -path_delay $delay -group_path_count 20 \
            -endpoint_path_count 1 -format full_clock_expanded -digits 6 \
            > [file join $pcid_report_dir "timing_${clock}_${delay}.rpt"]
    }
}
report_checks -from [dict get $pcid_endpoints data_link_cells] \
    -to [dict get $pcid_endpoints receiver_storage_d] -path_delay max \
    -group_path_count 256 -endpoint_path_count 1 -format full_clock_expanded -digits 6 \
    > [file join $pcid_report_dir cdc_bundled_max.rpt]
report_checks -from [dict get $pcid_endpoints data_link_cells] \
    -to [dict get $pcid_endpoints receiver_storage_d] -path_delay min \
    -group_path_count 256 -endpoint_path_count 1 -format full_clock_expanded -digits 6 \
    > [file join $pcid_report_dir cdc_bundled_min.rpt]
# Grupo asynchronous preserva as verificacoes dos resets locais gerados porFF2.
report_checks -path_group asynchronous -path_delay min_max -group_path_count 100000 \
    -endpoint_path_count 1 -format json -digits 9 > [file join $pcid_report_dir cdc_recovery_removal.json]
report_checks -path_group asynchronous -path_delay min_max -group_path_count 40 \
    -endpoint_path_count 1 -format full_clock_expanded -digits 6 \
    > [file join $pcid_report_dir cdc_recovery_removal.rpt]
foreach {label from_key to_key} {
    req req_ff1_q req_ff2_d ack ack_ff1_q ack_ff2_d
    reset_a reset_a_ff1_q reset_a_ff2_d reset_b reset_b_ff1_q reset_b_ff2_d
} {
    report_checks -from [dict get $pcid_endpoints $from_key] \
        -to [dict get $pcid_endpoints $to_key] -path_delay min_max -group_path_count 8 \
        -format full_clock_expanded -digits 6 > [file join $pcid_report_dir "cdc_${label}_ff1_ff2.rpt"]
}
puts "PCID_CDC_FINAL_AUDIT_ENDPOINTS_OK report_dir=$pcid_report_dir"
