# LapSun L Plan 20X / 0.40

`l_plan_20x_0.40` follows the markings on the photographed objective.
LapSun is the supplied vendor; no catalog number or manufacturer logo is
visible. The barrel reads `L Plan`, `20X/0.40`, `∞/0 WD10.4`. The side views
suggest that the same legend repeats on the opposite side.

- Magnification: 20×. Numerical aperture: 0.40. Working distance: 10.4 mm.
- Mount: RMS, nominal 0.800 inch × 36 TPI (20.32 mm major diameter).
- Drawing datum: mounting shoulder at Z = 0 mm, specimen toward negative Z.

The six photographs and nominal RMS thread diameter were used to estimate
the 25 mm barrel, 37.4 mm shoulder-to-tip length and 4.35 mm rear extension.
The thread form, baffle depths, coatings and glass are visual approximations,
not manufacturing tolerances or an optical prescription. Verify dimensions
on the hardware before using the model for fit or clearance.

From the repository root, using the FreeCAD 26.3 Flatpak and `xvfb-run`:

```sh
make lapsun-20x
make lapsun-20x-render
```

The renderer uses `uv` and CUDA. For a CPU preview, use
`make lapsun-20x-render VIEWS="--cpu --draft front"`. The FreeCAD document,
`step/`, `meshes/` and `renders/` are under `out/objective/lapsun/l_plan_20x_0.40/`.
`PROVER_OUT` overrides the output root. The original photos in `capture/`
are local references only; the build does not read them.
