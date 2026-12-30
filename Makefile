LIBRARY := $(wildcard src/library/parts/*.py src/library/blocks/*.py src/library/boards/*.py)
FREEROUTING ?= ./third_party/freerouting-2.6.0-linux-x64/bin/freerouting

TRX_BOARDS := usb5v pd9v fpga
RX_BOARDS  := if_fdm_3 digital_3
BOARDS     := $(TRX_BOARDS) $(RX_BOARDS)

.PHONY: all links kicad10-audit resolve-bom verify-bom spice-verify $(BOARDS) clean code-audit design-audit rtl-sim rtl-synth
.SECONDARY:

all: $(BOARDS)

generated_usb5v/%     usb5v:     DESIGN := src/trx_v4_usb5v/board.py
generated_pd9v/%      pd9v:      DESIGN := src/trx_v4_pd9v/board.py
generated_fpga/%      fpga:      DESIGN := src/trx_v4_fpga/board.py
generated_if_fdm_3/%  if_fdm_3:  DESIGN := src/rx_node_if_fdm_3/board.py
generated_digital_3/% digital_3: DESIGN := src/rx_node_digital_3/board.py

generated_usb5v/% generated_pd9v/% generated_fpga/% $(TRX_BOARDS): STEM := TRX_V4
generated_if_fdm_3/% if_fdm_3:                                     STEM := RX_NODE_IF_FDM
generated_digital_3/% digital_3:                                   STEM := RX_NODE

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

RTL_SRC := $(wildcard rtl/dsp/*.v rtl/mem/*.v rtl/ofdm/*.v rtl/io/*.v rtl/fec/*.v rtl/top/*.v)
RTL_TB  := $(wildcard rtl/tb/*.v)
RTL_TOPS := $(basename $(notdir $(RTL_TB)))

rtl-sim: generated/rtl_sim.log

generated/rtl_sim.log: $(RTL_SRC) $(RTL_TB) Makefile
	mkdir -p generated
	for tb in $(RTL_TOPS); do iverilog -g2005 -s $$tb -o generated/$$tb.vvp $(RTL_SRC) $(RTL_TB) || exit 1; done
	for tb in $(RTL_TOPS); do vvp generated/$$tb.vvp > generated/$$tb.log & done; wait
	cat $(RTL_TOPS:%=generated/%.log) | tee $@
	! grep -Fq 'FAIL' $@
	test $$(grep -l 'PASS' $(RTL_TOPS:%=generated/%.log) | wc -l) -eq $(words $(RTL_TOPS))

rtl-synth: rtl_synth_stats.jsonl

rtl_synth_stats.jsonl: $(RTL_SRC) tools/synth_qrp_rtl.py Makefile
	uv run python3 tools/synth_qrp_rtl.py

clean:
	rm -rf generated $(foreach b,$(BOARDS),generated_$(b))
