// MyTutor laptop mirror clip.
//
// For students without the camera stand: a clip that hooks over the top
// edge of a laptop lid and holds a small mirror as a visor just above and in
// front of the webcam, so the webcam sees the page on the desk in front of
// the laptop. The mirror tray tilts on a hinge locked by two printed thumb
// knobs, the same knobs as the camera arm (../camera-arm/stl/knob.stl fits),
// so it can be set for however far back the screen leans.
//
// Because the lid leans back, the mirror ends up nearly level, not at 45 deg:
// the webcam looks up and out at the mirror and the mirror sends its view
// down at the page at a shallow angle. The app has to un-mirror the image;
// page straightening then flattens the slant.
//
// Coordinates (lid frame): the lid's top edge runs along X, the screen faces
// +Y, +Z runs up along the screen. The origin is the top edge of the screen
// face; the lid is y in [-lid_t, 0], z <= 0, and the webcam sits at
// (0, 0, -cam_drop).
//
// part = "assembly" (preview) | "side" (preview, desk view) | "clip" | "tray" | "knob"

part = "assembly";
clash_a = 0;           // tray angle for part = "clash"

/* [Laptop] */
// The spring jaw takes lids from lid_min to lid_max thick at the top edge.
lid_min = 3.5;
lid_max = 9;
cam_drop = 6;          // webcam centre below the top edge of the screen face
lid_tilt = 20;         // how far the screen leans back from vertical, degrees
lid_len = 200;         // laptop hinge to the top edge, along the screen
hinge_h = 12;          // laptop hinge axis above the desk
deck = 215;            // laptop hinge to the front edge of the keyboard deck
deck_h = 15;           // height of that front edge
cam_vfov = 40;         // webcam's vertical field of view (16:9 1080p ~ 40)

/* [Page] */
page_gap = 30;         // laptop front edge to the page's top edge
page_w = 216;          // letter; A4 is 210 x 297
page_h = 279;

/* [Mirror] */
// A 2" (50.8 mm) square mirror tile, the same as the iPad clip. Acrylic or
// glass, up to 3 mm; a first-surface mirror avoids a faint double image.
mirror_w = 50.8;
mirror_l = 50.8;
mirror_t = 3;
// Crush ribs on the slot ceiling stand this far into the slot; they hold the
// mirror by friction. Mirror falls out: 0.5. Won't slide in: 0.2.
mirror_grip = 0.35;

/* [Clip] */
clip_w = 50;           // across the lid; the knuckle is the same width
top_t = 3;             // over the top edge
lip_t = 2.4;           // front lip on the screen
lip = min(4, cam_drop - 2);  // front lip depth; stays above the webcam
leaf_t = 2;            // spring jaw on the back of the lid
leaf_len = 30;

/* [Hinge] */
// Axis 19 mm above the top edge and 4 mm in front of the screen, so the
// knuckle clears both and stays out of the webcam's view.
ax_y = 4;
ax_z = 19;
hinge_r = 11;
cheek_t = 4;
hinge_gap = 0.3;
tip_wall = 6;          // knuckle depth threaded for each knob
// Mirror face below the hinge axis, and its back edge in front of the axis,
// measured along the tray.
face_off = 12.4;
face_start = 13;
back_t = 2;            // plate behind the mirror
rail_lip = 1.6;        // lips under the mirror's long edges

// Same printed thread and knobs as the camera arm.
bolt_d = 14;
bolt_pitch = 3;
bolt_e = 0.7;
thread_clr = 0.5;
bolt_clr = 0.8;
knob_d = 24;
knob_h = 7;
shank_len = cheek_t + tip_wall - 0.5;   // matches ../camera-arm knob.stl

$fn = 64;
eps = 0.01;

// ---------- Derived ----------

slot = mirror_t + 0.3;
slot_half = mirror_w / 2 + 0.4;
kn_half = clip_w / 2;
cheek_in = kn_half + hinge_gap / 2;
tray_half = cheek_in + cheek_t;          // rails run out to the cheeks' faces
gap_root = lid_max + 0.5;                // jaw opening at its root
gap_tip = lid_min - 0.5;                 // and at its bump, relaxed

// ---------- View geometry (2D, desk frame: Y toward the student, Z up) ----------

function v2(a) = [cos(a), sin(a)];
function rot2(p, a) = [p[0] * cos(a) - p[1] * sin(a), p[0] * sin(a) + p[1] * cos(a)];
function dot2(a, b) = a[0] * b[0] + a[1] * b[1];
function norm2(a) = sqrt(dot2(a, a));
n_lid = v2(lid_tilt);                    // screen normal
up_lid = v2(90 + lid_tilt);              // up the screen
top_edge = [0, hinge_h] + lid_len * up_lid;
function desk(p) = top_edge + p[0] * n_lid + p[1] * up_lid;   // lid (y, z) -> desk
cam = desk([0, -cam_drop]);
page_y0 = deck + page_gap;
function depress(y) = atan2(cam[1], y - cam[0]);
th_c = depress(page_y0 + page_h / 2);
// Mirror angle in the lid frame (tray's +y direction from the screen normal,
// negative = front end down) that aims the middle of the view at the middle
// of the page: half the turn from the webcam's axis down to the page.
tray_a = -(lid_tilt + th_c) / 2;

// Where a ray from the webcam to desk point q meets the mirror, by the image
// method. Returns [distance along the mirror from its back edge, ray angle
// from the webcam's axis].
function mirror_pt(a, s) = desk([ax_y, ax_z] + rot2([s, -face_off], a));
function hit(a, q) =
  let(p0 = mirror_pt(a, 0), d = mirror_pt(a, 1) - p0, nn = [-d[1], d[0]],
      qi = q - 2 * dot2(q - p0, nn) * nn,                  // q reflected
      t = dot2(p0 - cam, nn) / dot2(qi - cam, nn),
      h = cam + t * (qi - cam),
      r = h - cam)
  [dot2(h - p0, d) - face_start, atan2(r[1], r[0]) - lid_tilt, h];
near = hit(tray_a, [page_y0, 0]);
far = hit(tray_a, [page_y0 + page_h, 0]);
// Height of the near-edge ray over the front of the keyboard deck.
clear = near[2][1] + (deck - near[2][0]) * (0 - near[2][1]) / (page_y0 - near[2][0]) - deck_h;

echo(str("page seen ", round(depress(page_y0 + page_h)), "-", round(depress(page_y0)),
         " deg below level; set the mirror ", round(-tray_a), " deg down from the screen's normal"));
echo(str("near edge hits the mirror ", round(near[0]), " mm, far edge ", round(far[0]),
         " mm from its back edge (keep both 3-", mirror_l - 3, ")"));
echo(str("page fills ", round(near[1] - far[1]), " of the webcam's ", cam_vfov,
         " deg; near-edge ray clears the keyboard by ", round(clear), " mm (keep > 0)"));
if (abs(near[1]) > cam_vfov / 2 || abs(far[1]) > cam_vfov / 2)
  echo("WARNING: part of the page is outside the webcam's view");

// ---------- Clip ----------

// One profile in the lid's side view, extruded across: prints on its side
// with no supports, and the knob threads come out vertical.
module clip_profile() {
  // Over the top edge, and up to the knuckle.
  hull() {
    translate([-gap_root - leaf_t, 0]) square([gap_root + leaf_t + lip_t, top_t]);
    translate([ax_y, ax_z]) circle(r = hinge_r);
  }
  // Front lip on the screen, ending above the webcam.
  translate([0, -lip]) square([lip_t, lip + eps]);
  // Spring jaw: leans in from the root, with a round bump and a flared tip
  // that rides over the lid as the clip is pushed down.
  b = [-gap_tip - 1.2, -leaf_len];
  hull() {
    translate([-gap_root - leaf_t, -eps]) square([leaf_t, 0.5]);
    translate(b + [-leaf_t / 2 + 0.2, 0]) circle(d = leaf_t);
  }
  translate(b) circle(r = 1.2 + 0.2);
  hull() {
    translate(b + [-leaf_t / 2 + 0.2, 0]) circle(d = leaf_t);
    translate(b + [-leaf_t / 2 - 2.5, -4]) circle(d = leaf_t);
  }
}

module clip() {
  difference() {
    rotate([90, 0, 90]) translate([0, 0, -kn_half]) linear_extrude(height = clip_w) clip_profile();
    // Printed nut threads for the knobs, one from each end of the knuckle.
    for (s = [-1, 1]) translate([s * (kn_half + eps), ax_y, ax_z]) rotate([0, -s * 90, 0]) {
      thread(tip_wall + 1.5, thread_clr);
      cylinder(d1 = bolt_d + 1, d2 = bolt_d - 2 * bolt_e, h = 1.5, $fn = 48);
    }
  }
}

// ---------- Mirror tray ----------

// Tray frame: origin on the hinge axis, +y along the mirror toward its open
// front end, +z away from the mirror's reflective face. The mirror face is
// z = -face_off, y from face_start to face_start + mirror_l.
module tray_local() {
  y0 = face_start - 2.4;                 // back of the end stop
  y1 = face_start + mirror_l + 1;        // open front end
  zf = -face_off;
  zb = zf + slot + back_t;               // top of the back plate
  difference() {
    union() {
      // Back plate over the mirror and the end stop.
      translate([-tray_half, y0, zf]) cube([2 * tray_half, y1 - y0, slot + back_t]);
      // Side rails with lips under the mirror's long edges.
      for (s = [-1, 1]) {
        translate([s > 0 ? slot_half : -tray_half, y0, zf - rail_lip])
          cube([tray_half - slot_half, y1 - y0, slot + back_t + rail_lip]);
        translate([s > 0 ? slot_half - rail_lip : -slot_half, y0, zf - rail_lip])
          cube([rail_lip + eps, y1 - y0, rail_lip]);
      }
      // Cheeks round the knuckle, standing on the rails.
      for (s = [-1, 1]) translate([s > 0 ? cheek_in : -cheek_in - cheek_t, 0, 0])
        hull() {
          rotate([0, 90, 0]) cylinder(r = hinge_r, h = cheek_t);
          translate([0, y0, zb - 4]) cube([cheek_t, 26, 4]);
        }
    }
    // Mirror slot, open at the front end.
    difference() {
      translate([-slot_half, face_start, zf - eps]) cube([2 * slot_half, mirror_l + 10, slot]);
      for (x = [-slot_half / 2, slot_half / 2])
        translate([x, face_start, zf + slot - mirror_grip]) rotate([-90, 0, 0])
          cylinder(r = 0.8, h = mirror_l + 10, $fn = 16);
    }
    // Knob holes through the cheeks; teardrops that print without support
    // (the tray prints standing on its front end, so up is -y).
    for (s = [-1, 1]) translate([s * (cheek_in + cheek_t / 2), 0, 0]) rotate([0, 90, 0])
      linear_extrude(height = cheek_t + 2, center = true)
        rotate(180) teardrop((bolt_d + bolt_clr) / 2);
    // Clear the knuckle (and a little more) through any tilt.
    rotate([0, 90, 0]) cylinder(r = hinge_r + 0.6, h = 2 * cheek_in, center = true);
  }
}

// A hole with a 45 deg roof toward +y, cut flat 1 mm above the circle so
// the cheek keeps some wall there; prints without support.
module teardrop(r) {
  intersection() {
    hull() {
      circle(r = r);
      translate([0, r * sqrt(2)]) circle(r = eps);
    }
    translate([-r, -r]) square([2 * r, 2 * r + 1]);
  }
}

module tray_print() {
  // Standing on its open front end; cheeks on top.
  translate([0, 0, face_start + mirror_l + 1]) rotate([-90, 0, 0]) tray_local();
}

// ---------- Knob (same as ../camera-arm) ----------

module thread(len, grow = 0) {
  linear_extrude(height = len, twist = -360 * len / bolt_pitch,
                 slices = ceil(len / bolt_pitch * 36), convexity = 6)
    translate([bolt_e, 0]) circle(r = bolt_d / 2 - bolt_e + grow, $fn = 48);
}

module knob() {
  difference() {
    hull() {
      cylinder(d = knob_d - 1.6, h = eps);
      translate([0, 0, 0.8]) cylinder(d = knob_d, h = knob_h - 1.6);
      translate([0, 0, knob_h - eps]) cylinder(d = knob_d - 1.6, h = eps);
    }
    for (a = [0 : 24 : 336]) rotate(a) translate([knob_d / 2 + 0.7, 0, -1]) cylinder(d = 3.5, h = knob_h + 2, $fn = 16);
  }
  translate([0, 0, knob_h - eps]) intersection() {
    thread(shank_len);
    cylinder(d1 = bolt_d + 2 * shank_len, d2 = bolt_d - 2 * bolt_e - 1, h = shank_len, $fn = 48);
  }
}

// ---------- Preview ----------

module tray_in_place(a = tray_a) {
  translate([0, ax_y, ax_z]) rotate([a, 0, 0]) children();
}

module mirror_local() {
  color("LightCyan", 0.85) translate([-mirror_w / 2, face_start, -face_off]) cube([mirror_w, mirror_l, mirror_t]);
}

module laptop_lid() {
  // Lid, with a black screen and the webcam.
  color("#9aa0a6") translate([-160, -lid_min, -220]) cube([320, lid_min, 220]);
  color("#111") translate([-150, -eps, -205]) cube([300, 0.5, 198]);
  color("#333") translate([0, 0.2, -cam_drop]) rotate([-90, 0, 0]) cylinder(d = 3, h = 0.5, $fn = 24);
}

module knobs_in_place() {
  tray_in_place() color("#f2a541") for (s = [-1, 1])
    translate([s * (cheek_in + cheek_t), 0, 0]) rotate([0, -s * 90, 0]) translate([0, 0, -knob_h]) rotate(210) knob();
}

module assembly() {
  color("#3a6ea5") clip();
  tray_in_place() { color("#f2a541") tray_local(); mirror_local(); }
  knobs_in_place();
  laptop_lid();
}

// Desk side view: laptop, clip, page and the two edge rays through the mirror.
module side() {
  // Desk-frame placement of the lid frame.
  multmatrix([[1, 0, 0, 0],
              [0, n_lid[0], up_lid[0], top_edge[0]],
              [0, n_lid[1], up_lid[1], top_edge[1]],
              [0, 0, 0, 1]]) {
    color("#3a6ea5") clip();
    tray_in_place() { color("#f2a541") tray_local(); mirror_local(); }
    knobs_in_place();
    color("#9aa0a6") translate([-160, -lid_min, -lid_len]) cube([320, lid_min, lid_len]);
    color("#111") translate([-150, -eps, -lid_len + 15]) cube([300, 0.5, lid_len - 22]);
  }
  color("#9aa0a6") translate([-160, -12, 0]) cube([320, deck + 12, deck_h]);
  color("#e8dcc0") translate([-page_w / 2, page_y0, 0]) cube([page_w, page_h, 3]);
  for (q = [[page_y0, 0], [page_y0 + page_h, 0]]) {
    h = hit(tray_a, q)[2];
    color("red") ray([0, cam[0], cam[1]], [0, h[0], h[1]]);
    color("red") ray([0, h[0], h[1]], [0, q[0], q[1]]);
  }
}

module ray(a, b) { hull() { translate(a) sphere(r = 0.8, $fn = 8); translate(b) sphere(r = 0.8, $fn = 8); } }

// Collision check: what the tray shares with the clip at tilt a (empty = clear).
module clash(a) { intersection() { clip(); tray_in_place(a) tray_local(); } }

if (part == "assembly") assembly();
else if (part == "clash") clash(clash_a);
else if (part == "side") side();
else if (part == "clip") translate([0, 0, kn_half]) rotate([0, 90, 0]) clip();   // on its side
else if (part == "tray") tray_print();
else if (part == "knob") knob();
