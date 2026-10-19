// MyTutor overhead camera + LED arm.
//
// A desk stand that holds a bare USB webcam module and two short LED strips
// straight above a sheet of paper, so the lookAtPaper tool gets a steady,
// evenly lit, top-down shot of the student's work.
//
// Coordinates: the post stands at the origin, +Y points from the post toward
// the student (over the page), +Z is up. The page sits portrait with its top
// edge against the front of the base.
//
// Render one printable part with e.g.
//   openscad -D 'part="arm"' -o arm.stl camera_arm.scad
// part = "assembly" | "base" | "post" | "riser" | "arm" | "diffuser"
// camera = "b0205" (Arducam B0205, 38 mm board, 100 deg lens)
//        | "32mm"  (32 mm boards such as the Arducam UB0234, 105 deg lens)

part = "assembly";
camera = "b0205";
is_b0205 = camera == "b0205";

/* [Page and camera] */
page_w = 216;          // Letter 216, A4 210 (left-right as the student sees it)
page_h = 279;          // Letter 279, A4 297 (toward the student)
frame_margin = 15;     // desk visible around the page, each side
cam_hfov = is_b0205 ? 100 : 105;  // horizontal field of view of the lens
cam_aspect = 16 / 9;   // sensor aspect (1080p modules are 16:9)
lens_drop = 8;         // how far the lens front sits below the head plate

/* [Camera board] */
// Square hole pattern range the slots accept: 38 mm boards use 34,
// 32 mm boards use 28.
board_hole_min = is_b0205 ? 30 : 26;
board_hole_max = 36;
board_screw_d = 2.3;   // M2 clearance
// Square opening for the lens holder (and the B0205's IR LEDs beside it).
lens_hole = is_b0205 ? 27 : 21;
boss_h = 3;            // clearance under the board for solder joints

/* [LED strips] */
led_w = 10;            // strip width (10 mm is the common 5V USB strip)
led_len = 52;          // one strip piece per side (5V strips cut every 50 mm)
led_depth = 2.5;       // pocket depth for the strip
diffuser_t = 0.8;      // printed diffuser lid thickness

/* [Frame] */
post_w = 28;           // square post and arm section
spigot_w = 14;         // square spigot joining parts
spigot_h = 18;
fit = 0.2;             // clearance per side in sockets; raise if too tight
groove_w = 5;          // cable groove
groove_d = 4;
lock_d = 3.4;          // M3 cross bolt through each joint
base_w = 170;
base_d = 170;
base_t = 10;
base_front = 20;       // base front edge, ahead of the post centre
head_w = 180;
head_d = 50;
head_t = 6;
max_seg = 200;         // tallest post segment your printer can take
riser_len = 40;        // optional extra segment if the page gets cut off

$fn = 48;
eps = 0.01;

// Lens height needed so the page plus margin fits the frame, upright.
tan_h = tan(cam_hfov / 2);
tan_v = tan_h / cam_aspect;
lens_h = max((page_w + 2 * frame_margin) / (2 * tan_h),
             (page_h + 2 * frame_margin) / (2 * tan_v));

// Head plate bottom = top of the post.
post_top = lens_h + lens_drop;
post_len = post_top - base_t;
n_seg = ceil(post_len / max_seg);
seg_len = post_len / n_seg;

// Camera sits over the middle of the page.
reach = base_front + page_h / 2;
arm_back = -(post_w / 2 + 3);
arm_front = reach - head_d / 2;

echo(str("lens height above desk: ", round(lens_h), " mm"));
echo(str("post: ", n_seg, " segments of ", round(seg_len * 10) / 10, " mm"));
echo(str("arm reach (post centre to lens): ", reach, " mm"));

// ---------- joints ----------

module spigot() {
  difference() {
    translate([-spigot_w / 2, -spigot_w / 2, 0])
      cube([spigot_w, spigot_w, spigot_h - 1]);
    lock_hole(spigot_h / 2);
  }
  // Chamfered tip so it finds the socket.
  translate([0, 0, spigot_h - 1])
    linear_extrude(1, scale = (spigot_w - 2) / spigot_w)
      square(spigot_w, center = true);
}

module socket() {
  s = spigot_w + 2 * fit;
  translate([-s / 2, -s / 2, -eps]) cube([s, s, spigot_h + 0.5]);
  // Flared mouth (45 degrees, prints fine from the bed).
  translate([0, 0, -eps])
    linear_extrude(1, scale = s / (s + 2))
      square(s + 2, center = true);
}

module lock_hole(z) {
  translate([-50, 0, z]) rotate([0, 90, 0]) cylinder(d = lock_d, h = 100);
}

// ---------- parts ----------

module base() {
  y0 = base_front - base_d;
  pocket_w = (base_w - 3 * 8) / 2;
  pocket_d = (base_d - post_w - 3 * 8) / 2;
  difference() {
    translate([-base_w / 2, y0, 0])
      rounded_box(base_w, base_d, base_t, 8);
    // Ballast pockets behind the post: fill with steel washers or coins.
    for (ix = [0, 1], iy = [0, 1])
      translate([-base_w / 2 + 8 + ix * (pocket_w + 8),
                 y0 + 8 + iy * (pocket_d + 8), 4])
        rounded_box(pocket_w, pocket_d, base_t, 4);
    // Recesses for 10 mm stick-on rubber feet.
    for (x = [-1, 1], y = [y0 + 14, base_front - 14])
      translate([x * (base_w / 2 - 14), y, -eps]) cylinder(d = 10.6, h = 1.2);
  }
  // Boss under the post with a spigot on top.
  translate([-post_w / 2, -post_w / 2, 0]) cube([post_w, post_w, base_t]);
  translate([0, 0, base_t]) spigot();
}

module post(len = seg_len) {
  difference() {
    translate([-post_w / 2, -post_w / 2, 0]) cube([post_w, post_w, len]);
    socket();
    lock_hole(spigot_h / 2);
    // Cable groove on the back face, away from the page.
    translate([-groove_w / 2, -post_w / 2 - eps, -eps])
      cube([groove_w, groove_d, len + 1]);
  }
  translate([0, 0, len]) spigot();
}

module arm() {
  difference() {
    union() {
      translate([-post_w / 2, arm_back, 0])
        cube([post_w, arm_front - arm_back + eps, post_w]);
      head();
      // Gussets tying the arm into the head plate.
      for (s = [-1, 1])
        hull() {
          translate([s * (post_w / 2 - 2) - 2, arm_front - 30, 0])
            cube([4, 30, post_w]);
          translate([s * (head_w / 2 - 10) - 2, arm_front, 0])
            cube([4, 4, head_t + 8]);
        }
    }
    socket();
    lock_hole(spigot_h / 2);
    // Cable groove along the top, down into the head.
    translate([-groove_w / 2, arm_back - eps, post_w - groove_d])
      cube([groove_w, arm_front - arm_back + 1, groove_d + eps]);
    translate([-groove_w / 2, arm_front - 6, head_t])
      cube([groove_w, 12, post_w]);
    head_cuts();
  }
}

module head() {
  translate([-head_w / 2, arm_front, 0])
    rounded_box(head_w, head_d, head_t, 6);
  // Stiffening rib across the back of the head.
  translate([-head_w / 2 + 6, arm_front, 0]) cube([head_w - 12, 4, head_t + 8]);
  // Slotted bosses for the camera board.
  translate([0, reach, head_t])
    for (a = [45 : 90 : 315]) rotate(a) board_slot(6, boss_h);
}

module head_cuts() {
  translate([0, reach, 0]) {
    // Lens opening.
    translate([-lens_hole / 2, -lens_hole / 2, -eps])
      cube([lens_hole, lens_hole, head_t + boss_h + 1]);
    // Screw slots through boss and plate (nut goes under the plate).
    for (a = [45 : 90 : 315]) rotate(a)
      translate([0, 0, -eps]) board_slot(board_screw_d, head_t + boss_h + 1);
    // LED pockets on the underside, one each side of the lens, with a
    // shallow step for the diffuser lid.
    for (s = [-1, 1]) {
      x = s * (lens_hole / 2 + 14 + led_len / 2);
      translate([x - led_len / 2 - 0.3, -(led_w + 0.6) / 2, -eps])
        cube([led_len + 0.6, led_w + 0.6, led_depth + diffuser_t]);
      translate([x - led_len / 2 - 2, -(led_w + 4) / 2, -eps])
        cube([led_len + 4, led_w + 4, diffuser_t + 0.1]);
    }
    // Wire channel from the inner end of each pocket, round behind the
    // lens, plus a hole up to the arm groove for the leads.
    cy = -head_d / 2 + 1.5;
    for (s = [-1, 1])
      translate([s * (lens_hole / 2 + 16) - 2, cy, -eps]) cube([4, -cy, 1.8]);
    translate([-(lens_hole / 2 + 18), cy, -eps]) cube([lens_hole + 36, 4, 1.8]);
    translate([-2, cy, -eps]) cube([4, 4, head_t + 1]);
  }
}

module diffuser() {
  rounded_box(led_len + 3.6, led_w + 3.6, diffuser_t, 1);
}

module board_slot(d, h) {
  r0 = board_hole_min / 2 * sqrt(2);
  r1 = board_hole_max / 2 * sqrt(2);
  hull() {
    translate([r0, 0, 0]) cylinder(d = d, h = h);
    translate([r1, 0, 0]) cylinder(d = d, h = h);
  }
}

module rounded_box(w, d, h, r) {
  hull()
    for (x = [r, w - r], y = [r, d - r])
      translate([x, y, 0]) cylinder(r = r, h = h);
}

// ---------- stand-in hardware for the preview ----------

module camera_dummy() {
  bw = is_b0205 ? 38 : 32;
  color("darkgreen") translate([-bw / 2, -bw / 2, boss_h]) cube([bw, bw, 1.6]);
  color("black") {
    translate([-8.5, -8.5, boss_h - 17]) cube([17, 17, 17]);
    translate([0, 0, -head_t - lens_drop]) cylinder(d = 14, h = head_t + lens_drop + boss_h);
  }
}

module page_dummy() {
  color("white")
    translate([-page_w / 2, base_front, 0]) cube([page_w, page_h, 0.3]);
  // Camera footprint on the desk.
  fw = 2 * lens_h * tan_h;
  fh = 2 * lens_h * tan_v;
  color("orange", 0.6) translate([0, reach, 0.4])
    difference() {
      cube([fw, fh, 0.3], center = true);
      cube([fw - 3, fh - 3, 1], center = true);
    }
}

module assembly() {
  color("SteelBlue") base();
  for (i = [0 : n_seg - 1])
    color(i % 2 ? "SteelBlue" : "LightSteelBlue")
      translate([0, 0, base_t + i * seg_len]) post();
  translate([0, 0, post_top]) {
    color("SteelBlue") arm();
    translate([0, reach, head_t]) camera_dummy();
    color("Gold") for (s = [-1, 1])
      translate([s * (lens_hole / 2 + 14 + led_len / 2) - led_len / 2,
                 reach - led_w / 2, -0.5])
        cube([led_len, led_w, 1]);
  }
  page_dummy();
}

if (part == "assembly") assembly();
else if (part == "base") base();
else if (part == "post") post();
else if (part == "riser") post(riser_len);
else if (part == "arm") arm();
else if (part == "diffuser") diffuser();
