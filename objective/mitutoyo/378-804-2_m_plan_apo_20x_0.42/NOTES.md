# Mitutoyo M Plan Apo 20× / 0.42 — 378-804-2

Standalone exterior model based on seven reference photographs. The part
number and D25947 marking are from the photographed barrel. The black
inventory label and wear are omitted. This does not replace the 378-804-3
envelope used in the LIP-VM2 assembly.

Run from the repository root with the FreeCAD 26.3 Flatpak and `xvfb-run`:

```sh
make mitutoyo-20x
make mitutoyo-20x-render
```

The second command uses `uv` and an NVIDIA GPU. For a quick CPU preview,
use `make mitutoyo-20x-render VIEWS="--cpu --draft front"`. Available
views are `front`, `profile` and `mount`. Renders use meshes exported
from the CAD solids, including the lettering, not the reference photos.

Output directory: `out/objective/mitutoyo/378-804-2_m_plan_apo_20x_0.42/`.
Set `PROVER_OUT` to change the output root.

- `378-804-2_m_plan_apo_20x_0.42.FCStd` — native FreeCAD model.
- `step/378-804-2_m_plan_apo_20x_0.42.step` — solid interchange model.
- `meshes/` — per-part meshes used by the renderer.
- `renders/` — full-resolution `front.png`, `profile.png` and `mount.png`.

## Dimensional assumptions

The mounting shoulder is Z = 0 mm, with the specimen toward negative Z.
The model uses a 75 mm shoulder-to-tip length, a 32 mm barrel, a 34 mm
grip with 18 flutes and a 5 mm mount with a nominal M26 × 36 TPI thread.
These are modelling assumptions, not measurements certified for machining.
The glass surfaces and baffles approximate the visible ends only. They
do not reproduce the lens prescription or predict optical performance.
