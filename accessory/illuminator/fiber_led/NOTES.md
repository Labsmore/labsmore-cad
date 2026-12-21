# Fiber LED illuminator

Unmarked plug-in light source for the LIP-VM2. The eight 2026-12-20 photos
in `capture/` are local references, ignored by Git and not required to build.
The cable is omitted; its entry hole is open. The model shows the source
unpowered, with no internal electronics or optical prescription.

The shoulder that rests on the microscope receiver is Z = 0. The stem
points along −Z and the finned end along +Z. Dimensions in `layout.py`
are photo estimates, not tolerances:

- Body Ø30 mm, overall length 60.3 mm. The body appears 31–32 mm across
  against the tape but sits closer to the camera than the scale.
- Stem Ø11 × 12 mm, stepped collar Ø14 × 7 mm, inset Ø7 mm diffuser.
  The end and side views give a stem-to-body diameter ratio near 0.36.
- Six annular fins at 3.3 mm pitch, the first groove shallower than the
  others. Rear recess Ø16.5 mm; its depth and the concealed pocket behind
  the cable port are estimates. Three socket screws at 120° are inferred
  from the rotated views.

**Check the stem and receiver with calipers before relying on the fit.**
The modeled FB0010 bore of Ø11.1 mm assumes clearance for this stem.
The earlier Ø8 mm plug estimate is not interchangeable.

From the repository root, `make fiber-led` exports FreeCAD, STEP and STL
meshes. `make fiber-led-render` renders the output, side and rear; add
`VIEWS="output --draft"` for a quick preview. Products go to
`out/accessory/illuminator/fiber_led/`. `make cad` installs the same
geometry in the LIP-VM2 assembly, controlled by `ShowLED`. Use
`make render VIEWS=illuminator` to see the source in its receiver.
