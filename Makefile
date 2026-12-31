LIBRARY := $(wildcard src/library/parts/*.py src/library/blocks/*.py src/library/boards/*.py)
FREEROUTING ?= ./third_party/freerouting-2.6.0-linux-x64/bin/freerouting

TRX_BOARDS := usb5v pd9v fpga
RX_BOARDS  := if_fdm_3 digital_3 if_fdm_4 digital_4 robust_3
BOARDS     := $(TRX_BOARDS) $(RX_BOARDS)

.PHONY: all links kicad10-audit resolve-bom verify-bom spice-verify $(BOARDS) clean code-audit design-audit rtl-sim rtl-sim-slow rtl-synth rtl-bitstream rtl-pins
.SECONDARY:
.DELETE_ON_ERROR:

all: $(BOARDS)

generated_usb5v/%     usb5v:     DESIGN := src/trx_v4_usb5v/board.py
generated_pd9v/%      pd9v:      DESIGN := src/trx_v4_pd9v/board.py
generated_fpga/%      fpga:      DESIGN := src/trx_v4_fpga/board.py
generated_if_fdm_3/%  if_fdm_3:  DESIGN := src/rx_node_if_fdm_3/board.py
generated_digital_3/% digital_3: DESIGN := src/rx_node_digital_3/board.py
generated_if_fdm_4/%  if_fdm_4:  DESIGN := src/rx_node_if_fdm_4/board.py
generated_digital_4/% digital_4: DESIGN := src/rx_node_digital_4/board.py
generated_robust_3/%  robust_3:  DESIGN := src/rx_robust_3/board.py

generated_usb5v/% generated_pd9v/% generated_fpga/% $(TRX_BOARDS): STEM := TRX_V4
generated_if_fdm_3/% generated_if_fdm_4/% if_fdm_3 if_fdm_4:       STEM := RX_NODE_IF_FDM
generated_digital_3/% generated_digital_4/% generated_robust_3/% digital_3 digital_4 robust_3: STEM := RX_NODE

$(TRX_BOARDS): %: generated_%/$(STEM).svg generated_%/placed_renders/top.png generated_%/placed_renders/bottom.png generated_%/renders/top.png generated_%/renders/bottom.png generated_%/UPLOAD/$(STEM)_gerbers.zip generated_%/UPLOAD/BOM.csv generated_%/UPLOAD/CPL.csv generated_%/UPLOAD/HOWTO.md generated_%/svg_layers/F_Cu.svg generated_%/svg_layers/In1_Cu.svg generated_%/svg_layers/In2_Cu.svg generated_%/svg_layers/B_Cu.svg
$(RX_BOARDS):  %: generated_%/$(STEM).svg generated_%/placed_renders/top.png generated_%/placed_renders/bottom.png generated_%/renders/top.png generated_%/renders/bottom.png generated_%/UPLOAD/$(STEM)_gerbers.zip generated_%/UPLOAD/BOM.csv generated_%/UPLOAD/CPL.csv generated_%/UPLOAD/HOWTO.md generated_%/svg_layers/F_Cu.svg generated_%/svg_layers/B_Cu.svg

links:
	uv run python3 tools/link_library.py

code-audit: generated/code_audit.md

generated/code_audit.md: tools/*.py Makefile
	mkdir -p generated
	uv run python3 tools/code_audit.py --out-md $@

design-audit:  $(foreach b,$(BOARDS),generated_$(b)/design_audit.md)
kicad10-audit: $(foreach b,$(BOARDS),generated_$(b)/kicad10_audit.md)
verify-bom:    $(foreach b,$(BOARDS),generated_$(b)/lcsc_bom_verification.md)
spice-verify:  $(foreach b,$(TRX_BOARDS),generated_$(b)/spice_report.md)

resolve-bom: third_party/jlcpcb-parts-database/db_build/jlcpcb-components.sqlite3 src/*/board.py tools/resolve_lcsc_parts.py Makefile
	uv run python3 tools/resolve_lcsc_parts.py | uv run python3 tools/apply_resolved_bom.py

generated_%/design_audit.md: src/*/board.py $(LIBRARY) tools/design_audit.py Makefile
	mkdir -p generated_$*
	uv run python3 tools/design_audit.py --design $(DESIGN) --out-md $@

generated_%/kicad10_audit.md: generated/code_audit.md generated_%/design_audit.md Makefile
	mkdir -p generated_$*
	cat generated/code_audit.md generated_$*/design_audit.md > $@

generated_%/lcsc_bom_verification.md: src/*/board.py $(LIBRARY) tools/verify_lcsc_bom.py Makefile
	mkdir -p generated_$*
	uv run python3 tools/verify_lcsc_bom.py --design $(DESIGN) --report $@

generated_%/$(STEM).kicad_sch generated_%/$(STEM).kicad_pro generated_%/$(STEM).kicad_dru: generated_%/kicad10_audit.md src/*/board.py $(LIBRARY) tools/generate_kicad_sch.py tools/generate_kicad_pcb.py Makefile
	mkdir -p generated_$*
	uv run python3 tools/generate_kicad_sch.py --design $(DESIGN) --out-dir generated_$*

generated_%/$(STEM).svg: generated_%/$(STEM).kicad_sch Makefile
	WXTRACE=KICAD_SEXPR,KICAD_SCH kicad-cli sch export svg -o generated_$* $<

generated_%/$(STEM).cir: generated_%/$(STEM).kicad_sch Makefile
	WXTRACE=KICAD_SEXPR,KICAD_SCH kicad-cli sch export netlist --format spice --output $@ $<

generated_%/spice_report.md: generated_%/$(STEM).cir tools/spice_verify.py Makefile
	uv run python3 tools/spice_verify.py --netlist $< > $@

generated_%/erc_report.rpt: generated_%/$(STEM).kicad_sch generated_%/$(STEM).kicad_pro Makefile
	WXTRACE=KICAD_SEXPR,KICAD_SCH kicad-cli sch erc --severity-all --exit-code-violations --output $@ $< 2>generated_$*/erc_stderr.log
	! grep -Eiq '(error|warning|parse|deprecated|invalid)' generated_$*/erc_stderr.log

generated_%/$(STEM)_staged.kicad_pcb: generated_%/kicad10_audit.md src/*/board.py $(LIBRARY) tools/generate_kicad_pcb.py tools/sexpr.py Makefile
	mkdir -p generated_$*
	uv run python3 tools/generate_kicad_pcb.py --design $(DESIGN) --out-board $@

generated_%/pinout_audit.md: generated_%/$(STEM)_staged.kicad_pcb generated_%/lcsc_bom_verification.md src/*/board.py $(LIBRARY) tools/audit_netlist.py tools/sexpr.py Makefile
	uv run python3 tools/audit_netlist.py --gen-dir generated_$* --design $(DESIGN) --board $<

generated_%/$(STEM)_placed.kicad_pcb: generated_%/$(STEM)_staged.kicad_pcb generated_%/pinout_audit.md src/*/board.py $(LIBRARY) tools/autoplace_pcbnew.py Makefile
	uv run python3 tools/autoplace_pcbnew.py --in-board $< --out-board $@ --design $(DESIGN)

generated_%/placed_renders/top.png: generated_%/$(STEM)_placed.kicad_pcb Makefile
	mkdir -p generated_$*/placed_renders
	kicad-cli pcb render --side top --quality basic --zoom 1.58 --width 2400 --height 1520 -o $@ $<

generated_%/placed_renders/bottom.png: generated_%/$(STEM)_placed.kicad_pcb Makefile
	mkdir -p generated_$*/placed_renders
	kicad-cli pcb render --side bottom --quality basic --zoom 1.58 --width 2400 --height 1520 -o $@ $<

generated_%/$(STEM).dsn: generated_%/$(STEM)_placed.kicad_pcb src/*/board.py $(LIBRARY) tools/autoroute_pcbnew.py tools/sexpr.py Makefile
	uv run python3 tools/autoroute_pcbnew.py dsn --in-board $< --out-dsn $@ --design $(DESIGN)

generated_%/$(STEM).ses: generated_%/$(STEM).dsn Makefile
	rm -f $@
	$(FREEROUTING) -de $< -do $@ --gui.enabled=false --router.fanout.enabled=false --router.autorouter.max_passes=12 --router.optimizer.enabled=true --router.optimizer.max_passes=2
	test -s $@

generated_%/$(STEM).kicad_pcb: generated_%/$(STEM)_placed.kicad_pcb generated_%/$(STEM).ses generated_%/$(STEM).kicad_pro generated_%/$(STEM).kicad_dru tools/autoroute_pcbnew.py Makefile
	uv run python3 tools/autoroute_pcbnew.py import --in-board $< --in-ses generated_$*/$(STEM).ses --out-board $@ --design $(DESIGN)

generated_%/renders/top.png: generated_%/$(STEM).kicad_pcb Makefile
	mkdir -p generated_$*/renders
	kicad-cli pcb render --side top --quality basic --zoom 1.58 --width 2400 --height 1520 -o $@ $<

generated_%/renders/bottom.png: generated_%/$(STEM).kicad_pcb Makefile
	mkdir -p generated_$*/renders
	kicad-cli pcb render --side bottom --quality basic --zoom 1.58 --width 2400 --height 1520 -o $@ $<

generated_%/drc_report.rpt: generated_%/$(STEM).kicad_pcb generated_%/$(STEM).kicad_pro generated_%/$(STEM).kicad_dru Makefile
	kicad-cli pcb drc --severity-all --output $@ $< 2>generated_$*/drc_stderr.log
	! grep -Eiq '(error|parse|custom design rules|deprecated|invalid)' generated_$*/drc_stderr.log

generated_%/jlcpcb_out/$(STEM)-F_Cu.gtl: generated_%/$(STEM).kicad_pcb Makefile
	mkdir -p generated_$*/jlcpcb_out
	kicad-cli pcb export gerbers -o generated_$*/jlcpcb_out/ $<

generated_%/jlcpcb_out/$(STEM).drl: generated_%/$(STEM).kicad_pcb Makefile
	mkdir -p generated_$*/jlcpcb_out
	kicad-cli pcb export drill -o generated_$*/jlcpcb_out/ --format excellon --excellon-units mm --generate-map --map-format gerberx2 $<

generated_%/jlcpcb_out/CPL.csv: generated_%/$(STEM).kicad_pcb Makefile
	mkdir -p generated_$*/jlcpcb_out
	kicad-cli pcb export pos -o $@ --format csv --units mm --side both --use-drill-file-origin $<

generated_%/svg_layers/F_Cu.svg: generated_%/$(STEM).kicad_pcb Makefile
	mkdir -p generated_$*/svg_layers
	kicad-cli pcb export svg --mode-single --exclude-drawing-sheet -o $@ --layers "F.Cu,F.SilkS,B.SilkS,Edge.Cuts" $<

generated_%/svg_layers/In1_Cu.svg: generated_%/$(STEM).kicad_pcb Makefile
	mkdir -p generated_$*/svg_layers
	kicad-cli pcb export svg --mode-single --exclude-drawing-sheet -o $@ --layers "In1.Cu,F.SilkS,B.SilkS,Edge.Cuts" $<

generated_%/svg_layers/In2_Cu.svg: generated_%/$(STEM).kicad_pcb Makefile
	mkdir -p generated_$*/svg_layers
	kicad-cli pcb export svg --mode-single --exclude-drawing-sheet -o $@ --layers "In2.Cu,F.SilkS,B.SilkS,Edge.Cuts" $<

generated_%/svg_layers/B_Cu.svg: generated_%/$(STEM).kicad_pcb Makefile
	mkdir -p generated_$*/svg_layers
	kicad-cli pcb export svg --mode-single --exclude-drawing-sheet --mirror -o $@ --layers "B.Cu,F.SilkS,B.SilkS,Edge.Cuts" $<

generated_%/jlcpcb_package_check.md: generated_%/erc_report.rpt generated_%/drc_report.rpt generated_%/jlcpcb_out/$(STEM)-F_Cu.gtl generated_%/jlcpcb_out/$(STEM).drl generated_%/jlcpcb_out/CPL.csv src/*/board.py $(LIBRARY) tools/check_jlcpcb_package.py tools/sexpr.py Makefile
	uv run python3 tools/check_jlcpcb_package.py --gen-dir generated_$* --design $(DESIGN) > $@

generated_%/UPLOAD/BOM.csv: generated_%/jlcpcb_package_check.md src/*/board.py $(LIBRARY) Makefile
	mkdir -p generated_$*/UPLOAD
	uv run python3 -c 'import sys; from pathlib import Path; sys.path.insert(0, "tools"); from ssot import export_bom_csv; export_bom_csv(Path(sys.argv[1]), Path(sys.argv[2]))' $(DESIGN) $@

generated_%/UPLOAD/CPL.csv: generated_%/jlcpcb_package_check.md generated_%/jlcpcb_out/CPL.csv Makefile
	mkdir -p generated_$*/UPLOAD
	cp generated_$*/jlcpcb_out/CPL.csv $@

generated_%/UPLOAD/HOWTO.md: generated_%/jlcpcb_package_check.md src/*/board.py $(LIBRARY) src/UPLOAD_HOWTO.md.tpl tools/generate_upload_howto.py Makefile
	uv run python3 tools/generate_upload_howto.py --gen-dir generated_$* --design $(DESIGN)

generated_%/UPLOAD/$(STEM)_gerbers.zip: generated_%/jlcpcb_package_check.md generated_%/jlcpcb_out/$(STEM)-F_Cu.gtl generated_%/jlcpcb_out/$(STEM).drl tools/pack_gerbers.py Makefile
	uv run python3 tools/pack_gerbers.py --out-zip $@ --jlcpcb-dir generated_$*/jlcpcb_out

RTL_LAYERS := arith mem io dsp fec rx core board
RTL_SRC    := $(foreach d,$(RTL_LAYERS),$(wildcard rtl/$(d)/*.v))
RTL_DATA   := $(wildcard rtl/rom/*)
RTL_TESTS  := $(basename $(notdir $(wildcard tests/test_rtl_*.py tests/test_*_core.py tests/test_boards.py)))
RTL_PINS   := $(sort rtl/board/trx_v4_fpga.pcf $(wildcard rtl/board/*.xdc))
RTL_BOARDS := digital_3 digital_4 if_fdm_3 if_fdm_4 fpga

rtl-sim:       $(RTL_TESTS:%=generated/%.log)
rtl-sim-slow:  $(RTL_TESTS:%=generated/%_slow.log)
rtl-synth:     generated/rtl_resources.md
rtl-bitstream: generated_fpga/fpga.bin
rtl-pins:      $(RTL_PINS)

TOP_digital_3 := rx_node_digital_top
TOP_digital_4 := rx_node_digital_top -set N_ANT 4
TOP_if_fdm_3  := rx_node_if_fdm_top
TOP_if_fdm_4  := rx_node_if_fdm_top -set N_ANT 4
TOP_fpga      := trx_v4_fpga_top
# DVB-T2 instead of DVB-T, not in rtl-synth: make generated/fpga_digital_3_t2_16k.stat
TOP_digital_3_t2_16k := rx_node_digital_top -set T2 1 -set LOG2_N 14
TOP_digital_3_t2_32k := rx_node_digital_top -set T2 1 -set LOG2_N 15
SYNTH_xc7     := synth_xilinx -family xc7 -flatten
SYNTH_fpga    := synth_ice40 -device u -dsp -spram

# pytest leaves with 5 if a file has no test of that kind
RTL_TEST = mkdir -p $(@D) && { uv run pytest -q -m "$(1)" $< > $@ || test $$? -eq 5; }

generated/%_slow.log: tests/%.py tests/rtl_bench.py tests/rtl_bus.py $(RTL_SRC) $(RTL_DATA) Makefile
	$(call RTL_TEST,slow)

generated/%.log: tests/%.py tests/rtl_bench.py tests/rtl_bus.py $(RTL_SRC) $(RTL_DATA) Makefile
	$(call RTL_TEST,not slow)

# other blocks: make generated/fpga_digital_3.stat PARAMS="-set HAS 185", see HAS in broadcast_core
generated_%/fpga.json generated/fpga_%.stat: $(RTL_SRC) $(RTL_DATA) Makefile
	mkdir -p generated generated_$*
	cd rtl/rom && yosys -Q -q -l $(CURDIR)/generated/fpga_$*.log -p "read_verilog $(RTL_SRC:rtl/%=../%); chparam $(wordlist 2,9,$(TOP_$*)) $(PARAMS) $(firstword $(TOP_$*)); $(or $(SYNTH_$*),$(SYNTH_xc7)) -top $(firstword $(TOP_$*)); write_json $(CURDIR)/generated_$*/fpga.json; tee -q -o $(CURDIR)/generated/fpga_$*.stat stat -json"

generated/rtl_resources.md: $(RTL_BOARDS:%=generated/fpga_%.stat) tools/rtl_resources.py Makefile
	mkdir -p $(@D)
	uv run python3 tools/rtl_resources.py $(filter %.stat,$^) > $@

generated_%/fpga.asc: generated_%/fpga.json rtl/board/trx_v4_fpga.pcf
	nextpnr-ice40 --up5k --package sg48 --json $< --pcf $(word 2,$^) --asc $@

generated_%/fpga.bin: generated_%/fpga.asc
	icepack $< $@

$(RTL_PINS) &: tools/gen_fpga_pins.py $(LIBRARY)
	uv run python3 $<

clean:
	rm -rf generated $(foreach b,$(BOARDS) fpga,generated_$(b))
