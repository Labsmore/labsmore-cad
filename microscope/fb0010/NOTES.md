# FB0010 coaxial microscope body

Exterior reconstruction of the [FB0010](https://senyuanshop.com/products/fb0010-1x-tube-lens)
used in the LIP-VM2 assembly. The 14 original photographs are copied into
ignored `capture/` and are not needed to regenerate the model. The model
name follows the existing assembly identification; the photos show no
legible part number.

Z = 0 is the objective seating face. Positive Z points toward the camera;
the mounting face is on +Y, the light inlet on +X. All dimensions are mm.
The body includes the fixed elbow, its screwed diagonal face, the silver
adjustment ring and the light receiver. The camera, objective and removable
LED are separate components in the [assembly](../lip-vm2/NOTES.md).
No dust caps, protective covers, mirrors or lenses are modeled. The recesses
behind the openings are visual approximations, not an optical path.

## Interfaces and assumptions

- The objective socket is M26 × 36 TPI. The external camera mount is
  1″–32, with a 4 mm projection. The thread start angles correspond to
  the project's M Plan Apo and HY-800B models.
- The rear pattern is two columns 27 apart, at Z = 49.25, 76.25 and
  103.25. The taps are modeled as M4 × 0.7, 9 deep. The 46.5 square body,
  23.25 axis-to-mount offset and 157.75 camera shoulder height retain
  the provisional LIP-VM2 datums.
- The light receiver sits at X = 55, Z = 89. The installed close-up
  shows a narrow seam between the two Ø30 barrels. An estimated Ø14.1 × 7.25
  counterbore accepts the collar of the [fiber LED](../../accessory/illuminator/fiber_led/NOTES.md).
  Its Ø11 stem enters the Ø11.1 bore. Check the hidden diameters and depths on the hardware.
- The tape and multiple views informed the housing contours, grip flutes,
  shoulder widths and hardware positions. Threads have simplified crests,
  roots and runouts. These are fit and visualization estimates, not
  manufacturing dimensions or tolerances.

## Build

Run `make fb0010` from the repository root with the FreeCAD Flatpak and
`xvfb-run`. Then run `make fb0010-render` for the four studio views or
`make fb0010-render VIEWS="camera --draft --cpu"` for a CPU preview.
Outputs go to `out/microscope/fb0010/` (`fb0010.FCStd`, `step/`, `meshes/`
and `renders/`). Set `PROVER_OUT` to override the output root. `make cad`
uses the same geometry directly, without importing the standalone STEP.
