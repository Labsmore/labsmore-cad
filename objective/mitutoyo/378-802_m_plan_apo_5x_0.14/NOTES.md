# Mitutoyo M Plan Apo 5× / 0.14

The four local photographs show serial **G64124703**, a wide red band,
the three-line magnification legend, a silver rear insert and a short
tapered front. No order-number suffix is visible. `378-802` identifies the
family only; no revision is printed on the model. The OBJ-040 inventory
label and wear are omitted.

From the repository root, with the FreeCAD 26.3 Flatpak and `xvfb-run`:

```sh
make mitutoyo-5x
make mitutoyo-5x-render
```

The model uses the shared `../m_plan_apo.py` and `../../studio.py`. The renderer
uses `uv` and CUDA by default; use `VIEWS="--cpu --draft front"` for a quick
CPU preview. The native assembly, `step/`, `meshes/` and three PNG views in
`renders/` go to `out/objective/mitutoyo/378-802_m_plan_apo_5x_0.14/`.
`PROVER_OUT` overrides the output root. No photos are needed to build.

The mounting shoulder is Z = 0 mm and the specimen faces negative Z.
The 61 mm shoulder-to-tip estimate uses the older 34 mm working-distance
family as a reference, not the 36.5 mm WD `378-802-12` in the separate
microscope model. Other assumptions: 32 mm shell, 34 mm fluted grip, 5 mm
M26 × 36 TPI mount, 1.6 mm projecting nose. Verify dimensions before use for
fit or clearance. The glass, coatings and baffles model appearances only.
