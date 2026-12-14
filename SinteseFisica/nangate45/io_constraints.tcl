# Interfaces A na borda inferior; interfaces B na direita; reset na esquerda.
# A seleção por nomes mantém cada domínio agrupado, incluindo seus sinais de saída.
# As camadas de metal continuam definidas pela plataforma Nangate45 do ORFS.
set_io_pin_constraint \
    -pin_names {CLK_A DATA_IN* IN_VALID IN_READY} \
    -region bottom:*

set_io_pin_constraint \
    -pin_names {CLK_B DATA_OUT* OUT_READY OUT_VALID RX_DONE OUT_DONE} \
    -region right:*

set_io_pin_constraint \
    -pin_names {RESET} \
    -region left:*
