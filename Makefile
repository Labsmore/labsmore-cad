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

mitutoyo-5x := objective/mitutoyo/378-802_m_plan_apo_5x_0.14
mitutoyo-10x := objective/mitutoyo/378-803-2_m_plan_apo_10x_0.28
mitutoyo-20x := objective/mitutoyo/378-804-2_m_plan_apo_20x_0.42
lapsun-20x := objective/lapsun/l_plan_20x_0.40
rms-m26 := accessory/adapter/specialtymart_154248219589_rms_to_m26_flanged
fiber-led := accessory/illuminator/fiber_led
hy-800b := camera/hayear/hy-800b
fb0010 := microscope/fb0010
MITUTOYO := mitutoyo-5x mitutoyo-10x mitutoyo-20x

# Build missing or stale standalone objectives before embedding them in the CAD.
define objective_dependency
cad: $(OUT)/$($1)/$(notdir $($1)).FCStd
$(OUT)/$($1)/$(notdir $($1)).FCStd: $(wildcard $($1)/*.py) objective/mitutoyo/m_plan_apo.py objective/objective_cad.py
	$$(MAKE) $1
endef
$(foreach lens,$(MITUTOYO),$(eval $(call objective_dependency,$(lens))))

OPTICS := $(MITUTOYO) lapsun-20x rms-m26 fiber-led hy-800b fb0010
.PHONY: $(OPTICS) $(addsuffix -render,$(OPTICS))

$(MITUTOYO): CAD := import m_plan_apo, model; m_plan_apo.run(model.parts)
lapsun-20x rms-m26 fiber-led fb0010: CAD := import model; model.run()
hy-800b: CAD := import hy800b; hy800b.run()
$(OPTICS):
	mkdir -p "$(OUT)"
	cd $($@) && xvfb-run -a flatpak run --command=python \
		--filesystem="$(CURDIR):ro" --filesystem="$(OUT)" \
		--env=FREECAD_USER_HOME=/tmp/$@_fc_build \
		--env=PYTHONPATH="/app/freecad/lib:$(CURDIR)/objective:$(CURDIR)/$($@)/.." \
		--env=PROVER_OUT="$(OUT)" org.freecad.FreeCAD -Bu -c 'import FreeCAD; $(CAD)'

$(addsuffix -render,$(OPTICS)): %-render:
	cd $($*) && PROVER_OUT="$(OUT)" PYTHONPATH="$(CURDIR)/objective" $(RENDER) --with trimesh --with scipy \
		python -B -m studio $(VIEWS)

.PHONY: objectives-render
objectives-render:
	PROVER_OUT="$(OUT)" $(RENDER) --with trimesh --with scipy \
		python -B objective/studio.py --lineup $(foreach lens,$(MITUTOYO) lapsun-20x,$($(lens))) $(VIEWS)
