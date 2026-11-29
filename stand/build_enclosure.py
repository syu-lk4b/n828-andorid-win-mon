"""Closed desktop enclosure for the AMOI N828 (landscape), exported as STL.

The phone drops into the box from the back, face down against a fixed front
plate whose window shows only the display. A back door slides in sideways
along grooves, clicks into place, and presses the phone forward with two
ribs, so the phone stays put in any orientation. Positions of the screen,
ports and camera come from photos of the phone (front, back, top edge).

Parts, all in print orientation and without supports:
  n828_case_body.stl   front face down
  n828_case_door.stl   outer face down
  n828_fit_test.stl    first 6 mm of the body, to check size and window
                       position before the full print
"""
from __future__ import annotations

import argparse
import logging
import struct
from dataclasses import dataclass
from pathlib import Path

import manifold3d as m
import numpy as np

log = logging.getLogger("enclosure")

EPS = 0.01
FIT_TEST_DEPTH = 6.0


@dataclass(frozen=True)
class Params:
    # Phone, landscape, measured with calipers. Public specs disagree
    # (132 x 67 x 10.8 vs 145 x 72.8 x 9.3); the 4.5" qHD panel fits the first.
    phone_len: float = 132.0
    phone_hgt: float = 67.0
    phone_thk: float = 10.8
    clr: float = 0.4              # play around the phone on each side

    # Visible display area, measured from the phone's left end and top edge.
    # 4.5" 960x540 panel (99.6 x 56.0 mm); shifted right toward the USB/earpiece
    # end so the display near the data port is completely clear.
    screen_w: float = 99.6
    screen_h: float = 56.0
    screen_left: float = 20.5
    screen_top: float = 5.5
    window_margin: float = 1.5    # extra opening around the display
    window_chamfer: float = 1.2

    wall: float = 2.5
    front_thk: float = 2.0
    depth: float = 28.0
    outer_r: float = 4.0
    lean: float = 0.0             # >0 adds a wedge foot that tilts the screen back

    # Earpiece end (right end in landscape): from the top-edge photo, the
    # micro-USB sits near the middle and a long button lower down. Slots are
    # sized for the plug's overmold and run most of the phone's thickness,
    # because the port's depth position could not be read off the photo.
    usb_from_top: float = 32.0
    usb_w: float = 13.0
    power_from_top: float | None = 47.0
    power_w: float = 12.0
    port_y_margin: float = 1.0    # slot starts this far behind the front plate

    # Holes, (x from phone's left end as seen from the front, z from the
    # phone's top, diameter).
    # Front camera in the top-right corner of the front face (landscape).
    front_cam: tuple[float, float, float] | None = (125.5, 11.5, 5.0)
    # Rear camera + LED flash on the back (right end in landscape, lower part):
    # camera lens at (116.0, 50.0) and flash beside it toward center at (116.0, 40.5).
    rear_cam: tuple[float, float, float] | None = (116.0, 50.0, 10.0)
    rear_flash: tuple[float, float, float] | None = (116.0, 40.5, 8.0)
    cam_half_fov: float = 33.0    # cone half-angle, a bit over the lens's
    cam_gap: float = 1.5          # tube end to phone back; the lens has a raised chrome ring
    cam_wall: float = 1.6

    # Back door sliding in grooves from the left end.
    door_thk: float = 2.0
    door_play: float = 0.3        # groove width minus door thickness
    groove_depth: float = 1.6     # how far the door edges sit inside the walls
    back_lip: float = 1.2         # wall material behind the door
    rib_w: float = 3.0
    rib_gap: float = 0.3          # rib clearance to the phone's back
    detent_d: float = 3.0
    detent_h: float = 0.3         # interference with the back lip is what clicks

    @property
    def inner_len(self) -> float:
        return self.phone_len + 2 * self.clr

    @property
    def inner_hgt(self) -> float:
        return self.phone_hgt + 2 * self.clr

    @property
    def outer_len(self) -> float:
        return self.inner_len + 2 * self.wall

    @property
    def outer_hgt(self) -> float:
        return self.inner_hgt + 2 * self.wall

    @property
    def door_y(self) -> float:
        """Depth of the door's inner face."""
        return self.depth - self.back_lip - self.door_thk - self.door_play / 2

    @property
    def phone_back_y(self) -> float:
        return self.front_thk + self.phone_thk


# Upright frame: x = right as seen from the front, y = depth (0 = front face,
# + toward the back), z = up; the box is centred on x = z = 0.

def rrect(w: float, h: float, r: float) -> m.CrossSection:
    """Rounded rectangle centred on the origin, in the (x, z) plane."""
    r = min(r, w / 2 - EPS, h / 2 - EPS)
    if r <= 0:
        return m.CrossSection.square([w, h], center=True)
    return (m.CrossSection.square([w - 2 * r, h - 2 * r], center=True)
            .offset(r, m.JoinType.Round, circular_segments=48))


def yslab(cs: m.CrossSection, y0: float, y1: float) -> m.Manifold:
    """Extrude an (x, z) outline between depths y0 and y1."""
    return m.Manifold.extrude(cs, y1 - y0).translate([0, 0, -y1]).rotate([90, 0, 0])


def box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> m.Manifold:
    return m.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def phone_xz(p: Params, from_left: float, from_top: float) -> tuple[float, float]:
    """Point on the phone face, measured from its left end and top edge."""
    return -p.phone_len / 2 + from_left, p.phone_hgt / 2 - from_top


def hole_y(p: Params, spec: tuple[float, float, float], y0: float, y1: float) -> m.Manifold:
    x, z = phone_xz(p, spec[0], spec[1])
    r = spec[2] / 2
    c = min(0.8, r * 0.4)
    flare = m.Manifold.batch_hull([
        yslab(m.CrossSection.circle(r + c, 32).translate([x, z]), -1, 0),
        yslab(m.CrossSection.circle(r, 32).translate([x, z]), c, c + EPS),
    ])
    return flare + yslab(m.CrossSection.circle(r, 32).translate([x, z]), c - EPS, y1)


def screen_window(p: Params) -> m.Manifold:
    cx, _ = phone_xz(p, p.screen_left + p.screen_w / 2, 0)
    _, cz = phone_xz(p, 0, p.screen_top + p.screen_h / 2)
    w = p.screen_w + 2 * p.window_margin
    h = p.screen_h + 2 * p.window_margin
    c = p.window_chamfer
    # Hull of a wider outline on the front face and the plain window c mm in
    # gives the chamfered edge; the straight part runs on through the plate.
    flare = m.Manifold.batch_hull([yslab(rrect(w + 2 * c, h + 2 * c, 1.5 + c), -1, 0),
                                   yslab(rrect(w, h, 1.5), c, c + EPS)])
    win = flare + yslab(rrect(w, h, 1.5), c - EPS, p.front_thk + 1)
    return win.translate([cx, 0, cz])


def body_upright(p: Params) -> m.Manifold:
    shell = yslab(rrect(p.outer_len, p.outer_hgt, p.outer_r), 0, p.depth)
    cavity = yslab(rrect(p.inner_len, p.inner_hgt, 2.0), p.front_thk, p.depth + 1)

    xl, xr = -p.outer_len / 2, p.outer_len / 2
    gz = p.inner_hgt / 2 + p.groove_depth
    gy0 = p.door_y - p.door_play / 2
    gy1 = p.depth - p.back_lip
    grooves = box(xl - 1, p.inner_len / 2, gy0, gy1, -gz, gz)
    # Behind the phone the left wall is part of the door: open it so the door
    # and its ribs can slide in from the left.
    door_slot = (box(xl - 1, -p.inner_len / 2 + EPS, gy0, gy1, -gz, gz)
                 + box(xl - 1, -p.inner_len / 2 + EPS, p.phone_back_y, gy0 + EPS,
                       -p.inner_hgt / 2, p.inner_hgt / 2))

    port_y0 = p.front_thk + p.port_y_margin
    port_y1 = p.phone_back_y + 1.5
    ports = m.Manifold()
    for from_top, width in ((p.usb_from_top, p.usb_w), (p.power_from_top, p.power_w)):
        if from_top is None:
            continue
        z = p.phone_hgt / 2 - from_top
        ports += box(xr - p.wall - 1, xr + 1, port_y0, port_y1, z - width / 2, z + width / 2)

    # Detent dimples in the back lip, just inside the left end.
    dimples = m.Manifold()
    for sign in (1, -1):
        dimples += (m.Manifold.cylinder(p.back_lip + 1, p.detent_d / 2 + 0.2, circular_segments=24)
                    .rotate([-90, 0, 0])
                    .translate([-p.inner_len / 2 + 8, gy1 - 0.5, sign * (p.inner_hgt / 2 + p.groove_depth / 2)]))

    cut = cavity + screen_window(p) + grooves + door_slot + ports + dimples
    if p.front_cam:
        cut += hole_y(p, p.front_cam, -1, p.front_thk + 1)
    return shell - cut


def door_upright(p: Params) -> m.Manifold:
    xl = -p.outer_len / 2
    gz = p.inner_hgt / 2 + p.groove_depth - p.door_play / 2
    y0, y1 = p.door_y, p.door_y + p.door_thk
    door = box(xl + EPS, p.inner_len / 2 - p.door_play, y0, y1, -gz, gz)
    # End block that becomes the left wall behind the phone.
    end_z = p.inner_hgt / 2 - p.door_play / 2
    door += box(xl + EPS, -p.inner_len / 2 - p.door_play, p.phone_back_y + p.door_play,
                y0 + EPS, -end_z, end_z)

    # Ribs keep the phone against the front plate. They lead the door in, so
    # their right ends are chamfered to ride over the phone's back edge.
    rib_x0 = -p.inner_len / 2 - p.door_play
    rib_x1 = p.inner_len / 2 - 6
    rib_front = p.phone_back_y + p.rib_gap
    ribs = m.Manifold()
    for z in (-p.inner_hgt / 4, p.inner_hgt / 4):
        zz = (z - p.rib_w / 2, z + p.rib_w / 2)
        ribs += m.Manifold.batch_hull([
            box(rib_x0, rib_x1 - 4, rib_front, y0 + EPS, *zz),
            box(rib_x0, rib_x1, y0 - 0.5, y0 + EPS, *zz),
        ])
    if p.rear_cam:
        keep_parts = []
        for spec in (p.rear_cam, p.rear_flash):
            if spec is None:
                continue
            cx, cz, _, r1, _, _ = cam_geometry(p, spec)
            keep_parts.append(
                m.Manifold.cylinder(p.depth, r1 + p.cam_wall + 1.0, circular_segments=64)
                .rotate([-90, 0, 0]).translate([cx, 0, cz])
            )
        ribs -= m.Manifold.batch_hull(keep_parts)
    door += ribs

    for sign in (1, -1):
        door += (m.Manifold.cylinder(p.detent_h, p.detent_d / 2, circular_segments=24)
                 .rotate([-90, 0, 0])
                 .translate([-p.inner_len / 2 + 8, y1 - EPS, sign * (p.inner_hgt / 2 + p.groove_depth / 2)]))

    # Finger grip at the left end for sliding the door out.
    grip = m.Manifold()
    for i in range(4):
        grip += box(xl + 3 + i * 2.5, xl + 4.2 + i * 2.5, y1 - 0.6, y1 + 1, -12, 12)
    door -= grip
    if p.rear_cam:
        door = rear_cam_tube(p, door)
    return door


def cam_geometry(
    p: Params, spec: tuple[float, float, float] | None = None
) -> tuple[float, float, float, float, float, float]:
    """Lens centre (x, z), cone radii at the lens and outside, lens depth, length."""
    target = spec or p.rear_cam
    assert target is not None
    x, z = phone_xz(p, target[0], target[1])
    y_lens = p.phone_back_y + p.cam_gap
    length = p.door_y + p.door_thk - y_lens
    r0 = target[2] / 2
    return x, z, r0, r0 + length * np.tan(np.radians(p.cam_half_fov)), y_lens, length


def rear_cam_tube(p: Params, door: m.Manifold) -> m.Manifold:
    """Conical pill-shaped tube from just behind the lens + flash to the door's outer face.

    The door sits ~12 mm behind the phone, so a plain hole would crop the
    camera's view; the stadium cone keeps the full field, exposes the flash
    next to the camera, and hides the inside.
    """
    specs = [s for s in (p.rear_cam, p.rear_flash) if s is not None]

    def cone(spec: tuple[float, float, float], dr_in: float, dr_out: float, extra: float) -> m.Manifold:
        x, z, r0, r1, y_lens, length = cam_geometry(p, spec)
        c = m.Manifold.cylinder(length + 2 * extra, r0 + dr_in, r1 + dr_out, circular_segments=64)
        return c.translate([0, 0, -extra]).rotate([-90, 0, 0]).translate([x, y_lens, z])

    # Near the right end the cone is wider than the room left; trim its wall
    # to the door's own length so it still slides past the right wall.
    shell = m.Manifold.batch_hull([cone(s, p.cam_wall, p.cam_wall, 0) for s in specs]) ^ box(
        -p.outer_len, p.inner_len / 2 - p.door_play, 0, p.depth, -p.outer_hgt, p.outer_hgt)
    bore = m.Manifold.batch_hull([cone(s, -EPS, EPS, 0.5) for s in specs])
    return door + shell - bore


def to_desk(p: Params, solid: m.Manifold) -> m.Manifold:
    return solid.rotate([-p.lean, 0, 0])


def desk_shift(p: Params) -> list[float]:
    outline = to_desk(p, yslab(rrect(p.outer_len, p.outer_hgt, p.outer_r), 0, p.depth))
    return [0.0, 0.0, -outline.bounding_box()[2]]


def wedge_foot(p: Params) -> m.Manifold:
    """Hull of the tilted bottom face and its shadow on the desk."""
    if p.lean == 0:
        return m.Manifold()
    straight = p.outer_len - 2 * p.outer_r
    bottom = box(-straight / 2, straight / 2, 0, p.depth, -p.outer_hgt / 2, -p.outer_hgt / 2 + 0.5)
    face = to_desk(p, bottom).translate(desk_shift(p))
    shadow = m.Manifold.extrude(face.project(), 0.5)
    return m.Manifold.batch_hull([face, shadow])


def assembled(p: Params) -> tuple[m.Manifold, m.Manifold]:
    shift = desk_shift(p)
    body = to_desk(p, body_upright(p)).translate(shift) + wedge_foot(p)
    door = to_desk(p, door_upright(p)).translate(shift)
    return body, door


def drop_to_bed(s: m.Manifold) -> m.Manifold:
    x0, y0, z0, x1, y1, _ = s.bounding_box()
    return s.translate([-(x0 + x1) / 2, -(y0 + y1) / 2, -z0])


def print_body(p: Params) -> m.Manifold:
    body, _ = assembled(p)
    upright = body.translate([0, 0, -desk_shift(p)[2]]).rotate([p.lean, 0, 0])
    return drop_to_bed(upright.rotate([90, 0, 0]))       # front face (-y) down


def print_door(p: Params) -> m.Manifold:
    return drop_to_bed(door_upright(p).rotate([-90, 0, 0]))  # outer face (+y) down


def print_fit_test(p: Params) -> m.Manifold:
    front = body_upright(p) ^ box(-p.outer_len, p.outer_len, -1, FIT_TEST_DEPTH, -p.outer_hgt, p.outer_hgt)
    return drop_to_bed(front.rotate([90, 0, 0]))


def write_stl(solid: m.Manifold, path: Path) -> None:
    if solid.status() != m.Error.NoError:
        raise RuntimeError(f"CSG failed for {path.name}: {solid.status()}")
    mesh = solid.to_mesh()
    verts = np.asarray(mesh.vert_properties)[:, :3].astype(np.float32)
    tris = np.asarray(mesh.tri_verts)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as f:
        f.write(path.stem.encode().ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            va, vb, vc = verts[a], verts[b], verts[c]
            n = np.cross(vb - va, vc - va)
            n = n / (np.linalg.norm(n) or 1.0)
            f.write(struct.pack("<12fH", *n, *va, *vb, *vc, 0))
    x0, y0, z0, x1, y1, z1 = solid.bounding_box()
    log.info("wrote %s: %.1f x %.1f x %.1f mm, %.1f cm^3, %d part(s)",
             path, x1 - x0, y1 - y0, z1 - z0, solid.volume() / 1000, len(solid.decompose()))


def parse_hole(text: str | None) -> tuple[float, float, float] | None:
    """'120:5:3' -> (120, 5, 3): x from left end, z from top, diameter."""
    if not text or text == "none":
        return None
    x, z, d = (float(v) for v in text.split(":"))
    return x, z, d


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    d = Params()
    for name in ("phone_len", "phone_hgt", "phone_thk", "screen_w", "screen_h", "screen_left",
                 "screen_top", "usb_from_top", "power_from_top", "lean", "depth"):
        ap.add_argument("--" + name.replace("_", "-"), type=float, default=getattr(d, name))
    ap.add_argument("--front-cam", default="125.5:11.5:5",
                    help="pinhole for the front camera, 'x:z:d' mm; 'none' for no hole")
    ap.add_argument("--rear-cam", default="116.0:50.0:10",
                    help="rear camera opening at the lens, 'x:z:d' mm; 'none' for no hole")
    ap.add_argument("--rear-flash", default="116.0:40.5:8",
                    help="rear flash opening next to camera, 'x:z:d' mm; 'none' for no hole")
    ap.add_argument("--out-dir", type=Path, default=Path(__file__).parent / "build")
    args = ap.parse_args()

    values = {k: v for k, v in vars(args).items()
              if k not in ("front_cam", "rear_cam", "rear_flash", "out_dir")}
    p = Params(**values,
               front_cam=parse_hole(args.front_cam),
               rear_cam=parse_hole(args.rear_cam),
               rear_flash=parse_hole(args.rear_flash))
    write_stl(print_body(p), args.out_dir / "n828_case_body.stl")
    write_stl(print_door(p), args.out_dir / "n828_case_door.stl")
    write_stl(print_fit_test(p), args.out_dir / "n828_fit_test.stl")


if __name__ == "__main__":
    main()
