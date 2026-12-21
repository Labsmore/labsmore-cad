"""Render the saved, visible FreeCAD solids; no independently drawn geometry.

Run make render or make render-hq VIEWS=assembly from the repository root.
"""
import argparse
import json
import subprocess
import xml.etree.ElementTree as ET
import zipfile

import mitsuba as mi
import numpy as np
import pyoidn
from PIL import Image

from layout import REPO, OUTPUT, SCOPE, CHASSIS, DOC

mi.set_variant("llvm_ad_rgb")
T = mi.ScalarTransform4f


def geometry(spindle, hq=False):
    script = """
import FreeCAD, Part, build, json, sys
doc = FreeCAD.openDocument(sys.argv[1])
doc.Controls.Tool = int(sys.argv[2])
doc.recompute()
data = {}
for o, shape in build.walk(doc):
    points, faces = shape.tessellate(float(sys.argv[3]))
    data[o.Name] = [[list(p) for p in points], faces]
print(json.dumps(data))
"""
    raw = subprocess.check_output([
        "flatpak", "run", "--env=PYTHONPATH=/app/freecad/lib", "--command=python",
        f"--filesystem={REPO}:ro", f"--filesystem={OUTPUT}:ro",
        "org.freecad.FreeCAD", "-B", "-c", script, str(DOC), str(int(spindle)),
        "0.012" if hq else "0.065"],
        cwd=REPO / SCOPE / "src")
    with zipfile.ZipFile(DOC) as z:
        views = ET.fromstring(z.read("GuiDocument.xml"))
        for name, (points, faces) in json.loads(raw).items():
            material = views.find(f".//ViewProvider[@name='{name}']//Property[@name='ShapeAppearance']/MaterialList")
            rgb = z.read(material.attrib["file"])[9:12][::-1]
            yield name, np.array(points), np.array(faces), np.array(list(rgb))/255


def mesh(name, vertices, faces, color, hq=False):
    if hq:
        import trimesh
        # Split sharp creases before computing normals, so bores and barrel
        # walls look round without rounding over the adjoining machined faces.
        source = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)
        smooth = trimesh.graph.smooth_shade(source, angle=np.radians(20), facet_minarea=None)
        vertices, faces = smooth.vertices, smooth.faces
    props = mi.Properties()
    props["face_normals"] = not hq
    props["bsdf"] = mi.load_dict({
        "type": "roughplastic", "alpha": 0.18 if hq else 0.28,
        "diffuse_reflectance": {"type": "rgb", "value": color**2.1},
    })
    obj = mi.Mesh(name, len(vertices), len(faces), props, has_vertex_normals=hq)
    params = mi.traverse(obj)
    params["vertex_positions"] = vertices.astype(np.float32).ravel()
    params["faces"] = faces.astype(np.uint32).ravel()
    if hq:
        params["vertex_normals"] = smooth.vertex_normals.astype(np.float32).ravel()
    params.update()
    return obj


def tiled_render(scene, size, samples):
    """Accumulate independent samples in bounded batches, then denoise once."""
    import drjit as dr
    tile = 512
    batch = 4
    assert size % tile == samples % batch == 0
    sensor = mi.traverse(scene.sensors()[0])
    pixels = np.empty((size, size, 9), dtype=np.float32)
    seed = 0
    for y in range(0, size, tile):
        for x in range(0, size, tile):
            sensor["film.crop_size"] = [tile, tile]
            sensor["film.crop_offset"] = [x, y]
            sensor.update()
            total = 0
            for _ in range(samples // batch):
                total = total + mi.render(scene, spp=batch, seed=seed)
                dr.eval(total)
                seed += 1
            pixels[y:y+tile, x:x+tile] = np.asarray(total * (batch/samples))
        print(f"Rendered {y+tile}/{size} rows at {samples} spp", flush=True)
    return pixels


def render(view, size, samples, hq=False):
    focus, direction, width = {
        "assembly": ([10, 0, 127], [0.42, -1, 0.57], 585),
        "head": ([10, 18, 205], [-0.85, -1, 0.34], 381),
        "illuminator": ([36, 0, 267], [0.48, -1, 0.36], 124),
        "objective": ([8, 0, 146], [0.14, -1, 0.25], 155),
        "controls": ([178, 104, 143], [1, -0.84, 0.35], 236),
        "spindle": ([0, 32, 188], [0.62, -1, 0.82], 254),
    }[view]
    direction = np.array(direction) / np.linalg.norm(direction)
    eye = np.array(focus) + direction * width * 4
    scene = {
        "type": "scene",
        "integrator": {"type": "aov", "aovs": "albedo:albedo,normal:geo_normal",
                       "image": {"type": "path", "max_depth": 4}},
        "sensor": {"type": "perspective", "fov": 14.25, "fov_axis": "x",
                   # The right-side close-up looks through the back of the fill panel.
                   "near_clip": 550 if view == "controls" else 0.01,
                   "to_world": T.look_at(origin=eye, target=focus, up=[0, 0, 1]),
                   "film": {"type": "hdrfilm", "width": size, "height": size,
                            "filter": {"type": "gaussian"}}},
        "ambient": {"type": "constant", "radiance": {"type": "rgb", "value": 0.61}},
        "floor": {"type": "rectangle", "to_world": T.translate([0, 0, -6.01]) @ T.scale(8000),
                  "bsdf": {"type": "diffuse", "reflectance": {"type": "rgb", "value": [0.62, 0.65, 0.68]}}},
    }
    for i, (pos, radius, power) in enumerate([([-420, -560, 840], 410, 4.5),
                                             ([680, -240, 530], 350, 2.1),
                                             ([80, 560, 830], 320, 3.9)]):
        scene[f"panel{i}"] = {
            "type": "rectangle",
            "to_world": T.look_at(origin=pos, target=[0, 0, 100], up=[0, 0, 1]) @ T.scale(radius),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": power}}}
    if hq:
        scene["integrator"]["aovs"] = "albedo:albedo,normal:sh_normal"
        scene["sensor"]["film"]["filter"] = {"type": "box"}
        scene["sensor"]["sampler"] = {"type": "multijitter", "sample_count": 4}
    # Batch same-colour solids without welding edges at part boundaries.
    batches = {}
    for name, vertices, faces, color in geometry(view == "spindle", hq):
        verts, tris = batches.setdefault(tuple(color), ([], []))
        tris.append(faces + sum(map(len, verts)))
        verts.append(vertices)
    for i, (color, (verts, tris)) in enumerate(batches.items()):
        name = f"material{i}"
        scene[name] = mesh(name, np.concatenate(verts), np.concatenate(tris), np.array(color), hq)
    scene = mi.load_dict(scene)
    pixels = tiled_render(scene, size, samples) if hq else np.asarray(mi.render(scene, spp=samples))
    filtered = pyoidn.denoise(pixels[:, :, :3], pixels[:, :, 3:6], pixels[:, :, 6:9],
                              clean_aux=True, hdr=True)
    rgb = np.clip(filtered * 0.92, 0, 1)**(1/2.2)
    if not np.isfinite(rgb).all() or rgb.std() < .01:
        raise ValueError(f"No usable image for {view}")
    suffix = "-hq.png" if hq else ".png"
    component = CHASSIS if view in ("controls", "spindle") else SCOPE
    destination = OUTPUT / component / "renders"
    destination.mkdir(parents=True, exist_ok=True)
    Image.fromarray((rgb*255).astype(np.uint8)).save(destination / (view + suffix))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gpu", action="store_true")
    parser.add_argument("--hq", action="store_true")
    parser.add_argument("views", nargs="*")
    args = parser.parse_args()
    if not DOC.is_file():
        parser.error(f"Missing {DOC}; run 'make cad' first")
    if args.gpu:
        mi.set_variant("cuda_ad_rgb")
        T = mi.ScalarTransform4f
    for view in (args.views or ["assembly", "head", "spindle"]):
        if args.hq:
            render(view, 2048, 256, hq=True)
        else:
            render(view, 1152 if view == "assembly" else 864, 32)
