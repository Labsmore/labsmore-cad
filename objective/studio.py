"""Studio renders from the tessellated FreeCAD parts; no source photos as textures."""
import argparse
import os
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace

import mitsuba as mi
import numpy as np
import pyoidn
import trimesh
from PIL import Image


def views_for(layout):
    # Azimuth, elevation, roll, image width in mm, image dimensions.
    if hasattr(layout, "VIEWS"):
        return layout.VIEWS
    shorter = 75 - layout.LENGTH
    return {
        "front": (1, -36, -34, 91-0.72*shorter, (2304, 2304)),
        "profile": (0, 8 if shorter else 12, 0, 74-0.82*shorter, (1920, 2560)),
        "mount": (174 if layout.MAG == 5 else 150, 34 if shorter else 28, 41,
                  97-0.78*shorter, (2304, 2304)),
    }


def rgb(values):
    return {"type": "rgb", "value": values}


def finish(name, layout):
    if name == "glass":
        reflection = {5: [0.33, 0.65, 0.76], 10: [0.75, 0.62, 0.92], 20: [0.46, 0.61, 0.93]}
        return {"type": "dielectric", "int_ior": 1.57,
                "specular_reflectance": rgb(getattr(layout, "GLASS_REFLECTION", reflection[layout.MAG])),
                "specular_transmittance": rgb([0.958, 0.98, 0.996])}
    if name == "coating":
        tint = {5: [0.014, 0.046, 0.058], 10: [0.083, 0.06, 0.105], 20: [0.054, 0.045, 0.128]}
        return {"type": "roughconductor", "alpha": 0.062, "material": "none",
                "specular_reflectance": rgb(getattr(layout, "COATING", tint[layout.MAG]))}
    if name == "chrome":
        return {"type": "roughconductor", "distribution": "ggx", "material": "none",
                "alpha": 0.063, "specular_reflectance": rgb([0.69, 0.734, 0.767])}
    if name == "satin" or (name == "brass" and getattr(layout, "TURNED_BRASS", False)):
        # Fine circumferential machining texture. The line component is shared
        # across the circumference; the grain component varies locally.
        rng = np.random.default_rng(20)
        lines = rng.normal(0, 0.012, (2048, 1))
        grain = rng.normal(0, 0.018, (2048, 512))
        if name == "brass":
            tint = (1 + 3*lines + grain)[:, :, None] * np.array([0.89, 0.644, 0.318])
        else:
            tint = (1 + lines + grain)[:, :, None] * np.array([0.72, 0.743, 0.764])
        return {"type": "roughconductor", "distribution": "ggx", "material": "none",
                "alpha": 0.12 if name == "brass" else 0.092, "specular_reflectance": {
                    "type": "bitmap", "bitmap": mi.Bitmap(tint.astype("f")), "raw": True}}
    if name == "brass":
        return {"type": "roughconductor", "material": "none", "alpha": 0.17,
                "specular_reflectance": rgb([0.89, 0.55, 0.235])}
    plastics = {
        "anodized": ([0.021, 0.025, 0.032], 0.235, 1.62),
        "graphite": ([0.044, 0.049, 0.055], 0.32, 1.55),
        "oxide": ([0.007, 0.008, 0.010], 0.19, 1.52),
        "blue": ([0.003, 0.122, 0.49], 0.20, 1.46),
        "white": ([0.79, 0.84, 0.9], 0.34, 1.36),
        "diffuser": ([0.56, 0.66, 0.68], 0.33, 1.49),
        "red": ([0.62, 0.008, 0.031], 0.22, 1.42),
        "yellow": ([0.95, 0.57, 0.003], 0.2, 1.43),
        "green": ([0.005, 0.202, 0.044], 0.17, 1.43),
        "emerald": ([0.002, 0.247, 0.112], 0.12, 1.48),
        "black": ([0.014, 0.016, 0.02], 0.29, 1.49),
        "matte": ([0.005, 0.006, 0.009], 0.42, 1.24),
        "ink": ([0.008, 0.008, 0.011], 0.34, 1.25),
    }
    plastics.update(getattr(layout, "SURFACES", {}))
    color, alpha, ior = plastics[name]
    return {"type": "roughplastic", "int_ior": ior, "alpha": alpha,
            "diffuse_reflectance": rgb(color)}


def meshes(layout, placement=None):
    groups = {}
    for path in sorted((layout.OUT / "meshes").glob("*.stl")):
        material = path.stem.split("-")[0]
        groups.setdefault(material, []).append(trimesh.load_mesh(path))
    if not groups:
        raise SystemExit(f"No meshes in {layout.OUT}; build the objective first")
    result = {}
    for name, parts in groups.items():
        geo = trimesh.graph.smooth_shade(trimesh.util.concatenate(parts),
                                         angle=np.radians(24), facet_minarea=None)
        props = mi.Properties()
        props["bsdf"] = mi.load_dict(finish(name, layout))
        textured = name == "satin" or (name == "brass" and getattr(layout, "TURNED_BRASS", False))
        mesh = mi.Mesh(name, len(geo.vertices), len(geo.faces), props,
                       has_vertex_normals=True, has_vertex_texcoords=textured)
        buf = mi.traverse(mesh)
        buf["faces"] = geo.faces.astype("uint32").ravel()
        if textured:
            x, y, z = geo.vertices.T
            # On a turned ring, tool marks follow radius on the faces and Z on the rim.
            station = z + np.hypot(x, y) if name == "brass" else z
            buf["vertex_texcoords"] = np.column_stack(((x+0.6*y)/13, station/55)).astype("f").ravel()
        if placement is not None:
            geo.apply_transform(placement)
        buf["vertex_positions"] = geo.vertices.astype("f").ravel()
        buf["vertex_normals"] = geo.vertex_normals.astype("f").ravel()
        buf.update()
        result[name] = mesh
    return result


def studio(azimuth, layout):
    """A photographic tent with strip boxes, flags and an overhead diffuser."""
    longitude = np.arange(1536)[None, :]*360/1536
    latitude = 90 - np.arange(768)[:, None]*180/768
    light = np.zeros((768, 1536, 3), dtype="f") + [0.035, 0.042, 0.057]

    def panel(az, el, half_w, half_h, intensity, color=(1, 1, 1), power=6):
        x = ((longitude-180+azimuth+az+180) % 360 - 180)/half_w
        y = (latitude-el)/half_h
        mask = np.exp(-(x**power + y**power))
        light[:] += intensity * mask[:, :, None] * np.array(color)

    panel(-44, 8, 32, 55, 1.58, (1, 0.98, 0.94), 4)
    panel(10, 0, 31, 62, 0.46, (0.96, 0.99, 1.0), 2)
    panel(66, 12, 13, 52, 2.28, (0.91, 0.96, 1))
    panel(119, 0, 16, 64, 0.65, (0.76, 0.89, 1))
    panel(-141, 9, 10, 54, 3.2, (0.80, 0.91, 1))
    panel(0, 80, 195, 12, 1.42)
    panel(-51, -59, 27, 11, 3.6, (1, 0.93, 0.94))
    panel(42, -47, 13, 21, 1.86, (0.68, 0.82, 1))
    if layout.MAG in (5, 10):
        # The shallow front surfaces reflect a strip from behind the nose.
        panel(157, -50, 16, 7, 3.5, (0.91, 0.96, 1))
    for spec in getattr(layout, "EXTRA_PANELS", ()):
        panel(*spec)
    return {"type": "envmap", "bitmap": mi.Bitmap(light.astype("f")),
            "to_world": mi.ScalarTransform4f.rotate([1, 0, 0], 90)}


def scene_for(view, objects, w, h, layout):
    az, el, roll, width, _ = views_for(layout)[view]
    a, b, r = np.radians([az, el, roll])
    direction = np.array([np.sin(a)*np.cos(b), -np.cos(a)*np.cos(b), np.sin(b)])
    right = np.array([np.cos(a), np.sin(a), 0])
    up = np.cross(direction, right)*np.cos(r) + right*np.sin(r)
    shorter = 75 - layout.LENGTH
    default_focus = (0, 0, getattr(layout, "FOCUS_Z", -35.4+shorter/2))
    focus = np.array(getattr(layout, "FOCUS", {}).get(view, default_focus))
    distance = getattr(layout, "CAMERA_DISTANCE", 320)
    transform = mi.ScalarTransform4f
    scene = {"type": "scene", **objects, "tent": studio(az, layout),
             "integrator": {"type": "aov", "aovs": "albedo:albedo,normal:sh_normal",
                            "image": {"type": "path", "max_depth": 10, "hide_emitters": True}},
             "sensor": {"type": "perspective", "fov_axis": "x",
                        "fov": np.degrees(2*np.arctan(width/(2*distance))),
                        "to_world": transform.look_at(origin=focus+direction*distance, target=focus, up=up),
                        "film": {"type": "hdrfilm", "width": w, "height": h,
                                 "pixel_format": "rgba", "filter": {"type": "box"}}}}
    if view in ("profile", "lineup"):
        # At low elevations the top rays are almost parallel to the floor.
        floor_size = 25000 if shorter or view == "lineup" else 5000
        alpha, color = (0.29, [0.245, 0.275, 0.32])
        if view == "lineup":
            alpha, color = 0.13, [0.021, 0.029, 0.048]
        scene["floor"] = {"type": "rectangle",
                          "to_world": transform.translate([0, 0, -layout.LENGTH-0.01]) @ transform.scale(floor_size),
                          "bsdf": {"type": "roughplastic", "alpha": alpha,
                                   "diffuse_reflectance": rgb(color)}}
    if view == "profile":
        for i, (pos, width, power) in enumerate([
                ([-72, -92, -20], 42, [2.4, 2.35, 2.3]),
                ([98, -34, -20], 13, [2.1, 2.35, 2.65])]):
            scene[f"strip{i}"] = {
                "type": "rectangle",
                "to_world": transform.look_at(origin=pos, target=[0, 0, -20], up=[0, 0, 1])
                            @ transform.scale([width, 55, 1]),
                "emitter": {"type": "area", "radiance": rgb(power)}}
    return mi.load_dict(scene)


def render(view, objects, draft, samples, layout):
    import drjit as dr
    w, h = views_for(layout)[view][-1]
    if draft:
        w, h = w//3, h//3
    scene = scene_for(view, objects, w, h, layout)
    params = mi.traverse(scene.sensors()[0])
    pixels = np.zeros((h, w, 10), dtype="f")
    tile = 384
    seed = 0
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            sx, sy = min(w-x, tile), min(h-y, tile)
            params["film.crop_size"] = [sx, sy]
            params["film.crop_offset"] = [x, y]
            params.update()
            total = 0
            for i in range(0, samples, 8):
                count = min(8, samples-i)
                total = total + mi.render(scene, spp=count, seed=seed)*count
                dr.eval(total)
                seed += 1
            pixels[y:y+sy, x:x+sx] = np.asarray(total/samples)
        print(f"{view}: {min(h,y+tile)}/{h}", flush=True)
    # Composite over a seamless sweep without baking the studio panels into it.
    u, v = np.ogrid[0:1:complex(h), 0:1:complex(w)]
    glow = np.exp(-((u-0.32)**2 + (v-0.33)**2)*2.8)
    bg = (0.006+0.093*glow[:, :, None]) * np.array([0.53, 0.70, 1.0])
    filtered = pyoidn.denoise(pixels[:, :, :3], pixels[:, :, 4:7], pixels[:, :, 7:10],
                              clean_aux=True, hdr=True)
    linear = np.maximum(0, filtered) + bg*(1-pixels[:, :, 3:4])
    display = (1-np.exp(-linear*1.31))**(1/2.2)
    folder = layout.OUT / ("drafts" if draft else "renders")
    folder.mkdir(exist_ok=True)
    Image.fromarray(np.uint8(np.clip(display*255+0.5, 0, 255))).save(folder / (view+".png"))


def lineup(projects):
    """Keep the native mm scale, stand each nose on the floor and aim its label at the lens."""
    out = Path(os.environ.get("PROVER_OUT") or "out") / "objective"
    stage = SimpleNamespace(
        OUT=out, LENGTH=75, MAG=None, CAMERA_DISTANCE=640,
        VIEWS={"lineup": (0, 10, 0, 182, (3840, 2160))},
        EXTRA_PANELS=(
            (-44, 0, 18, 55, 1.85, (1, 0.98, 0.95)),
            (64, 5, 8, 48, 3.4, (0.84, 0.94, 1)),
            (180, 8, 8, 6, 0.27, (0.59, 0.77, 1), 2),
        ))
    camera_y = stage.CAMERA_DISTANCE * np.cos(np.radians(stage.VIEWS["lineup"][1]))
    objects = {}
    for i, (project, x) in enumerate(zip(projects, (-60, -18, 24, 62))):
        part = SimpleNamespace(**run_path(str(project / "layout.py")))
        placement = trimesh.transformations.rotation_matrix(np.arctan2(-x, camera_y), [0, 0, 1])
        placement[:3, 3] = [x, 0, part.LENGTH-stage.LENGTH]
        for name, mesh in meshes(part, placement).items():
            objects[f"obj{i}_{name}"] = mesh
    return stage, objects


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("views", nargs="*")
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--samples", type=int)
    parser.add_argument("--cpu", action="store_true")
    parser.add_argument("--lineup", nargs=4, type=Path, metavar="PROJECT")
    args = parser.parse_args()
    mi.set_variant("llvm_ad_rgb" if args.cpu else "cuda_ad_rgb")
    if args.lineup:
        layout, geometry = lineup(args.lineup)
    else:
        import layout
        geometry = meshes(layout)
    for view in args.views or views_for(layout):
        render(view, geometry, args.draft, args.samples or (16 if args.draft else 64), layout)
