SRC := microscope/lip-vm2/src
OUT := $(abspath $(or $(PROVER_OUT),out))
RENDER := uv run --no-project --with mitsuba --with numpy --with pillow --with pyoidn

.PHONY: cad render render-hq check-sources

# Build the assembly, validate it, and export STEP and STL files.
cad:
	mkdir -p "$(OUT)"
	cd $(SRC) && xvfb-run -a flatpak run --command=python \
		--filesystem="$(CURDIR):ro" --filesystem="$(OUT)" \
		--env=FREECAD_USER_HOME=/tmp/prover_fc_build --env=PYTHONPATH=/app/freecad/lib \
		--env=PROVER_OUT="$(OUT)" org.freecad.FreeCAD -Bu -c 'import build; build.run()'

# Use the saved model so changing a view doesn't rebuild all the CAD.
render:
	PROVER_OUT="$(OUT)" $(RENDER) python -B $(SRC)/preview.py $(VIEWS)

render-hq:
	PROVER_OUT="$(OUT)" $(RENDER) --with trimesh --with scipy \
		python -B $(SRC)/preview.py --hq $(VIEWS)

check-sources:
	@test -n "$(SOURCE_ROOT)" || { echo "Set SOURCE_ROOT to the SolidWorks microscope directory"; exit 1; }
	PROVER_OUT="$(OUT)" uv run --no-project --with sldprt2xt==1.1.0 \
		python -B $(SRC)/check_sources.py "$(SOURCE_ROOT)"

MIT20 := objective/mitutoyo/378-804-2_m_plan_apo_20x_0.42
.PHONY: mitutoyo-20x mitutoyo-20x-render
mitutoyo-20x:
	mkdir -p "$(OUT)"
	cd $(MIT20) && xvfb-run -a flatpak run --command=python \
		--filesystem="$(CURDIR):ro" --filesystem="$(OUT)" \
		--env=FREECAD_USER_HOME=/tmp/mitutoyo_fc_build --env=PYTHONPATH=/app/freecad/lib \
		--env=PROVER_OUT="$(OUT)" org.freecad.FreeCAD -Bu -c 'import model; model.run()'

mitutoyo-20x-render:
	PROVER_OUT="$(OUT)" $(RENDER) --with trimesh --with scipy \
		python -B $(MIT20)/render.py $(VIEWS)
