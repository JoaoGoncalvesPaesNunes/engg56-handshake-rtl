###############################################################################
# Created by write_sdc
###############################################################################
current_design handshake_top
###############################################################################
# Timing Constraints
###############################################################################
create_clock -name CLK_A -period 20.0000 [get_ports {CLK_A}]
set_clock_transition 0.1000 [get_clocks {CLK_A}]
set_clock_uncertainty -setup 0.1000 CLK_A
set_clock_uncertainty -hold 0.0500 CLK_A
set_propagated_clock [get_clocks {CLK_A}]
create_clock -name CLK_B -period 30.0000 [get_ports {CLK_B}]
set_clock_transition 0.1000 [get_clocks {CLK_B}]
set_clock_uncertainty -setup 0.1000 CLK_B
set_clock_uncertainty -hold 0.0500 CLK_B
set_propagated_clock [get_clocks {CLK_B}]
set_input_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {DATA_IN[0]}]
set_input_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {DATA_IN[0]}]
set_input_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {DATA_IN[10]}]
set_input_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {DATA_IN[10]}]
set_input_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {DATA_IN[11]}]
set_input_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {DATA_IN[11]}]
set_input_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {DATA_IN[12]}]
set_input_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {DATA_IN[12]}]
set_input_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {DATA_IN[13]}]
set_input_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {DATA_IN[13]}]
set_input_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {DATA_IN[14]}]
set_input_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {DATA_IN[14]}]
set_input_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {DATA_IN[15]}]
set_input_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {DATA_IN[15]}]
set_input_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {DATA_IN[1]}]
set_input_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {DATA_IN[1]}]
set_input_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {DATA_IN[2]}]
set_input_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {DATA_IN[2]}]
set_input_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {DATA_IN[3]}]
set_input_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {DATA_IN[3]}]
set_input_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {DATA_IN[4]}]
set_input_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {DATA_IN[4]}]
set_input_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {DATA_IN[5]}]
set_input_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {DATA_IN[5]}]
set_input_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {DATA_IN[6]}]
set_input_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {DATA_IN[6]}]
set_input_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {DATA_IN[7]}]
set_input_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {DATA_IN[7]}]
set_input_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {DATA_IN[8]}]
set_input_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {DATA_IN[8]}]
set_input_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {DATA_IN[9]}]
set_input_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {DATA_IN[9]}]
set_input_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {IN_VALID}]
set_input_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {IN_VALID}]
set_input_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {OUT_READY}]
set_input_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {OUT_READY}]
set_input_delay 0.0000 -clock [get_clocks {CLK_A}] -add_delay [get_ports {RESET}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {DATA_OUT[0]}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {DATA_OUT[0]}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {DATA_OUT[10]}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {DATA_OUT[10]}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {DATA_OUT[11]}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {DATA_OUT[11]}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {DATA_OUT[12]}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {DATA_OUT[12]}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {DATA_OUT[13]}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {DATA_OUT[13]}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {DATA_OUT[14]}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {DATA_OUT[14]}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {DATA_OUT[15]}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {DATA_OUT[15]}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {DATA_OUT[1]}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {DATA_OUT[1]}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {DATA_OUT[2]}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {DATA_OUT[2]}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {DATA_OUT[3]}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {DATA_OUT[3]}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {DATA_OUT[4]}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {DATA_OUT[4]}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {DATA_OUT[5]}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {DATA_OUT[5]}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {DATA_OUT[6]}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {DATA_OUT[6]}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {DATA_OUT[7]}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {DATA_OUT[7]}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {DATA_OUT[8]}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {DATA_OUT[8]}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {DATA_OUT[9]}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {DATA_OUT[9]}]
set_output_delay 0.5000 -clock [get_clocks {CLK_A}] -min -add_delay [get_ports {IN_READY}]
set_output_delay 4.0000 -clock [get_clocks {CLK_A}] -max -add_delay [get_ports {IN_READY}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {OUT_DONE}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {OUT_DONE}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {OUT_VALID}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {OUT_VALID}]
set_output_delay 0.5000 -clock [get_clocks {CLK_B}] -min -add_delay [get_ports {RX_DONE}]
set_output_delay 6.0000 -clock [get_clocks {CLK_B}] -max -add_delay [get_ports {RX_DONE}]
set_min_delay -ignore_clock_latency\
    -from [list [get_cells {u_sender.DATA_LINK[0]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[10]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[11]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[12]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[13]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[14]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[15]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[1]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[2]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[3]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[4]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[5]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[6]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[7]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[8]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[9]$_DFFE_PP0P_}]]\
    -to [list [get_pins {u_receiver.storage[0][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][9]$_DFFE_PP_/D}]] 0.0000
set_max_delay -ignore_clock_latency\
    -from [list [get_cells {u_sender.DATA_LINK[0]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[10]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[11]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[12]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[13]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[14]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[15]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[1]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[2]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[3]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[4]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[5]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[6]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[7]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[8]$_DFFE_PP0P_}]\
           [get_cells {u_sender.DATA_LINK[9]$_DFFE_PP0P_}]]\
    -to [list [get_pins {u_receiver.storage[0][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[0][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[10][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[11][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[12][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[13][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[14][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[15][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[1][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[2][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[3][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[4][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[5][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[6][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[7][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[8][9]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][0]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][10]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][11]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][12]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][13]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][14]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][15]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][1]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][2]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][3]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][4]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][5]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][6]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][7]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][8]$_DFFE_PP_/D}]\
           [get_pins {u_receiver.storage[9][9]$_DFFE_PP_/D}]] 10.0000
set_false_path\
    -from [get_ports {RESET}]\
    -to [list [get_pins {u_reset_a.reset_ff1$_DFF_PP1_/SN}]\
           [get_pins {u_reset_a.reset_ff2$_DFF_PP1_/SN}]\
           [get_pins {u_reset_b.reset_ff1$_DFF_PP1_/SN}]\
           [get_pins {u_reset_b.reset_ff2$_DFF_PP1_/SN}]]
set_false_path\
    -to [list [get_pins {u_ack_sync.sync_ff1$_DFF_PP0_/D}]\
           [get_pins {u_req_sync.sync_ff1$_DFF_PP0_/D}]]
###############################################################################
# Environment
###############################################################################
set_load -pin_load 10.0000 [get_ports {IN_READY}]
set_load -pin_load 10.0000 [get_ports {OUT_DONE}]
set_load -pin_load 10.0000 [get_ports {OUT_VALID}]
set_load -pin_load 10.0000 [get_ports {RX_DONE}]
set_load -pin_load 10.0000 [get_ports {DATA_OUT[15]}]
set_load -pin_load 10.0000 [get_ports {DATA_OUT[14]}]
set_load -pin_load 10.0000 [get_ports {DATA_OUT[13]}]
set_load -pin_load 10.0000 [get_ports {DATA_OUT[12]}]
set_load -pin_load 10.0000 [get_ports {DATA_OUT[11]}]
set_load -pin_load 10.0000 [get_ports {DATA_OUT[10]}]
set_load -pin_load 10.0000 [get_ports {DATA_OUT[9]}]
set_load -pin_load 10.0000 [get_ports {DATA_OUT[8]}]
set_load -pin_load 10.0000 [get_ports {DATA_OUT[7]}]
set_load -pin_load 10.0000 [get_ports {DATA_OUT[6]}]
set_load -pin_load 10.0000 [get_ports {DATA_OUT[5]}]
set_load -pin_load 10.0000 [get_ports {DATA_OUT[4]}]
set_load -pin_load 10.0000 [get_ports {DATA_OUT[3]}]
set_load -pin_load 10.0000 [get_ports {DATA_OUT[2]}]
set_load -pin_load 10.0000 [get_ports {DATA_OUT[1]}]
set_load -pin_load 10.0000 [get_ports {DATA_OUT[0]}]
set_input_transition 0.1000 [get_ports {IN_VALID}]
set_input_transition 0.1000 [get_ports {OUT_READY}]
set_input_transition 0.1000 [get_ports {RESET}]
set_input_transition 0.1000 [get_ports {DATA_IN[15]}]
set_input_transition 0.1000 [get_ports {DATA_IN[14]}]
set_input_transition 0.1000 [get_ports {DATA_IN[13]}]
set_input_transition 0.1000 [get_ports {DATA_IN[12]}]
set_input_transition 0.1000 [get_ports {DATA_IN[11]}]
set_input_transition 0.1000 [get_ports {DATA_IN[10]}]
set_input_transition 0.1000 [get_ports {DATA_IN[9]}]
set_input_transition 0.1000 [get_ports {DATA_IN[8]}]
set_input_transition 0.1000 [get_ports {DATA_IN[7]}]
set_input_transition 0.1000 [get_ports {DATA_IN[6]}]
set_input_transition 0.1000 [get_ports {DATA_IN[5]}]
set_input_transition 0.1000 [get_ports {DATA_IN[4]}]
set_input_transition 0.1000 [get_ports {DATA_IN[3]}]
set_input_transition 0.1000 [get_ports {DATA_IN[2]}]
set_input_transition 0.1000 [get_ports {DATA_IN[1]}]
set_input_transition 0.1000 [get_ports {DATA_IN[0]}]
###############################################################################
# Design Rules
###############################################################################
