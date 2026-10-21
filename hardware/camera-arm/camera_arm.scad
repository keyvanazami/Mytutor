// MyTutor overhead camera + LED arm.
//
// A desk stand that holds a bare USB webcam board and two short LED strips
// straight above a sheet of paper, so the lookAtPaper tool gets a steady,
// evenly lit, top-down shot of the student's work. Styled like a desk
// lamp: a slim column, a tapered arm, a small camera pod with LED wings,
// and every cable hidden inside.
//
// Coordinates: the column stands at the origin, +Y points from the column
// toward the student (over the page), +Z is up. The page sits portrait with
// its top edge against the front of the base.
//
// Render one printable part with e.g.
//   openscad -D 'part="arm"' -o arm.stl camera_arm.scad
// part = "assembly" | "base" | "post" (with seg = 0, 1, ...) | "riser"
//      | "arm" | "lid" | "diffuser" | "cap"
// The cap replaces the lid for camera boards with tall IR LEDs beside the
// lens: the board hangs from the cap instead of sitting on the pod floor,
// so the LEDs clear the floor and no other part changes.
// camera = "b0205" (Arducam B0205, 38 mm board, 100 deg lens)
//        | "32mm"  (32 mm boards such as the Arducam UB0234, 105 deg lens)

part = "assembly";
seg = 0;
top = "cap";           // pod top in the assembly: "cap" or "lid"
camera = "b0205";
is_b0205 = camera == "b0205";

/* [Page and camera] */
page_w = 216;          // Letter 216, A4 210 (left-right as the student sees it)
page_h = 279;          // Letter 279, A4 297 (toward the student)
frame_margin = 15;     // desk visible around the page, each side
cam_hfov = is_b0205 ? 100 : 105;  // horizontal field of view of the lens
cam_aspect = 16 / 9;   // sensor aspect (1080p modules are 16:9)
lens_drop = 8;         // how far the lens front sits below the head

/* [Camera board] */
// Square hole pattern range the slots accept: 38 mm boards use 34,
// 32 mm boards use 28.
board_hole_min = is_b0205 ? 30 : 26;
board_hole_max = 36;
board_screw_d = 2.3;   // M2 clearance
// Square opening for the lens holder (and the B0205's IR LEDs beside it).
lens_hole = is_b0205 ? 27 : 21;
boss_h = 3;            // clearance under the board for solder joints

/* [IR LED board and cap] */
// Measured from a photo of a 38 mm night-vision board with three 5 mm IR
// LEDs in a column each side of the lens. Measure yours and adjust.
ir_led_drop = 11;      // LED tips below the board's lens-side face
ir_led_x = 16.5;       // LED column centre from the lens axis
ir_led_y = 7;          // LED pitch within a column (three LEDs)
ir_led_d = 6;          // LED flange diameter
ir_gap = 1.5;          // LED tips to the pod floor
board_t = 1.6;
cap_hole_min = 32;     // hole pattern range the cap's posts accept
cap_hole_max = 35;
cap_screw_d = 1.8;     // M2 screws bite into the posts
cap_rise = 11;         // how far the cap stands above the pod
cap_wall = 4.5;
ldr_hole = 6;          // lets the board's light sensor see the room

/* [LED strips] */
led_w = 10;            // strip width (10 mm is the common 5V USB strip)
led_len = 52;          // one strip piece per side (5V strips cut every 50 mm)
led_depth = 2.5;       // pocket depth for the strip
diffuser_t = 0.8;      // printed diffuser lid thickness

/* [Column] */
col_w = 24;            // column section, left-right
col_d = 16;            // column section, front-back
col_r = 6;             // corner radius
bore_w = 14;           // cable bore; a USB-A plug (12 x 5 mm) passes
bore_d = 7;
fit = 0.2;             // clearance per side in joints; raise if too tight
joint_len = 15;        // spigot length where column pieces meet
max_seg = 200;         // tallest piece your printer can take
riser_len = 40;        // optional extra piece if the page gets cut off

/* [Base] */
base_w = 150;
base_d = 150;
base_t = 12;
base_r = 22;
base_front = 20;       // base front edge, ahead of the column centre
sock_depth = 10;       // how far the column sits into the base and arm

/* [Arm and head] */
arm_w0 = col_w + 6;    // arm section at the column
arm_h0 = 22;
arm_w1 = 20;           // arm section where it meets the pod
arm_h1 = 14;
pod = 50;              // camera pod, square
pod_h = 21;
pod_r = 8;
head_t = 4;            // pod floor
wing_w = 170;          // LED wings, tip to tip
wing_d = 30;
wing_t = 7;
lid_t = 1.6;

$fn = 48;
eps = 0.01;

// Lens height needed so the page plus margin fits the frame, upright.
tan_h = tan(cam_hfov / 2);
tan_v = tan_h / cam_aspect;
lens_h = max((page_w + 2 * frame_margin) / (2 * tan_h),
             (page_h + 2 * frame_margin) / (2 * tan_v));

// Arm bottom sits lens_drop above the lens; the column runs from the base
// socket floor up into the arm socket.
arm_z = lens_h + lens_drop;
col_bottom = base_t - sock_depth;
col_len = arm_z + sock_depth - col_bottom;
n_seg = ceil(col_len / max_seg);
seg_len = col_len / n_seg;

// Camera sits over the middle of the page.
reach = base_front + page_h / 2;
pod_back = reach - pod / 2;

// With the cap the board's lens-side face hangs this high above the pod
// bottom, so the LEDs end ir_gap above the floor.
board_z = head_t + ir_led_drop + ir_gap;

echo(str("lens height above desk: ", round(lens_h), " mm"));
echo(str("column: ", n_seg, " piece(s) of ", round(seg_len * 10) / 10,
         " mm (+", joint_len, " mm spigot on upper pieces)"));

// ---------- 2D profiles ----------

module rrect(w, d, r) {
  offset(r) square([w - 2 * r, d - 2 * r], center = true);
}

module col_profile(grow = 0) { rrect(col_w + 2 * grow, col_d + 2 * grow, col_r + grow); }
module bore_profile() { rrect(bore_w, bore_d, bore_d / 2 - eps); }

// Slab with a chamfered top edge: reads much softer than a plain block.
module soft_slab(w, d, h, r, c = 1.6) {
  hull() {
    linear_extrude(h - c) rrect(w, d, r);
    linear_extrude(h) rrect(w - 2 * c, d - 2 * c, max(0.5, r - c));
  }
}

// ---------- column ----------

// Piece i of the column. Upper pieces carry a slim spigot at the bottom
// that slides into the piece below, so the seam is the only visible line.
module column_piece(len, spigot_below, pocket_above) {
  difference() {
    union() {
      linear_extrude(len) col_profile();
      if (spigot_below)
        translate([0, 0, -joint_len])
          linear_extrude(joint_len + eps) col_profile(-2.4 - fit);
    }
    translate([0, 0, -joint_len - 1]) linear_extrude(len + joint_len + 2) bore_profile();
    if (pocket_above)
      translate([0, 0, len - joint_len]) linear_extrude(joint_len + 1) col_profile(-2.4);
  }
}

module post(i = seg) {
  column_piece(seg_len, i > 0, i < n_seg - 1);
}

module riser() {
  column_piece(riser_len, true, true);
}

// ---------- base ----------

module base() {
  y0 = base_front - base_d;
  pocket = (base_w - 3 * 10 - 16) / 2;
  difference() {
    translate([0, y0 + base_d / 2, 0]) soft_slab(base_w, base_d, base_t, base_r, 2);
    // Column socket.
    translate([0, 0, base_t - sock_depth]) linear_extrude(sock_depth + 1) col_profile(fit);
    // Cable channel on the underside, from under the column out the back.
    translate([-8, y0 - 1, -eps]) cube([16, -y0 + 1 + bore_d / 2, base_t - sock_depth + 6]);
    // Ballast pockets on the underside, either side of the channel. Fill
    // with steel washers or coins and cover the bottom with felt.
    for (s = [-1, 1])
      translate([s * (8 + 10 + pocket / 2), y0 + 12 + (base_d - 50) / 2, -eps])
        linear_extrude(base_t - 3) rrect(pocket, base_d - 50, 6);
  }
}

// ---------- arm and head ----------

// Thin slice of the arm's rounded section at y, bottom on z = 0.
module arm_slice(y, w, h) {
  translate([0, y, 0]) rotate([90, 0, 0])
    linear_extrude(0.01, center = true) translate([0, h / 2]) rrect(w, h, min(5, h / 2 - eps));
}

module arm() {
  sock_y = col_d / 2 + fit + 3;
  difference() {
    union() {
      hull() {
        arm_slice(-sock_y, arm_w0, arm_h0);
        arm_slice(sock_y, arm_w0, arm_h0);
        arm_slice(pod_back + 6, arm_w1, arm_h1);
      }
      head();
    }
    // Column socket underneath.
    translate([0, 0, -eps]) linear_extrude(sock_depth) col_profile(fit);
    // Cable tunnel from the socket to the pod.
    translate([-bore_w / 2, -bore_d / 2, head_t])
      cube([bore_w, pod_back + 8 + bore_d / 2, 7]);
    translate([0, 0, -eps]) linear_extrude(head_t + 7) bore_profile();
    head_cuts();
  }
}

module head() {
  translate([0, reach, 0]) {
    soft_slab(pod, pod, pod_h, pod_r, 1.2);
    soft_slab(wing_w, wing_d, wing_t, wing_d / 2 - eps, 1.6);
  }
}

module head_cuts() {
  translate([0, reach, 0]) {
    // Pod cavity with a ledge for the lid.
    difference() {
      translate([0, 0, head_t]) linear_extrude(pod_h) rrect(pod - 7, pod - 7, pod_r - 3.5);
      // Slotted bosses for the camera board stay solid.
      for (a = [45 : 90 : 315]) rotate(a) board_slot(6, head_t + boss_h);
    }
    translate([0, 0, pod_h - lid_t]) linear_extrude(lid_t + 1) rrect(pod - 5, pod - 5, pod_r - 2.5);
    // Lens opening.
    translate([-lens_hole / 2, -lens_hole / 2, -eps])
      cube([lens_hole, lens_hole, head_t + 1]);
    // Screw slots through boss and floor (nut goes under the floor).
    for (a = [45 : 90 : 315]) rotate(a)
      translate([0, 0, -eps]) board_slot(board_screw_d, head_t + boss_h + 1);
    // LED pockets under the wings, with a shallow step for the diffuser.
    for (s = [-1, 1]) {
      x = s * (pod / 2 + 2 + led_len / 2);
      translate([x - led_len / 2 - 0.3, -(led_w + 0.6) / 2, -eps])
        cube([led_len + 0.6, led_w + 0.6, led_depth + diffuser_t]);
      translate([x - led_len / 2 - 2, -(led_w + 4) / 2, -eps])
        cube([led_len + 4, led_w + 4, diffuser_t + 0.1]);
    }
    // Wire channel from each pocket to under the pod.
    cy = -pod / 2 + 2;
    for (s = [-1, 1])
      translate([s * (pod / 2 + 4) - 2, cy, -eps]) cube([4, -cy, 1.8]);
    translate([-(pod / 2 + 6), cy, -eps]) cube([pod + 12, 4, 1.8]);
    // Slot wide enough to pass a strip piece up into the pod.
    translate([-6, cy, -eps]) cube([12, 4, head_t + 1]);
  }
}

module lid() {
  soft_slab(pod - 5.4, pod - 5.4, lid_t, pod_r - 2.7, 0.6);
}

// Replacement for the lid that carries the camera board on four posts.
// Plugs into the same ledge as the lid, so the printed arm is unchanged.
// Built in pod coordinates (z = 0 at the pod bottom).
module cap() {
  top = pod_h + cap_rise;
  inner = pod - 5.4 - 2 * cap_wall;
  post_top = top - 2;
  difference() {
    union() {
      // Plug, same outline and depth as the lid.
      translate([0, 0, pod_h - lid_t]) linear_extrude(lid_t + eps) rrect(pod - 5.4, pod - 5.4, pod_r - 2.7);
      // Shell: starts at the pod's chamfered rim so the seam reads as a
      // small groove, then runs flush with the pod walls.
      hull() {
        translate([0, 0, pod_h]) linear_extrude(eps) rrect(pod - 2.4, pod - 2.4, pod_r - 1.2);
        translate([0, 0, pod_h + 1.2]) linear_extrude(top - pod_h - 2.8) rrect(pod, pod, pod_r);
        translate([0, 0, top - eps]) linear_extrude(eps) rrect(pod - 3.2, pod - 3.2, pod_r - 1.6);
      }
    }
    difference() {
      translate([0, 0, pod_h - lid_t - 1]) linear_extrude(post_top - pod_h + lid_t + 1)
        rrect(inner, inner, pod_r - 2.7 - cap_wall / 2);
      // Posts down to the board's back face.
      for (a = [45 : 90 : 315]) rotate(a)
        translate([0, 0, board_z + board_t]) cap_slot(5.5, post_top);
    }
    for (a = [45 : 90 : 315]) rotate(a)
      translate([0, 0, board_z + board_t - eps]) cap_slot(cap_screw_d, 10);
    translate([0, 0, post_top - 1]) cylinder(d = ldr_hole, h = 4);
  }
}

module cap_slot(d, h) {
  hull() {
    translate([cap_hole_min / 2 * sqrt(2), 0, 0]) cylinder(d = d, h = h);
    translate([cap_hole_max / 2 * sqrt(2), 0, 0]) cylinder(d = d, h = h);
  }
}

module diffuser() {
  linear_extrude(diffuser_t) rrect(led_len + 3.6, led_w + 3.6, 1);
}

module board_slot(d, h) {
  r0 = board_hole_min / 2 * sqrt(2);
  r1 = board_hole_max / 2 * sqrt(2);
  hull() {
    translate([r0, 0, 0]) cylinder(d = d, h = h);
    translate([r1, 0, 0]) cylinder(d = d, h = h);
  }
}

// ---------- stand-in hardware for the preview ----------

module camera_dummy() {
  bw = is_b0205 ? 38 : 32;
  color("black") {
    translate([-8.5, -8.5, boss_h - 17]) cube([17, 17, 17]);
    translate([0, 0, -head_t - lens_drop]) cylinder(d = 14, h = head_t + lens_drop + boss_h);
  }
}

// The IR board as hung from the cap, in pod coordinates.
module ir_board_dummy() {
  translate([0, 0, board_z]) {
    color([0.1, 0.1, 0.12]) difference() {
      translate([-19, -19, 0]) cube([38, 38, board_t]);
      for (x = [-17, 17], y = [-17, 17]) translate([x, y, -1]) cylinder(d = 2, h = 4);
    }
    color("black") {
      translate([-8.5, -8.5, -6]) cube([17, 17, 6]);
      translate([0, 0, -board_z - lens_drop]) cylinder(d = 14, h = board_z + lens_drop);
    }
    color([0.85, 0.9, 0.95, 0.8]) for (s = [-1, 1], j = [-1 : 1])
      translate([s * ir_led_x, j * ir_led_y, 0]) mirror([0, 0, 1]) {
        cylinder(d = ir_led_d, h = 1);
        cylinder(d = 5, h = ir_led_drop - 2.5);
        translate([0, 0, ir_led_drop - 2.5]) sphere(d = 5);
      }
  }
}

module page_dummy() {
  color("white")
    translate([-page_w / 2, base_front, 0]) cube([page_w, page_h, 0.3]);
}

module assembly() {
  c = [0.93, 0.93, 0.91];   // matte white PLA look
  color(c) base();
  for (i = [0 : n_seg - 1])
    color(c) translate([0, 0, col_bottom + i * seg_len]) post(i);
  translate([0, 0, arm_z]) {
    color(c) arm();
    if (top == "cap") translate([0, reach, 0]) {
      color([0.25, 0.25, 0.27]) cap();
      ir_board_dummy();
    } else {
      color([0.25, 0.25, 0.27]) translate([0, reach, pod_h - lid_t]) lid();
      translate([0, reach, head_t]) camera_dummy();
    }
    color([1, 0.95, 0.75]) for (s = [-1, 1])
      translate([s * (pod / 2 + 2 + led_len / 2) - led_len / 2, reach - led_w / 2, -0.4])
        cube([led_len, led_w, 0.8]);
  }
  page_dummy();
}

if (part == "assembly") assembly();
else if (part == "base") base();
// Pieces with a spigot print upside down so the spigot points up.
else if (part == "post")
  if (seg > 0) translate([0, 0, seg_len]) rotate([180, 0, 0]) post(seg);
  else post(seg);
else if (part == "riser") translate([0, 0, riser_len]) rotate([180, 0, 0]) riser();
else if (part == "arm") arm();
else if (part == "lid") lid();
else if (part == "diffuser") diffuser();
// The cap prints top down, posts pointing up.
else if (part == "cap") translate([0, 0, pod_h + cap_rise]) rotate([180, 0, 0]) cap();
