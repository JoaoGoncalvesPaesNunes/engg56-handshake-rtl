# ORFS: executado apos a extracao e leitura de parasitas finais.
# auditar_cdc_sta recarrega apenas as definicoes e redescobre endpoints;
# nao redefine clocks nem altera as excecoes do SDC canonico existente.
source [file join [file dirname [info script]] auditar_cdc_sta.tcl]
