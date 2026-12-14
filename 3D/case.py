"""Two-part friction-fit case (no screws, no snap tabs, PLA) for the seg7-85 board v0.1.1 (build123d).

Frame: origin = board centre, Z=0 = top face of the PCB, +Y = display edge.
Positions come from attiny85_7seg.kicad_pcb: X = kicad_x - 145.876, Y = 99.606 - kicad_y.
The board sits on 4 pegs through its mounting holes; lid posts clamp it from above.
"""
from build123d import *

# --- measure these on the real board (mm) ---
SWITCH_H = 5.0      # PCB top -> top of button actuator (6x6 switches come in 4.3/5/7/9.5...)
CAP_H = 11.5        # tallest part
DISPLAY_H = 8.0

# --- board ---
BOARD_X, BOARD_Y, BOARD_T = 55.0, 65.0, 1.6
HOLES = [(-24.67, 29.67), (24.67, 29.67), (-24.67, -29.67), (24.67, -29.67)]  # dia 2.7
BUTTONS = {"M": (5.23, -26.30), "R": (14.59, -26.34)}   # SW1 = MODE, SW2 = RST
DISPLAY = (-0.53, 16.62, 50.4, 19.1)                    # centre x, y, size x, y
POWER = (19.3, 27.0, -3.25, 3.75)                       # J2 opening: x0, x1, y0, y1

# --- case ---
CLEAR, WALL, FLOOR, LID_T = 0.4, 3.0, 2.0, 2.0
CORNER_S = 10.0                  # G2 blend length of the 4 vertical corners
EDGE_S = 2.0                     # G2 blend length of the top and bottom edges
UNDER = 4.0                      # room for solder leads under the board
CEIL = CAP_H + 1.0               # lid inner face
TOP = CEIL + LID_T
BOTTOM = -BOARD_T - UNDER - FLOOR
# separate button caps
BTN_D, BTN_GAP, BTN_PROUD = 7.0, 0.2, 1.0       # visible button, radial gap in the lid, height above it
FLANGE_D, FLANGE_T, FLANGE_PLAY = 8.4, 1.2, 0.3  # keeps the cap inside the lid
STEM_D = 5.0                                     # pin resting on the switch
KEY_W, KEY_L = 1.5, 1.2                          # anti-rotation fin, so the letter stays upright
PIN_D, PIN_H = 2.4, 1.6          # board locating pegs; PIN_H = height above the board
# G2 blend lengths of the openings
WINDOW_S, POWER_S = 7.0, 2.5
# friction fit: a solid lip on the base rim slides into a groove in the lid
LIP_T, LIP_H, LIP_GAP = 1.2, 3.5, 0.15
LIP_X, LIP_Y = 36.0, 40.0        # lip length on the short and long sides (stops before the corners)
RIB_D, RIB_GRIP = 1.0, 0.15      # crush ribs; RIB_GRIP = interference: raise if loose, lower if tight
RIB_AT_X, RIB_AT_Y = (-12.0, 12.0), (-14.0, 14.0)

inner_x, inner_y = BOARD_X + 2 * CLEAR, BOARD_Y + 2 * CLEAR


def block(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def cyl(x, y, d, z0, z1):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, z1 - z0)


def cavity(z0, z1):
    return block(-inner_x / 2, inner_x / 2, -inner_y / 2, inner_y / 2, z0, z1)


# G2 blend = quintic Bezier whose first and last 3 control points are collinear
# (zero curvature where it meets the flat face).
LEAD = (1.0, 0.5, 0.15, 0.0, 0.0, 0.0)
TRAIL = LEAD[::-1]
OUT_A, OUT_B = inner_x / 2 + WALL, inner_y / 2 + WALL


def g2_prism(x0, x1, y0, y1, blend, z0, z1):
    """Rectangle with G2 corners, extruded from z0 to z1."""
    cx, cy, a, b = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    edges = []
    for sx in (1, -1):
        for sy in (1, -1):
            edges.append(Edge.make_bezier(*[
                (cx + sx * (a - blend * x), cy + sy * (b - blend * y), z0) for x, y in zip(TRAIL, LEAD)]))
        edges.append(Edge.make_line((cx + sx * a, cy - (b - blend), z0), (cx + sx * a, cy + (b - blend), z0)))
        edges.append(Edge.make_line((cx - (a - blend), cy + sx * b, z0), (cx + (a - blend), cy + sx * b, z0)))
    return extrude(Face(Wire.combine(edges)[0]), amount=z1 - z0, dir=(0, 0, 1))


def shell(z_flat, z_round):
    """Outer body: flat face at z_flat, G2-rounded edge at the z_round end."""
    up = 1 if z_round > z_flat else -1
    z_mid = z_round - up * EDGE_S
    # (inset, z) control points of the vertical edge profile
    profile = [(EDGE_S * t, z_round - up * EDGE_S * l) for l, t in zip(LEAD, TRAIL)]

    def sides(prof):
        out = []
        for sx in (1, -1):
            for sy in (1, -1):
                out.append(Face.make_bezier_surface([
                    [(sx * (OUT_A - CORNER_S * x - d), sy * (OUT_B - CORNER_S * y - d), z) for d, z in prof]
                    for x, y in zip(TRAIL, LEAD)]))
        for s in (1, -1):
            out.append(Face.make_bezier_surface([
                [(s * (OUT_A - d), e * (OUT_B - CORNER_S - d), z) for d, z in prof] for e in (-1, 1)]))
            out.append(Face.make_bezier_surface([
                [(e * (OUT_A - CORNER_S - d), s * (OUT_B - d), z) for d, z in prof] for e in (-1, 1)]))
        return out

    def cap(z, side_faces):
        rim = [e for f in side_faces for e in f.edges()
               if abs(e.bounding_box().min.Z - z) < 1e-4 and abs(e.bounding_box().max.Z - z) < 1e-4]
        return Face(Wire.combine(rim)[0])

    def solid(faces, z0, z1):
        body = Solid(Shell(faces + [cap(z0, faces), cap(z1, faces)])).fix()
        return body if body.volume > 0 else Solid(body.wrapped.Reversed())

    straight = sides([(0, z_flat), (0, z_mid)])
    rounded = sides(profile)
    # the rounding must never thin the case below 1.2 mm
    near, far = sorted((z_flat, z_round - up * LID_T))
    assert min(f.distance_to(cavity(near, far)) for f in straight + rounded) >= 1.2, "rounding too large for WALL"
    return (solid(straight, z_flat, z_mid) + solid(rounded, z_mid, z_round)).clean()


# --- base: tray, standoffs with locating pegs ---
base = shell(0, BOTTOM) - cavity(BOTTOM + FLOOR, 0)
for x, y in HOLES:
    base += cyl(x, y, 6.0, BOTTOM + FLOOR, -BOARD_T)
    base += cyl(x, y, PIN_D, -BOARD_T, PIN_H - 0.5)
    base += Pos(x, y, PIN_H - 0.25) * Cone(PIN_D / 2, PIN_D / 2 - 0.4, 0.5)     # lead-in tip

base -= block(-6, 6, -OUT_B, -OUT_B + 0.8, -1.0, 0)     # pry notch for opening the case

# --- lid: shell, hold-down posts, display window, power opening, button holes ---
lid = shell(0, TOP) - cavity(0, CEIL)
for x, y in HOLES:
    lid += cyl(x, y, 5.5, 0, CEIL)

dx, dy, dw, dh = DISPLAY
ww, wh = dw + 0.6, dh + 0.6
collar_z = DISPLAY_H + 0.3
lid += block(dx - ww / 2 - 1.2, dx + ww / 2 + 1.2, dy - wh / 2 - 1.2, dy + wh / 2 + 1.2, collar_z, CEIL)
window = (dx - ww / 2, dx + ww / 2, dy - wh / 2, dy + wh / 2)
lid -= g2_prism(*window, WINDOW_S, collar_z, TOP)       # corners overlap the display slightly
# 45 deg bevel on the outer edge of the window (viewing angle)
bevel = 1.2
lid -= loft([
    g2_prism(*window, WINDOW_S, TOP - bevel, TOP).faces().sort_by(Axis.Z)[0],
    g2_prism(window[0] - bevel, window[1] + bevel, window[2] - bevel, window[3] + bevel,
             WINDOW_S + bevel, TOP, TOP + 1).faces().sort_by(Axis.Z)[0],
], ruled=True)

for x, y in HOLES:
    lid -= cyl(x, y, PIN_D + 0.6, 0, PIN_H + 0.8)       # socket for the peg tip

x0, x1, y0, y1 = POWER
lid -= g2_prism(x0, x1, y0, y1, POWER_S, CEIL, TOP)

# Caps rest on the switches; heights from the bottom: pin, 45 deg cone, flange, button.
flange_z1 = CEIL - FLANGE_PLAY
flange_z0 = flange_z1 - FLANGE_T
cone_z0 = flange_z0 - (FLANGE_D - STEM_D) / 2
key_tip = FLANGE_D / 2 + KEY_L
cap_top = TOP + BTN_PROUD
caps = {}
for label, (bx, by) in BUTTONS.items():
    cap = cyl(bx, by, STEM_D, SWITCH_H, cone_z0)
    cap += Pos(bx, by, (cone_z0 + flange_z0) / 2) * Cone(STEM_D / 2, FLANGE_D / 2, flange_z0 - cone_z0)
    cap += cyl(bx, by, FLANGE_D, flange_z0, flange_z1)
    cap += cyl(bx, by, BTN_D, flange_z1, cap_top)
    # anti-rotation fin with a 45 deg underside (no print support)
    fin = Wire.make_polygon([
        (bx - KEY_W / 2, by + 2.0, flange_z1), (bx - KEY_W / 2, by + key_tip, flange_z1),
        (bx - KEY_W / 2, by + key_tip, flange_z1 - 0.6),
        (bx - KEY_W / 2, by + 2.0, flange_z1 - 0.6 - (key_tip - 2.0))], close=True)
    cap += extrude(Face(fin), amount=KEY_W, dir=(1, 0, 0))
    text = Pos(bx, by, cap_top - 0.4) * Text(label, font_size=4.5, font_style=FontStyle.BOLD)
    cap -= extrude(text, amount=0.4, dir=(0, 0, 1))      # bold: grooves wider than a 0.4 nozzle
    caps[label] = cap

    lid -= cyl(bx, by, BTN_D + 2 * BTN_GAP, CEIL, TOP)
    for s in (1, -1):                                    # two ribs guide the fin
        lid += block(*sorted((bx + s * (KEY_W / 2 + 0.15), bx + s * (KEY_W / 2 + 0.95))),
                     by + FLANGE_D / 2 + 0.2, by + key_tip, flange_z0 - 0.5, CEIL)

# --- friction lip with crush ribs on the base, grooves in the lid ---
half_x, half_y = inner_x / 2, inner_y / 2
groove = LIP_T + LIP_GAP
for s in (1, -1):
    base += block(*sorted((s * half_x, s * (half_x + LIP_T))), -LIP_Y / 2, LIP_Y / 2, 0, LIP_H)
    base += block(-LIP_X / 2, LIP_X / 2, *sorted((s * half_y, s * (half_y + LIP_T))), 0, LIP_H)
    lid -= block(*sorted((s * half_x, s * (half_x + groove))), -LIP_Y / 2 - 0.3, LIP_Y / 2 + 0.3, 0, LIP_H + 0.4)
    lid -= block(-LIP_X / 2 - 0.3, LIP_X / 2 + 0.3, *sorted((s * half_y, s * (half_y + groove))), 0, LIP_H + 0.4)

# each rib sticks out LIP_GAP + RIB_GRIP from the lip, with a tapered lead-in
rib_out = LIP_T + LIP_GAP + RIB_GRIP - RIB_D / 2          # rib axis, measured from the cavity wall
lead = 0.8
ribs = [(s * (half_x + rib_out), y) for s in (1, -1) for y in RIB_AT_Y]
ribs += [(x, s * (half_y + rib_out)) for s in (1, -1) for x in RIB_AT_X]
for x, y in ribs:
    base += cyl(x, y, RIB_D, 0, LIP_H - lead)
    base += Pos(x, y, LIP_H - lead / 2) * Cone(RIB_D / 2, RIB_D / 2 - 0.3, lead)

# --- self-check against component envelopes ---
board = block(-BOARD_X / 2, BOARD_X / 2, -BOARD_Y / 2, BOARD_Y / 2, -BOARD_T, 0)
for x, y in HOLES:
    board -= cyl(x, y, 2.7, -BOARD_T, 0)

KX, KY = 145.876, 99.606


def courtyard(x0, y0, x1, y1, h):
    return block(x0 - KX, x1 - KX, KY - y1, KY - y0, 0, h)


parts = {
    "display": block(dx - dw / 2, dx + dw / 2, dy - dh / 2, dy + dh / 2, 0, DISPLAY_H),
    "C4": cyl(23.55, -6.32, 5.0, 0, CAP_H),
    "J2": courtyard(165.59, 96.27, 172.48, 102.45, 18.0),
}
# everything else, assumed as tall as the tallest part (worst case)
for ref, box in {
    "C1": (153.64, 109.85, 156.73, 120.44), "C2": (141.72, 99.65, 144.81, 110.24),
    "C3": (142.44, 112.46, 145.53, 123.05), "R1": (147.35, 94.71, 150.44, 107.06),
    "R2": (161.27, 94.71, 164.36, 107.06), "R3": (156.63, 94.71, 159.72, 107.06),
    "R4": (151.99, 94.71, 155.08, 107.06), "R5": (131.9, 123.87, 144.25, 126.96),
    "R6": (131.9, 127.68, 144.25, 130.77), "TP1": (169.22, 117.98, 171.61, 123.17),
    "U1": (157.71, 109.14, 167.53, 119.89), "U3": (120.27, 100.04, 141.18, 109.86),
    "U4": (120.32, 112.85, 141.23, 122.67),
}.items():
    parts[ref] = courtyard(*box, CAP_H)
for label, (bx, by) in BUTTONS.items():
    parts["SW_" + label] = block(bx - 3.1, bx + 3.1, by - 3.1, by + 3.1, 0, 3.5) + cyl(bx, by, 3.5, 3.5, SWITCH_H)


def overlap(a, b):
    hit = a & b
    return 0.0 if hit is None else sum(s.volume for s in hit.solids())


for name, case_part in {"base": base, "lid": lid}.items():
    assert len(case_part.solids()) == 1 and case_part.is_valid, f"{name} is not one valid solid"
    assert overlap(case_part, board) < 0.01, f"{name} collides with the PCB"
    for ref, env in parts.items():
        assert overlap(case_part, env) < 0.01, f"{name} collides with {ref}"
grip = overlap(base, lid)                               # only the crush ribs may interfere
assert 0.3 < grip < 3.0, f"unexpected base/lid interference: {grip:.2f} mm3"

assert overlap(caps["M"], caps["R"]) < 0.01, "caps collide with each other"
for label, cap in caps.items():
    bx, by = BUTTONS[label]
    pressed = Pos(0, 0, -0.25) * cap                     # switch travel
    turned = Pos(bx, by, 0) * Rot(0, 0, 20) * Pos(-bx, -by, 0) * cap
    assert len(cap.solids()) == 1 and cap.is_valid, f"cap {label} is not one valid solid"
    for name, other in {"lid": lid, "base": base, "pcb": board, **parts}.items():
        assert overlap(cap, other) < 0.01, f"cap {label} collides with {name}"
        if name != "SW_" + label:
            assert overlap(pressed, other) < 0.01, f"pressed cap {label} collides with {name}"
    assert overlap(Pos(0, 0, 0.5) * cap, lid) > 0.1, f"cap {label} can fall out"
    assert overlap(turned, lid) > 0.05, f"cap {label} can rotate"
print(f"clearance and button checks OK, rib interference {grip:.2f} mm3")

# print orientation: lid face-down, both sitting on Z=0
base_print = Pos(0, 0, -BOTTOM) * base
lid_print = Pos(0, 0, TOP) * Rot(0, 180, 0) * lid
show(base_print, "base_print")
show(lid_print, "lid_print")
show(base, "base")
show(board, "pcb")
show(Compound(children=list(parts.values())), "components")
show(lid, "lid")
# caps print standing on the pin, letter up, spaced apart for a brim
buttons_print = Compound(children=[
    Pos(i * 18 - BUTTONS[k][0], -BUTTONS[k][1], -SWITCH_H) * caps[k] for i, k in enumerate(caps)])
show(buttons_print, "buttons_print")
show(Compound(children=[base, lid, *caps.values()]), "case_assembly")
result = lid
