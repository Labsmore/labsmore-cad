"""Render the saved, visible FreeCAD solids; no independently drawn geometry.

Run make render or make render-hq VIEWS=assembly from the repository root.
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
import xml.etree.ElementTree as ET
import zipfile

import mitsuba as mi
import numpy as np
import pyoidn
from PIL import Image

from layout import REPO, OUTPUT, SCOPE, CHASSIS, DOC

sys.path.insert(0, str(REPO / "objective"))
mi.set_variant("llvm_ad_rgb")
T = mi.ScalarTransform4f


def geometry(spindle, hq=False):
    # Write binary arrays one feature at a time. JSON triples for the detailed
    # objective, stage and screws used several GB of redundant temporary data.
    script = """
import FreeCAD, Part, build, sys, numpy as np
doc = FreeCAD.openDocument(sys.argv[1])
doc.Controls.Tool = int(sys.argv[2])
doc.recompute()
with open(sys.argv[4], "wb") as out:
    for o, shape in build.walk(doc):
        tolerance = float(sys.argv[3])
        if o.Name.startswith(("Adjuster", "Springs", "Base", "Platform", "Tilt", "Ball")):
            tolerance = max(tolerance, .06)
        points, faces = shape.tessellate(tolerance)
        np.save(out, o.Name)
        np.save(out, np.array([list(p) for p in points], dtype="f"))
        np.save(out, np.array(faces, dtype="i"))
"""
    with tempfile.TemporaryDirectory(dir=OUTPUT) as tmp, zipfile.ZipFile(DOC) as z:
        path = Path(tmp) / "scene.npy"
        subprocess.run([
            "flatpak", "run", "--env=PYTHONPATH=/app/freecad/lib", "--command=python",
            f"--filesystem={REPO}:ro", f"--filesystem={OUTPUT}:ro", f"--filesystem={tmp}",
            "org.freecad.FreeCAD", "-B", "-c", script, str(DOC), str(int(spindle)),
            "0.012" if hq else "0.065", str(path)], cwd=REPO / SCOPE / "src", check=True)
        views = ET.fromstring(z.read("GuiDocument.xml"))
        with path.open("rb") as stream:
            while stream.peek(1):
                name = str(np.load(stream))
                node = views.find(f".//ViewProvider[@name='{name}']//Property[@name='ShapeAppearance']/MaterialList")
                rgb = z.read(node.attrib["file"])[9:12][::-1]
                yield name, np.load(stream), np.load(stream), np.array(list(rgb))/255


STUDIO = SimpleNamespace(MAG=5, EXTRA_PANELS=(
    (-80, 14, 13, 60, 1.45, (.75, .86, 1)), (150, 25, 10, 50, 2.7, (.88, .95, 1)),
    (-20, 70, 110, 15, 1.22), (6, 24, 37, 32, .46), (160, 34, 55, 23, .64)))
OPTICAL_FINISHES = {
    "30343b": "anodized", "40444a": "graphite", "25262a": "black", "0e1016": "matte",
    "c6c9cc": "satin", "d3dbe0": "chrome", "17191c": "oxide", "0065b5": "blue",
    "d3a359": "brass", "e0e6eb": "white", "c9d6d7": "diffuser", "c51e39": "red",
    "405778": "glass", "29294b": "coating", "18181c": "ink",
}


def material(code, color, hq):
    if code == "cce0ec":
        return {"type": "blendbsdf", "weight": .82, "bsdf_1": {"type": "null"},
                "bsdf_0": {"type": "roughplastic", "alpha": .26,
                           "diffuse_reflectance": {"type": "rgb", "value": [.57, .73, .8]}}}
    if hq:
        import studio
        if code in OPTICAL_FINISHES:
            return studio.finish(OPTICAL_FINISHES[code], STUDIO)
        metals = {"aebbc7": (.19, [.44, .50, .56]), "c3cbd1": (.39, [.68, .71, .74]),
                  "abaeb2": (.25, [.58, .59, .61]), "646c74": (.16, [.34, .38, .40]),
                  "e5a333": (.27, [.96, .48, .08]), "b28a48": (.18, [.71, .46, .17]),
                  "2184a7": (.33, [.054, .32, .48])}
        if code in metals:
            alpha, reflectance = metals[code]
            return {"type": "roughconductor", "material": "none", "alpha": alpha,
                    "distribution": "ggx" if code == "2184a7" else "beckmann",
                    "specular_reflectance": studio.rgb(reflectance)}
    return {"type": "roughplastic", "alpha": .24 if hq else .28,
            "diffuse_reflectance": {"type": "rgb", "value": color**2.25}}


def mesh(name, vertices, faces, color, hq=False, smooth=False):
    if smooth:
        import trimesh
        # Split sharp creases before computing normals, so bores and barrel
        # walls look round without rounding over the adjoining machined faces.
        source = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)
        shaded = trimesh.graph.smooth_shade(source, angle=np.radians(22), facet_minarea=None)
        vertices, faces = shaded.vertices, shaded.faces
    props = mi.Properties()
    code = bytes((color*255).round().astype("uint8")).hex()
    textured = hq and code == "c6c9cc"
    props["bsdf"] = mi.load_dict(material(code, color, hq))
    obj = mi.Mesh(name, len(vertices), len(faces), props, has_vertex_normals=smooth,
                  has_vertex_texcoords=textured)
    params = mi.traverse(obj)
    params["vertex_positions"] = vertices.astype(np.float32).ravel()
    params["faces"] = faces.astype(np.uint32).ravel()
    if textured:
        x, y, z = vertices.T
        params["vertex_texcoords"] = np.column_stack(((x+.6*y)/13, z/55)).astype("f").ravel()
    if smooth:
        params["vertex_normals"] = shaded.vertex_normals.astype(np.float32).ravel()
    params.update()
    return obj


def tiled_render(scene, size, height, samples):
    """Accumulate independent samples in bounded batches, then denoise once."""
    import drjit as dr
    tile = 256
    batch = 4
    assert size % tile == samples % batch == 0
    sensor = mi.traverse(scene.sensors()[0])
    pixels = np.empty((height, size, 9), dtype=np.float32)
    for y in range(0, height, tile):
        rows = min(tile, height-y)
        for x in range(0, size, tile):
            sensor["film.crop_size"] = [tile, rows]
            sensor["film.crop_offset"] = [x, y]
            sensor.update()
            total = 0
            for i in range(0, samples, batch):
                seed = 1 + (x+y*size)//tile*200 + i
                total = total + mi.render(scene, spp=batch, seed=seed)
                dr.eval(total)
            pixels[y:y+rows, x:x+tile] = np.asarray(total * (batch/samples))
        print(f"Rendered {y+rows}/{height} rows at {samples} spp", flush=True)
    return pixels


def render(view, size, samples, hq=False):
    az, el, focus, width = {
        "assembly": (24, 23, [9, 0, 130], 589),
        "front": (0, 8, [14, 0, 174], 486),
        "head": (-52, 20, [13, 46, 229], 348),
        "illuminator": (23, 18, [36, 0, 267], 124),
        "objective": (8, 6, [1, 0, 141], 103),
        "rear": (161, 16, [10, 26, 166], 528),
        "controller": (160, 12, [102, 152, 172], 217),
        "carriage": (-67, 26, [0, 69, 211], 239),
        "controls": (64, 17, [179, 100, 155], 218),
        "spindle": (32, 35, [0, 32, 188], 254),
    }[view]
    height = size*2//3 if view == "controller" else size
    a, b = np.radians([az, el])
    direction = np.array([np.sin(a)*np.cos(b), -np.cos(a)*np.cos(b), np.sin(b)])
    eye = focus + direction * width * 4.5
    # Keep the floor in frame along the low front sightline.
    floor_extent = 20000 if view == "front" else 8000
    scene = {
        "type": "scene",
        "integrator": {"type": "aov", "aovs": "albedo:albedo,normal:geo_normal",
                       "image": {"type": "path", "max_depth": 4}},
        "sensor": {"type": "perspective", "fov": np.degrees(2*np.arctan(1/9)), "fov_axis": "x",
                   # The right-side close-up looks through the back of the fill panel.
                   "near_clip": 550 if view == "controls" else 0.01,
                   "to_world": T.look_at(origin=eye, target=focus, up=[0, 0, 1]),
                   "film": {"type": "hdrfilm", "width": size, "height": height,
                            "filter": {"type": "gaussian"}}},
        "ambient": {"type": "constant", "radiance": {"type": "rgb", "value": 0.61}},
        "floor": {"type": "rectangle", "to_world": T.translate([0, 0, -6.01]) @ T.scale(floor_extent),
                  "bsdf": {"type": "diffuse", "reflectance": {"type": "rgb", "value": [0.62, 0.65, 0.68]}}},
    }
    panels = [([-420, -560, 840], 410, 4.5),
              ([680, -240, 530], 350, 2.1),
              ([80, 560, 830], 320, 3.9)]
    for i, (pos, radius, power) in enumerate([] if hq else panels):
        scene[f"panel{i}"] = {
            "type": "rectangle",
            "to_world": T.look_at(origin=pos, target=[0, 0, 100], up=[0, 0, 1]) @ T.scale(radius),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": power}}}
    if hq:
        import studio
        del scene["ambient"]
        scene["light"] = studio.studio(az, STUDIO)
        scene["floor"]["bsdf"] = {"type": "roughplastic", "alpha": .36,
                                  "diffuse_reflectance": studio.rgb([.68, .725, .79])}
        scene["integrator"]["image"]["rr_depth"] = 3
        scene["integrator"]["aovs"] = "albedo:albedo,normal:sh_normal"
        scene["sensor"]["film"]["filter"] = {"type": "box"}
        scene["sensor"]["sampler"] = {"type": "multijitter", "sample_count": 4}
    # Batch same-colour solids without welding edges at part boundaries.
    batches = {}
    for name, vertices, faces, color in geometry(view == "spindle", hq):
        verts, tris = batches.setdefault((tuple(color), hq and len(faces) < 110000), ([], []))
        tris.append(faces + sum(map(len, verts)))
        verts.append(vertices)
    for i, ((color, smooth), (verts, tris)) in enumerate(batches.items()):
        name = f"material{i}"
        scene[name] = mesh(name, np.concatenate(verts), np.concatenate(tris), np.array(color), hq, smooth)
    del batches
    scene = mi.load_dict(scene)
    pixels = tiled_render(scene, size, height, samples) if hq else np.asarray(mi.render(scene, spp=samples))
    filtered = pyoidn.denoise(pixels[:, :, :3], pixels[:, :, 3:6], pixels[:, :, 6:9],
                              clean_aux=True, hdr=True)
    mapped = 1-np.exp(-np.maximum(0, filtered)*1.38) if hq else np.clip(filtered*.92, 0, 1)
    rgb = mapped**(1/2.2)
    if not np.isfinite(rgb).all() or rgb.std() < .01:
        raise ValueError(f"No usable image for {view}")
    suffix = "-hq.png" if hq else ".png"
    component = CHASSIS if view in ("controls", "spindle") else SCOPE
    destination = OUTPUT / component / "renders"
    destination.mkdir(parents=True, exist_ok=True)
    Image.fromarray((rgb*255+.5).astype(np.uint8)).save(destination / (view + suffix))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gpu", action="store_true")
    parser.add_argument("--hq", action="store_true")
    parser.add_argument("--samples", type=int)
    parser.add_argument("--size", type=int)
    parser.add_argument("views", nargs="*")
    args = parser.parse_args()
    if any(value is not None and value < 1 for value in (args.size, args.samples)):
        parser.error("Size and samples must be positive")
    if args.hq and ((args.size or 2048) % 256 or (args.samples or 256) % 4):
        parser.error("HQ size must be a multiple of 256 and samples a multiple of 4")
    if not DOC.is_file():
        parser.error(f"Missing {DOC}; run 'make cad' first")
    if args.gpu:
        mi.set_variant("cuda_ad_rgb")
        T = mi.ScalarTransform4f
    for view in (args.views or ["assembly", "head", "spindle"]):
        if args.hq:
            render(view, args.size or 2048, args.samples or 256, hq=True)
        else:
            render(view, args.size or (1152 if view == "assembly" else 864), args.samples or 32)
