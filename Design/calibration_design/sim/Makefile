# ============================================================
# Global Make settings
# ============================================================
MAKEFLAGS += --no-print-directory

# ============================================================
# Project paths (relative to sim/)
# ============================================================
SV_DIR  := ../sv
RTL_DIR := ../rtl
LIB_DIR := ../lib

# UVM installation
UVM_DIR := /cadtools/questasim/verilog_src/uvm-1.1d/src

# Top-level module
TOP := tb_top

# ============================================================
# User-configurable variables
# ============================================================

# UVM verbosity
verb ?= UVM_HIGH

# Test name (override: make uvm_runc t=my_test)
t ?= clbr_base_test
seed ?= random

# Coverage base name
cvg := $(t)

# Timestamp for regression runs
TS := $(shell date +%Y%m%d_%H%M%S)

# ============================================================
# Meta targets
# ============================================================

allc: clean init uvm_compile uvm_runc
all:  clean init uvm_compile uvm_run

# ============================================================
# Cleanup
# ============================================================

clean:
	@echo ""
	@echo "CLEANING..."
	@rm -rf work transcript vsim.wlf *.log *.ucdb

# ============================================================
# Library initialization
# ============================================================

init:
	@echo "INITIALIZING..."
	@vlib work

# ============================================================
# ======================= UVM FLOW ===========================
# ============================================================

# ------------------------------------------------------------
# Compile RTL + UVM testbench
# ------------------------------------------------------------
uvm_compile:
	@echo "COMPILING (test = $(t))..."
	@echo "                                "
	@vlog -sv \
		+incdir+$(UVM_DIR) \
		+incdir+$(RTL_DIR) \
		+incdir+$(SV_DIR) \
		+cover \
		$(SV_DIR)/tb_top.sv


# ------------------------------------------------------------
# Run UVM test WITH coverage
# ------------------------------------------------------------
uvm_runc:
	@$(MAKE) clean init uvm_compile
	@echo "RUNNING..."
	@vsim -lic_noqueue -c \
		-l $(t).log \
		-coverage -sv_seed $(seed) \
		-do "coverage save -onexit $(t).ucdb; run -all; exit" \
		+UVM_TESTNAME=$(t) \
		+UVM_VERBOSITY=$(verb) \
		-voptargs="+acc" \
		$(TOP)
	@echo "Coverage saved to $(t).ucdb"
	@echo "                                "

# ------------------------------------------------------------
# Run UVM test WITHOUT coverage
# ------------------------------------------------------------
uvm_run:
	@echo "RUNNING  (no coverage): $(t) ..."
	@$(MAKE) init uvm_runc
	@$(MAKE) waves

# ------------------------------------------------------------
# Regression-style UVM run (timestamped)
# ------------------------------------------------------------
uvm_regr:
	@echo "                                "
	@echo "RUNNING REGRESSION: $(t) @ $(TS) ..."
	@echo "                                "
	@$(MAKE) init uvm_compile
	@vsim -lic_noqueue -c \
		-l $(t)_$(TS).log \
		-coverage -sv_seed $(seed) \
		-do "coverage save -onexit $(t)_$(TS).ucdb; run -all; exit" \
		+UVM_TESTNAME=$(t) \
		+UVM_VERBOSITY=$(verb) \
		-voptargs="+acc" \
		$(TOP)

# ============================================================
# ===================== PLAIN SV FLOW ========================
# ============================================================

sv_compile:
	@echo "                                "
	@echo "🔧 Compiling plain SystemVerilog"
	@echo "                                "
	@vlog -sv \
		-l compile.log \
		-work work \
		+incdir+$(LIB_DIR) \
		+incdir+$(SV_DIR) \
		$(SV_DIR)/xgemac_tb_top.sv

sv_runc:
	@echo "▶ Running plain SV WITH coverage"
	@$(MAKE) clean init sv_compile
	@vsim -lic_noqueue -c \
		-l $(t).log \
		-do "coverage save -onexit vsim.ucdb; run 1ms; exit" \
		+UVM_VERBOSITY=$(verb) \
		-voptargs="+acc" \
		$(TOP)

sv_run:
	@echo "▶ Running plain SV (no coverage)"
	@$(MAKE) clean init sv_compile
	@vsim -c \
		-do wave.do \
		-l $(t).log \
		+UVM_VERBOSITY=$(verb) \
		-voptargs="+acc" \
		$(TOP)

# ============================================================
# Coverage reports
# ============================================================

cov_txt:
	@echo "📄 Generating text coverage report"
	@vsim -cvgperinstance -viewcov $(cvg).ucdb \
		-do "coverage report -file report.txt -byfile -detail"

cov_html:
	@echo "🌐 Generating HTML coverage report"
	@vcover report -details -html $(cvg).ucdb

# ============================================================
# Help
# ============================================================

help:
	@echo ""
	@echo "UVM Targets:"
	@echo "  make uvm_compile"
	@echo "  make uvm_run        t=<test>"
	@echo "  make uvm_runc       t=<test>"
	@echo "  make uvm_regr       t=<test>"
	@echo ""
	@echo "Overrides:"
	@echo "  t=<test_name>   verb=UVM_HIGH"
	@echo ""
	
# Run simulation without coverage
waves:
	vsim -lic_noqueue -l $(t).log \
		-do run.do \
		+UVM_VERBOSITY=$(verb) \
		+UVM_TESTNAME=$(t) \
		-voptargs="+acc" tb_top
