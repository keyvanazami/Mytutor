// MyTutor iPad mirror clip.
//
// Clips over the top edge of an iPad standing on a stand and holds a small
// mirror in front of the front camera, angled down so the camera sees the
// page on the desk in front of the iPad. The view is slanted and mirrored;
// the app flattens it (?paperCorners=..., see README).
//
// Coordinates (iPad frame): the iPad's top edge runs along X, its screen
// faces +Y, +Z is up along the screen. The front camera sits at
// (0, 0, -lens_from_edge).
//
// part = "clip" (print orientation) | "assembly" (preview)

part = "assembly";

/* [iPad] */
ipad_t = 7.0;          // thickness incl. any case: iPad 10th gen 7.0, Air 6.1, Pro 5.1-5.3
lens_from_edge = 6;    // camera centre to the top edge of the glass
bezel = 9;             // how far the clip may cover the screen side
lean = 15;             // how far the stand tips the iPad back, degrees
cam_height = 200;      // camera height above the desk on the stand
page_dist = 170;       // camera to the middle of the page, along the desk

/* [Mirror] */
mirror_w = 50.8;       // 2" square craft mirror tile
mirror_l = 50.8;
mirror_t = 3;
// Mirror slope below the camera axis. Half of the downward turn needed
// to aim at the page centre, plus the stand's lean.
mirror_angle = (atan(cam_height / page_dist) + lean) / 2;

/* [Clip] */
wall = 2.4;
fit = 0.3;             // clearance on the iPad thickness
back_depth = 18;       // back lip length
top_t = 3;
rail = 1.6;            // lip that holds the mirror edges
window_w = 16;         // opening around the camera

$fn = 48;
eps = 0.01;

w = mirror_w + 2 * (wall + 0.4);      // overall clip width
gap = ipad_t + fit;
slot = mirror_t + 0.4;

echo(str("mirror angle below camera axis: ", round(mirror_angle * 10) / 10, " deg"));

// Mirror plane: the top edge sits just in front of the screen, level with
// the top of the glass, and runs forward and down at mirror_angle.
m0 = [0, wall + 0.5, 0];

module mirror_frame() {
  // Local frame: +Y down the slope, +Z off the reflective side (up/away
  // from the camera), mirror face at z = 0.
  translate(m0) rotate([-mirror_angle, 0, 0]) children();
}

module clip() {
  difference() {
    union() {
      // U over the top edge.
      translate([-w / 2, -gap - wall, 0]) cube([w, gap + 2 * wall, top_t]);
      translate([-w / 2, -gap - wall, -back_depth]) cube([w, wall, back_depth + eps]);
      translate([-w / 2, 0, -bezel]) cube([w, wall, bezel + eps]);
      // Mirror tray: backing plate above the mirror, rails under its edges.
      mirror_frame() {
        translate([-w / 2, 0, slot]) cube([w, mirror_l + 1, wall]);
        for (s = [-1, 1])
          translate([s > 0 ? mirror_w / 2 + 0.4 - rail : -w / 2, 0, -wall])
            cube([wall + rail, mirror_l + 1, slot + wall + eps]);
      }
      // Bridge from the front lip to the top end of the tray.
      hull() {
        translate([-w / 2, 0, 0]) cube([w, wall, top_t]);
        mirror_frame() translate([-w / 2, 0, -wall]) cube([w, 1, slot + 2 * wall]);
      }
      // Side ribs from the top of the clip to the far end of the tray,
      // outside the mirror's width so they never enter the view.
      for (s = [-1, 1])
        hull() {
          translate([s > 0 ? w / 2 - wall : -w / 2, -wall, 0]) cube([wall, 2 * wall, top_t]);
          mirror_frame()
            translate([s > 0 ? w / 2 - wall : -w / 2, mirror_l, slot]) cube([wall, 1, wall]);
        }
    }
    // Mirror slot, open at the far end so the mirror slides in.
    mirror_frame()
      translate([-mirror_w / 2 - 0.4, 1, 0]) cube([mirror_w + 0.8, mirror_l + 10, slot]);
    // Opening around the camera, open at the bottom of the front lip.
    translate([-window_w / 2, -eps, -bezel - 1])
      cube([window_w, wall + 2 * eps, bezel + 1]);
    // Keep everything clear of the iPad itself.
    translate([-w, -gap, -100]) cube([2 * w, gap, 100]);
  }
}

module ipad_dummy() {
  color("DimGray") translate([-120, -ipad_t, -170]) cube([240, ipad_t, 170]);
  color("black") translate([0, eps, -lens_from_edge]) rotate([-90, 0, 0]) cylinder(d = 4, h = 0.5);
}

module mirror_dummy() {
  color("LightCyan", 0.8) mirror_frame()
    translate([-mirror_w / 2, 0, 0]) cube([mirror_w, mirror_l, mirror_t]);
}

if (part == "clip") {
  // Print on its side: every feature is then a straight extrusion up
  // from the bed and needs no supports.
  rotate([0, -90, 0]) translate([w / 2, 0, 0]) clip();
} else {
  color("SteelBlue") clip();
  ipad_dummy();
  mirror_dummy();
}
