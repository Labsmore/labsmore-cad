# specialtymart 154248219589 — flanged RMS to M26 adapter

One-piece brass adapter for an RMS objective in an M26 mount. The seller
and [item number](https://www.ebay.com/itm/154248219589) identify the part;
the local reference photos and receipt stay in ignored `capture/`.

The M26 seating shoulder is Z = 0. The RMS objective seats at Z = −2.6 mm,
and the male end extends to Z = +5 mm. The 29 mm flange diameter, 7.6 mm
overall length, edge breaks and thread relief are estimates scaled from the
photos using the nominal 26 mm thread diameter.

Both threads are right-hand helices with simplified flat crests and roots:

- Female RMS: nominal 0.800 inch × 36 TPI, 55° included angle.
- Male M26: assumed 36 TPI (0.706 mm pitch), 60° included angle. The listing
  does not specify pitch. Check against the part before relying on fit;
  M26 × 0.75 is a different thread.

For visualization and assembly layout, not a machining drawing.

From the repository root, run `make rms-m26` to build and validate the
FreeCAD and STEP files and export the STL mesh. Then run `make rms-m26-render`
for all three views, or `make rms-m26-render VIEWS="mount --draft"` for a
quick preview. Outputs mirror this directory under `out/`.
