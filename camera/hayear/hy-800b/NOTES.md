# HAYEAR HY-800B

Exterior reconstruction of the camera marked `HAYEAR Model:HY-800B`,
`8MP USB 4K Camera`, `3840x2160P @25FPS`. The 12 reference photos are
local to `capture/` and are not required to build the model.

The datum is the centre of the **C-mount seating face**. Positive Z points
toward the rear of the camera, the USB socket faces −Y and the white print
faces −X. All dimensions are in mm. The black knurled cap, protective film,
sensor, circuit boards and cable are deliberately omitted.

- The [C-mount](https://www.edmundoptics.com/knowledge-center/application-notes/imaging/lens-mounts/)
  is nominally 1″–32 (0.79375 pitch). The camera includes the female insert;
  only the microscope assembly includes the matching male tube thread.
- Estimated from the rulers, mount and connector: 52 × 52 case, 31 deep
  plus a 7 high collar, with four recessed socket heads on a 41.6 square.
  The rear face has two shallow concentric grooves.
- The two opposing rows of taps are **assumed** to be ¼″–20 UNC in the
  centre and M3 × 0.5 at ±10. Thread truncation, engagement, depths, screw
  details and recesses are illustrative. Verify against the hardware before
  making mating parts.
- The blue Type-B receptacle follows the photographed opening and insert.
  Its appearance does not specify the USB transfer speed. The markings
  reproduce the factory legend for identification, not certification.

From the repository root with the FreeCAD 26.3 Flatpak and `xvfb-run`:

```sh
make hy-800b
make hy-800b-render
```

The first target saves and reopens the native document and STEP file under
`out/camera/hayear/hy-800b/` and writes the renderer meshes. The second
uses `uv` and CUDA to generate `renders/{mount,rear,usb}.png`. For a CPU
preview use `make hy-800b-render VIEWS="--cpu --draft mount"`. `PROVER_OUT`
overrides the output root. `make cad` builds the complete LIP-VM2 assembly
from the same geometry without requiring a prior standalone camera build.
