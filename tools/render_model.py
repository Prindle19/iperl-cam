#!/usr/bin/env python3
"""Render the printed mount (and a stylized meter install scene) to PNG/GIF.

Needs numpy, pillow, trimesh (pip install numpy pillow trimesh networkx lxml).
A small z-buffer rasterizer, no OpenGL, so it runs anywhere.

    python3 tools/render_model.py            # writes hardware/images/*.png and *.gif
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
MODEL = ROOT / "hardware" / "water_meter_camera_mount.3mf"
OUT = ROOT / "hardware" / "images"

BG_TOP = np.array([246, 248, 251], float)
BG_BOT = np.array([222, 228, 236], float)


# ---------------------------------------------------------------- geometry helpers
def rot(axis: str, deg: float) -> np.ndarray:
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


class Part:
    def __init__(self, mesh: trimesh.Trimesh, color, outline=True, smooth=False):
        self.mesh = mesh
        self.color = np.array(color, float)
        self.outline = outline
        self.smooth = smooth


def load_mount() -> trimesh.Trimesh:
    return trimesh.load(MODEL, force="mesh")


def mount_installed() -> trimesh.Trimesh:
    """Flip the as-printed mount (collar on top) so the collar sits down on the meter."""
    m = load_mount().copy()
    m.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
    m.apply_translation([0, 0, -m.bounds[0][2]])
    return m


def cyl(r, h, z0=0.0, sections=64):
    c = trimesh.creation.cylinder(radius=r, height=h, sections=sections)
    c.apply_translation([0, 0, z0 + h / 2])
    return c


def cone_frustum(r0, r1, h, z0=0.0, sections=96):
    """Closed frustum from radius r0 at z0 to r1 at z0+h."""
    ang = np.linspace(0, 2 * np.pi, sections, endpoint=False)
    bot = np.c_[r0 * np.cos(ang), r0 * np.sin(ang), np.full(sections, z0)]
    top = np.c_[r1 * np.cos(ang), r1 * np.sin(ang), np.full(sections, z0 + h)]
    v = np.vstack([bot, top, [[0, 0, z0]], [[0, 0, z0 + h]]])
    f = []
    n = sections
    for i in range(n):
        j = (i + 1) % n
        f += [[i, j, n + j], [i, n + j, n + i], [2 * n, j, i], [2 * n + 1, n + i, n + j]]
    return trimesh.Trimesh(v, f, process=True)


def box(ext, center):
    b = trimesh.creation.box(extents=ext)
    b.apply_translation(center)
    return b


def meter_parts():
    """Stylized Sensus iPERL: horizontal pipe body, black bowl, white conical register."""
    parts = []
    pipe = trimesh.creation.cylinder(radius=17, height=300, sections=48)
    pipe.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))
    pipe.apply_translation([0, 0, -95])
    parts.append(Part(pipe, (176, 132, 72)))  # brass
    for x in (-150, 150):
        nut = trimesh.creation.cylinder(radius=24, height=28, sections=6)
        nut.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))
        nut.apply_translation([x * 0.62, 0, -95])
        parts.append(Part(nut, (186, 146, 84)))
    parts.append(Part(cone_frustum(40, 58, 45, z0=-125), (40, 42, 46)))       # black body
    parts.append(Part(cone_frustum(58, 51.6, 60, z0=-80), (238, 240, 242)))   # white housing
    parts.append(Part(cyl(49, 2, z0=-20), (60, 64, 70)))                      # face ring
    parts.append(Part(box((44, 14, 1.2), (0, -6, -17.4)), (176, 196, 140), outline=False))  # LCD
    return parts


def board_parts(z_top):
    """ESP32-CAM + MB stack hanging face-down under the cradle (z_top = PCB back)."""
    parts = []
    parts.append(Part(box((27, 40, 12), (0, 2, z_top - 6)), (24, 70, 140)))       # MB base
    parts.append(Part(box((27, 40, 5), (0, 2, z_top - 14.5)), (20, 20, 24)))       # ESP32-CAM
    parts.append(Part(cyl(4.5, 5, z0=z_top - 22), (12, 12, 14)))                    # lens
    return parts


# ---------------------------------------------------------------- rasterizer
class Camera:
    def __init__(self, yaw=35, pitch=24, dist=600, fov=28, target=(0, 0, 60), size=(1200, 900)):
        self.size = size
        self.f = (size[1] / 2) / math.tan(math.radians(fov / 2))
        self.target = np.array(target, float)
        y, p = math.radians(yaw), math.radians(pitch)
        self.pos = self.target + dist * np.array([math.cos(p) * math.sin(y), -math.cos(p) * math.cos(y), math.sin(p)])
        fwd = self.target - self.pos
        self.fwd = fwd / np.linalg.norm(fwd)
        up0 = np.array([0, 0, 1.0]) if abs(self.fwd[2]) < 0.99 else np.array([0, 1.0, 0])
        r = np.cross(self.fwd, up0)
        self.right = r / np.linalg.norm(r)
        self.up = np.cross(self.right, self.fwd)

    def project(self, v):
        d = v - self.pos
        x, y, depth = d @ self.right, d @ self.up, d @ self.fwd
        sx = self.size[0] / 2 + self.f * x / depth
        sy = self.size[1] / 2 - self.f * y / depth
        return np.c_[sx, sy, depth]

    def view_dir(self, v):
        d = v - self.pos
        return d / np.linalg.norm(d, axis=-1, keepdims=True)


def render(parts, cam: Camera, ss=2, light=(-0.4, -0.7, 0.9), toon=False, edges=True):
    W, H = cam.size[0] * ss, cam.size[1] * ss
    zbuf = np.full((H, W), np.inf)
    img = np.zeros((H, W, 3))
    pid = np.full((H, W), -1, np.int32)
    L = np.array(light, float)
    L /= np.linalg.norm(L)
    big = Camera.__new__(Camera)
    big.__dict__ = dict(cam.__dict__)
    big.size = (W, H)
    big.f = cam.f * ss
    for k, part in enumerate(parts):
        m = part.mesh
        P = big.project(m.vertices)
        tri = P[m.faces]
        n = m.face_normals
        centers = m.triangles_center
        vd = big.view_dir(centers)
        facing = (n * vd).sum(1)
        lam = np.clip(n @ L, 0, 1)
        if toon:
            lam = np.where(lam > 0.6, 1.0, np.where(lam > 0.25, 0.72, 0.5))
            shade = lam[:, None] * 0.85 + 0.25
        else:
            spec = np.clip(-((2 * (n @ L)[:, None] * n - L) * vd).sum(1), 0, 1) ** 24
            shade = (0.32 + 0.72 * lam)[:, None] + 0.18 * spec[:, None]
        cols = np.clip(part.color[None, :] * shade, 0, 255)
        # back faces of open shells: darken (only matters for the hood interior)
        cols[facing > 0] *= 0.55
        for t, c in zip(tri, cols):
            xs, ys = t[:, 0], t[:, 1]
            x0, x1 = max(int(xs.min()), 0), min(int(xs.max()) + 1, W - 1)
            y0, y1 = max(int(ys.min()), 0), min(int(ys.max()) + 1, H - 1)
            if x0 > x1 or y0 > y1:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = t
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-9:
                continue
            w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
            w1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
            w2 = 1 - w0 - w1
            inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not inside.any():
                continue
            z = w0 * az + w1 * bz + w2 * cz
            sub = zbuf[y0:y1 + 1, x0:x1 + 1]
            upd = inside & (z < sub)
            sub[upd] = z[upd]
            img[y0:y1 + 1, x0:x1 + 1][upd] = c
            pid[y0:y1 + 1, x0:x1 + 1][upd] = k if part.outline else -2 - k
    # background gradient
    bgmask = ~np.isfinite(zbuf)
    grad = np.linspace(0, 1, H)[:, None, None]
    bg = BG_TOP * (1 - grad) + BG_BOT * grad
    img = np.where(bgmask[..., None], np.broadcast_to(bg, img.shape), img)
    if edges:
        # silhouette and crease lines from depth and part-id discontinuities
        zf = np.where(bgmask, 1e6, zbuf)
        dz = np.zeros_like(zf)
        dz[:, 1:] = np.maximum(dz[:, 1:], np.abs(np.diff(zf, axis=1)))
        dz[1:, :] = np.maximum(dz[1:, :], np.abs(np.diff(zf, axis=0)))
        dp = np.zeros_like(zf, bool)
        dp[:, 1:] |= pid[:, 1:] != pid[:, :-1]
        dp[1:, :] |= pid[1:, :] != pid[:-1, :]
        line = (dz > 6 * ss) | dp
        line = np.asarray(Image.fromarray((line * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0
        img[line] = img[line] * 0.25 + np.array([25, 28, 34]) * 0.75
    # soft ground shadow
    out = Image.fromarray(img.astype(np.uint8)).resize(cam.size, Image.LANCZOS)
    return out


# ---------------------------------------------------------------- scenes
MOUNT_COLOR = (112, 118, 130)


def product_shots():
    m = load_mount()
    c = m.bounds.mean(0)
    shots = {
        "mount_iso.png": dict(yaw=35, pitch=22),
        "mount_top.png": dict(yaw=0, pitch=88),
        "mount_installed_orientation.png": None,
    }
    part = Part(m, MOUNT_COLOR)
    for name, kw in shots.items():
        if kw is None:
            continue
        cam = Camera(dist=400, fov=30, target=c, size=(1000, 800), **kw)
        render([part], cam).save(OUT / name)
        print("wrote", name)
    mi = mount_installed()
    cam = Camera(dist=400, fov=30, yaw=-30, pitch=18, target=mi.bounds.mean(0), size=(1000, 800))
    render([Part(mi, MOUNT_COLOR)], cam).save(OUT / "mount_installed_orientation.png")
    cam = Camera(dist=400, fov=30, yaw=20, pitch=-35, target=mi.bounds.mean(0), size=(1000, 800))
    render([Part(mi, MOUNT_COLOR)], cam).save(OUT / "mount_underside.png")
    print("wrote mount_installed_orientation.png, mount_underside.png")


def turntable(frames=36):
    m = load_mount()
    c = m.bounds.mean(0)
    part = Part(m, MOUNT_COLOR)
    imgs = []
    for i in range(frames):
        cam = Camera(dist=400, fov=30, yaw=i * 360 / frames, pitch=22, target=c, size=(560, 450))
        imgs.append(render([part], cam, ss=2).convert("P", palette=Image.ADAPTIVE, colors=128))
    imgs[0].save(OUT / "mount_turntable.gif", save_all=True, append_images=imgs[1:], duration=90, loop=0, optimize=True)
    print("wrote mount_turntable.gif")


def install_scene(exploded: bool):
    parts = meter_parts()
    mi = mount_installed()
    # seat the collar over the white housing: collar bore at z=0 of the mount
    seat = -38.0
    lift = 115.0 if exploded else 0.0
    m = mi.copy()
    m.apply_translation([0, 0, seat + lift])
    parts.append(Part(m, MOUNT_COLOR))
    top = m.bounds[1][2]
    blift = 60.0 if exploded else 0.0
    for p in board_parts(top - 2):
        mesh = p.mesh.copy()
        mesh.apply_translation([0, 0, blift])
        parts.append(Part(mesh, p.color))
    # antenna on the tab (right side, power end)
    alift = 115.0 if exploded else 0.0
    ant = cyl(4.5, 95, z0=top + 9 + alift)
    ant.apply_translation([0, -27, 0])
    parts.append(Part(cyl(4.2, 9, z0=top + alift).apply_translation([0, -27, 0]), (190, 150, 70)))
    parts.append(Part(ant, (28, 28, 30)))
    tgt = (0, 0, 55 if not exploded else 150)
    cam = Camera(dist=1300 if exploded else 800, fov=32, yaw=28, pitch=16, target=tgt,
                 size=(1100, 1400) if exploded else (1100, 1000))
    img = render(parts, cam, toon=True)
    name = "install_exploded.png" if exploded else "install_assembled.png"
    img.save(OUT / name)
    if exploded:
        def px(p):
            return tuple(cam.project(np.array([p], float))[0][:2])
        annotate(OUT / name, [
            (px((0, -27, top + alift + 60)), (720, 170), "1  Antenna", "screws onto the RP-SMA tab"),
            (px((13, 2, top + blift - 8)), (720, 390), "2  ESP32-CAM + MB", "face-down in the cradle, SD card in"),
            (px((40, 0, seat + lift + 70)), (720, 640), "3  Printed hood", "slides over the meter's register"),
            (px((50, 0, -40)), (720, 960), "4  Sensus iPERL", "lid off, LCD under the camera"),
        ])
    print("wrote", name)
    return img, cam


def annotate(path: Path, labels):
    im = Image.open(path).convert("RGB")
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 30)
        small = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 22)
    except OSError:
        font = small = ImageFont.load_default()
    for (x, y), (tx, ty), title, sub in labels:
        d.line([(x, y), (tx, ty)], fill=(220, 80, 40), width=4)
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=(220, 80, 40))
        d.text((tx + 8, ty - 30), title, fill=(25, 28, 34), font=font)
        if sub:
            d.text((tx + 8, ty + 4), sub, fill=(70, 76, 86), font=small)
    im.save(path)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    product_shots()
    install_scene(True)
    install_scene(False)
    turntable()
