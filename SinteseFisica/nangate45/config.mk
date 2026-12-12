# Configuração do handshake para o ORFS instalado, Nangate45.
# DESIGN_CONFIG é passado pelo wrapper; não depende da ordem posterior dos includes.
PCID_CONFIG_DIR := $(patsubst %/,%,$(dir $(abspath $(DESIGN_CONFIG))))
PCID_PROJECT_DIR := $(abspath $(PCID_CONFIG_DIR)/../..)

export PLATFORM = nangate45
export DESIGN_NAME = handshake_top
export VERILOG_FILES = $(addprefix $(PCID_PROJECT_DIR)/SystemVerilog/,reset_sync.sv cdc_sync.sv sender.sv receiver.sv handshake_top.sv)
export SDC_FILE = $(PCID_CONFIG_DIR)/handshake_top.sdc
export IO_CONSTRAINTS = $(PCID_CONFIG_DIR)/io_constraints.tcl

# Dimensionamento inicial pela área efetivamente sintetizada, sem reutilizar
# die/core do contador. A geometria final ajustada deve ser lida dos relatórios.
export CORE_UTILIZATION ?= 30
export CORE_MARGIN ?= 10
export ASPECT_RATIO ?= 1
export PLACE_DENSITY ?= 0.45

# LEF/Liberty/GDS, PDN, tapcells, RC e camadas de pinos vêm da plataforma ORFS.
# O hook opcional só é registrado quando existir; nunca aponta arquivo ausente.
ifneq ($(wildcard $(PCID_PROJECT_DIR)/SinteseFisica/comum/post_final.tcl),)
export POST_FINAL_REPORT_TCL = $(PCID_PROJECT_DIR)/SinteseFisica/comum/post_final.tcl
endif

# Resolve o helper mesmo quando o ORFS copia o SDC para results/.
export PCID_CDC_COMMON = $(PCID_PROJECT_DIR)/SinteseFisica/comum/restricoes_cdc.tcl
