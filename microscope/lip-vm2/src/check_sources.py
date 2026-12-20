"""Optional independent check against the external SolidWorks microscope directory.

Run after build.py. Reads local SolidWorks files only, without any export
or regeneration. OpenCASCADE adds seam vertices to closed circles so the
original points must be a subset; all arc centres and radii must match.
"""
import argparse
import json
from pathlib import Path
from sldprt2xt.convert import _decode

from layout import CHECK

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source_root", type=Path, help="Directory containing 3018-prover-v2, lip-vm2 and holder")
args = parser.parse_args()
manifest = CHECK / "geometry.json"
if not manifest.is_file():
    parser.error(f"Missing {manifest}; run 'make cad' first")
for key, entry in json.loads(manifest.read_text()).items():
    source = args.source_root / (entry['source'] + '.SLDPRT')
    nodes = _decode(source, None).nodes
    points, circles = set(), set()
    for node in nodes:
        v = node.values
        if node.name == 'POINT':
            points.add(tuple(round(x * 1000, 5) for x in v['pvec']))
        if node.name == 'CIRCLE':
            circles.add(tuple(round(x * 1000, 5) for x in v['centre'] + [v['radius']]))
    assert points <= set(map(tuple, entry['points'])), key
    assert circles == set(map(tuple, entry['circles'])), key
    assert sum(n.name == 'FACE' for n in nodes) == entry['faces'], key
    print(f"{key}: {len(points)} points, {len(circles)} circles/arcs and "
          f"{entry['faces']} faces checked against {source.name}")
