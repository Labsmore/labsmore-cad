# 3018-PROVer V2 / LIP-VM2 — first fit model

Run `make` at the repository root (see [build requirements](#files-and-reproducibility)).
Open `out/microscope/lip-vm2/3018-PROVer-V2-LIP-VM2.FCStd` in FreeCAD 26.3.
No macros, add-ons, external links or adjacent files are needed to open or
move it. Units are mm.
The solids are editable as Part features, not SolidWorks feature histories.
Use **Save As** for edits. The generator can recreate the base model, not
changes made afterwards.

## Configuration

Select **00 Controls** in the tree and use the **Data** tab.

- `Tool`: LIP-VM2 static r5 (gold) or 52 mm spindle holder r2. These replace
  each other on the upgraded carriage. This is not the plastic stock Z axis.
- `Objective`: standard visible-light M Plan Apo 5× (default), 10× or 20×.
  One lens at a time. `MountRow` lowers the microscope by 27 mm if switched
  from the upper three mounting rows to the lower three.
- `TableSize`: estimated 300 × 180 × 6 V2 or 350 × 250 × 10 plate r1.
  The latter raises the sample by 4 and reduces clearance accordingly.
- `ShowStage`, `StageVariant`, `ShowLED`: show/hide the sample assembly,
  select BK60A-M6 or BK60A-22, and show/hide the side light.
- `TravelX`, `TravelY`, `TravelZ`: model poses using pyuscope's configured
  limits (10…275, 10…170, −48.5…−1). Reset with 142.5, 90, −24.75.
  X moves the head to the right, positive Y moves the bed toward the operator,
  positive Z raises the tool. The ranges are from `configs/motion/prover-v2/stage.j5`
  and `configs/microscope/lip-vm2/microscope.j5`, not calibrated machine zeros.
- `TipAngle`, `TiltAngle`: small illustrative rotations about the nominal
  centre, not a constraint model of the ball, screws or spring deflection.
  Use 0°, 0° for contact checks; adjusters and springs remain at rest.

**Clearance:** `TipToHolder` and `FocusOffset` apply only to the microscope
over the centred, level, empty holder. No automatic collision stops. The
midpoint Z pose is deliberately set to nominal focus, not a measurement:
V2 bed top 51 + proposed bridge 6 + stage 20.2 + holder 3 = 80.2 above frame
bottom. Objective shoulder at 175.2 (95 above holder). Working distances
are estimated at 34, 33.5 and 20 mm for 5×, 10× and 20×. Subtract sample thickness from the gap.
At Z = −48.5, upper rows, **20× overlaps the holder by 3.75 mm** in this
layout. The lower row can also collide even at midpoint. Do not transfer
model coordinates or travel limits to hardware. Verify clearances physically.

## What came from where

- The [chassis interfaces](../../chassis/genmitsu_3018-prover-v2/src/interfaces.py),
  [microscope adapter](src/optics.py) and [sample holder](../../accessory/sample-holder/src/sample_holder.py)
  reconstruct the original solids in their own datums.
  `src/check_sources.py` compares their vertices, circle centres/radii
  and face counts against native SolidWorks data. This checks geometry, not
  manufacturing tolerances, thread callouts, materials or identical topology.
  - `prover-v2_spindle-holder_52mm_r2.SLDPRT`: 75 × 74 × 36, Ø52 bore.
    r1 is not the same scale. No unverified clamp slit or motor was added.
  - `lip-vm2/v1_static/prover-v2_vmu_spindle_r5.SLDPRT`: 75 × 24 × 131,
    27 pitch counterbored pattern, side holes at 12.5 pitch. r5 is not
    the rounded r4 STL. Both tools have 13-wide ears on 43 centres, with
    cross holes at 5.5 and 30.5. Diameters differ: 3.4 on r5 versus 4 on r2.
  - `prover2_plate_r1.SLDPRT`: 350 × 250 × 10 with 30 Ø5 holes. Mapping
    visible hole centres from the supplied image onto this pattern puts
    the photographed edges near ±150 and ±90. The smaller model shares
    the 30-hole core, estimates corners, and omits extra photo-only holes.
    [SainSmart's review](https://www.sainsmart.com/blogs/news/review-of-genmitsu-3018-prover-v2-cnc-router)
    gives 6 mm thickness, M6 threads (shown as Ø5 tap drills) and a 31 mm
    gantry setback. Confirm the actual hole spacing before designing a jig.
  - `holder/bk-60a_holder_r1.SLDPRT`: 59 × 59 × 3, R3, three Ø4.3 holes
    on 50 centres. Missing fourth hole is intentional in the source.
- The sample holder uses two local [OEABT BK60A STEP assemblies](https://www.oeabt.com/show.php?id=42)
  ([M6](https://www.oeabt.com/uploadfile/upload/file/20210819/2021081909033078.rar),
  [22](https://www.oeabt.com/uploadfile/upload/file/20210819/2021081909122031.rar)).
  Both have 17 solids. Use M6 unless the base has a 22 mm opening.
  The large top face is 20.1 above the base, markings extend to 20.2.
  The proposed bridge has clearance pockets for the protruding springs.
  It is an **unverified concept**, not supplied or measured hardware.
- [SainSmart V2 upgrade](https://www.sainsmart.com/products/genmitsu-aluminum-spindle-hold-for-3018prover):
  SKU 101-63-SPHV2-PV, specified 56 travel vs 40 stock. The
  [assembly guide, dimension drawing](https://genmitsu.s3.us-east-1.amazonaws.com/101-63-SPHV2/Aluminum%20Z%20Axis%20Assembly%20V2%20for%203018-PROVer%20Series%20Assembly%20Guide%20V1.0-20230113.pdf#page=2)
  gives Ø10 X guides on 69 centres, a 68-wide body, 120 tall backplate,
  100 between end plates, 36 clamp height and a 76 × 146.2 × 201 module
  envelope. These are applied with the local 75-wide r2 tool and 76-wide
  receiver; the supplier's slit clamp outline differs. Do not infer usable
  travel from the full 100−36 geometric gap; allow for end stops and switches.
  [Stock V2 manual](https://images.thdstatic.com/catalog/pdfImages/e9/e95200b7-7d0a-4bdf-9724-66f04f7fd4cd.pdf)
  lists 284 X travel, the [product page](https://www.sainsmart.com/products/genmitsu-3018-prover-v2-upgraded-semi-assembled-cnc-router-kit)
  290, and a [review](https://www.sainsmart.com/blogs/news/review-of-genmitsu-3018-prover-v2-cnc-router-part-2)
  measured about 285. The model uses pyuscope's narrower 265 span.
  Overall chassis size is provisional; do not use it to design an enclosure.
  Nominal inside cheek span is 362 mm. The Y screw centre is 20 mm above
  the frame bottom. Only the rear plate has visible Y guide bolts.
  The front plate has four corner screws and no external guide hardware.
  Each Ø12 rod enters an assumed 3 mm blind recess on the inside of the
  6 mm plate. The internal retention method and depth are unconfirmed.
  Frame profiles, bearing details, fork and Y/Z guide
  placements are estimates. The T8 lead screws have revolved grooves on
  2 mm centres to show pitch. They do not model a helical thread or lead.
- The six close-ups of the LIP-VM1 inform the shared 3018 chassis only.
  They show the sloped upright feet, two pairs of upper anchors per side,
  grooved end plates, recessed end bell screws, white Z spacers, blue
  coupling, ribbed carriage and bearing seals. The VM2 r5 tool, plate
  references and optical datums are unchanged by these chassis estimates.
  The rear controller has a translucent shell, sockets, fins and rocker.
  Its outline and port locations are approximate. Chassis labels, wiring,
  shields and tape are omitted.
- [Chassis hardware](../../chassis/genmitsu_3018-prover-v2/src/hardware.py)
  places knurled handwheels on the X and Z motors and the front Y shaft.
  The rear Y motor has a recessed shaft end. Socket heads and exposed
  grips are modeled without hidden thread engagement. The red mushroom
  switch passes through the right cheek below the X motor.
  The V2 manual (steps 3, 5 and 6) shows front and rear Y boards, two
  X boards with 7 mm spacers on the motor side, and the E-stop gasket
  and nut. The upgrade guide shows upper and lower Z limits; both move
  with X, not with the tool slide. The plunger gaps in `checks/validation.txt`
  are to the software endpoints, **not** measured trip positions. All
  controls are mechanical representations, not electrical or safety models.
- The [FB0010 microscope](../fb0010/NOTES.md) shares its photo-based
  exterior with the standalone model. The six rear taps follow the r5
  mounting pattern. The M26 socket, objective mounts and C-mount have helical threads.
  The build checks each installed objective for thread interference. The right-angle
  inlet stays on the microscope when `ShowLED` hides the removable source.
  There are no protective caps, lenses or mirrors in the FB0010 body.
- [Fiber LED source](../../accessory/illuminator/fiber_led/NOTES.md) uses
  the standalone geometry without its cable. The earlier Ø8 plug estimate
  from the [FB0010 listing](https://www.yiqi.com/product/detail_870542.html)
  is smaller than the photographed stem. The model assumes a matching
  stepped receiver. The illuminator’s wide face rests flush on the receiver
  at Z = 89 relative to the objective shoulder. The build checks face contact
  and interference. The recess is estimated from the installed close-up and
  separate parts. Verify the socket dimensions before relying on the fit.
- [HAYEAR HY-800B](../../camera/hayear/hy-800b/NOTES.md) uses the same
  photo-based exterior as the standalone camera. The installed body turns
  180° about the optical axis so USB faces the rear (+Y). The circular
  threaded spigot turns with it to keep thread phase. The 1″–32 socket seats
  on the tube at Z = 157.75 relative to the objective shoulder. The check
  tests the two helical threads for interference in this pose. No sensor,
  protective cap, film or cable is included.
- The three Mitutoyo M Plan Apo choices embed the solids from the standalone
  [5×](../../objective/mitutoyo/378-802_m_plan_apo_5x_0.14/NOTES.md),
  [10×](../../objective/mitutoyo/378-803-2_m_plan_apo_10x_0.28/NOTES.md) and
  [20×](../../objective/mitutoyo/378-804-2_m_plan_apo_20x_0.42/NOTES.md)
  models at their seating shoulders. The red 5× is selected on opening.
  The modeled lengths are 61, 61.5 and 75 mm. Working distances assume
  a 95 mm parfocal distance. Glass and barrel details are for visualization.

## Next measurements, in priority order

1. At a known, safe Z reading, measure bed surface to objective shoulder.
   Record which holes are used, and measure the actual stage/fixture stack.
2. Check the rear mounting face to optical axis (model 23.25), shoulder to
   lowest used hole centre (49.25) and to camera flange (157.75).
3. Confirm bed W/D/thickness, extra holes, rod diameters/spacing, gantry
   setback and end-plate thickness. Verify illuminator stem diameter, socket
   depth and offset; measure the camera including cable clearance.

## Files and reproducibility

On Linux, install GNU Make, `xvfb-run`, `xauth` and the FreeCAD 26.3 Flatpak
(`org.freecad.FreeCAD`). The model currently needs two vendor inputs at build
time. On a fresh checkout, extract the OEABT archives linked above into
`accessory/sample-holder/vendor/` so it contains `bk60a-m6_asm.stp` and
`bk60a-22_asm.stp`. Keep these files local; Git ignores `vendor/` directories.

Run from the repository root. `make` builds the assembly, reopens it, checks
the configurations and writes STEP and STL exports. Make builds any missing
or stale Mitutoyo objectives first. FreeCAD copies their shapes into the
assembly, so it opens independently of the original component files. The optional render and
source-check targets use `uv` and read the existing build.

```sh
make
make render
make render-hq VIEWS="--size 2048 --samples 12 assembly"
make render-hq VIEWS="--size 1280 --samples 12 objective"
make render-hq VIEWS="--size 1536 --samples 8 front"
make render-hq VIEWS="--size 1536 --samples 12 rear controller"
make render-hq VIEWS="--size 1024 --samples 8 controls spindle"
make check-sources SOURCE_ROOT="$HOME/Dropbox/McCAD/solidworks/microscope"
```

`make render` defaults to `assembly head spindle`. Set `VIEWS` for a subset
or pass `VIEWS="--gpu assembly"` on a CUDA-capable machine. Only `check-sources`
requires the original SolidWorks directory.

The HQ path uses the studio lighting and optical finishes shared with the
standalone components. It meshes visible solids from the saved FCStd file.
Use a multiple of 256 pixels for the image width and a multiple of 4 for
the sample count. The examples above use bounded batches and denoise the
result. Without overrides, the HQ target uses 2048 pixels and 256 samples.
The `front` view looks along the Y axis from 8° above horizontal.
The `rear` view shows the whole machine. The `controller` view frames the
motor controller in landscape format (3:2). Use `carriage` for the Z drive.

All products go under the ignored `out/` directory. Set `PROVER_OUT` to use
a different root for all targets. Rebuilding can replace generated files;
save manual edits outside the output tree.

- `out/microscope/lip-vm2/`: native assembly, `checks/`, 5× and 10× assemblies,
  r5 adapter, objectives, optical stacks and microscope renders.
- `out/chassis/genmitsu_3018-prover-v2/`: bare 52 mm configuration, clamp,
  plate, limit switch, E-stop, spindle and controls renders.
- `out/accessory/sample-holder/`: holder, concept bridge and stage stack.

Each component uses `step/` for interchange solids, `stl/` for meshes of
locally modelled parts (mm), and `renders/` for PNGs where applicable.
The objective STEP datum is the shoulder, positive Z toward the camera.
The holder uses its original corner datum. `checks/validation.txt` records
the reopening and pose tests, not a swept-volume certification.
