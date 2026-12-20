# Mitutoyo M Plan Apo 10× / 0.28 — 378-803-2

The five local photographs show **378-803-2**, serial **D 14759**, a narrow
yellow band, a brass rear seat and a fine bright rim around the front glass.
The OBJ-011 inventory label and wear are omitted. This is a separate exterior
model, not a replacement for the LIP-VM2 assembly's 378-803-3 envelope.

From the repository root, with the FreeCAD 26.3 Flatpak and `xvfb-run`:

```sh
make mitutoyo-10x
make mitutoyo-10x-render
```

The model uses the shared `../m_plan_apo.py` and `../../studio.py`. The renderer
uses `uv` and CUDA by default; use `VIEWS="--cpu --draft front"` for a quick
CPU preview. The native assembly, `step/`, `meshes/` and three PNG views in
`renders/` go to `out/objective/mitutoyo/378-803-2_m_plan_apo_10x_0.28/`.
`PROVER_OUT` overrides the output root. No photos are needed to build.

The mounting shoulder is Z = 0 mm and the specimen faces negative Z.
The model assumes a 61.5 mm shoulder-to-tip length (95 mm parfocal minus
33.5 mm working distance), 32 mm shell, 34 mm fluted grip, 5 mm M26 × 36 TPI
mount and 2.2 mm projecting nose. Verify dimensions before use for fit or
clearance. The glass, coatings and baffles model appearances only.
