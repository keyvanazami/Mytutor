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
//      | "arm" | "pod" | "knob" | "lid" | "diffuser" | "cut_guide"
//      | "cable_clip" | "pocket_lid" | "pocket_lid_old" | "hood"
// camera = "b0205" (Arducam B0205, 38 mm board, 100 deg lens)
//        | "32mm"  (32 mm boards such as the Arducam UB0234, 105 deg lens)

part = "assembly";
seg = 0;
camera = "b0205";
is_b0205 = camera == "b0205";

/* [Page and camera] */
page_w = 216;          // Letter 216, A4 210 (left-right as the student sees it)
page_h = 279;          // Letter 279, A4 297 (toward the student)
frame_margin = 15;     // desk visible around the page, each side
cam_hfov = is_b0205 ? 100 : 105;  // horizontal field of view of the lens
cam_aspect = 16 / 9;   // sensor aspect (1080p modules are 16:9)
lens_drop = 8;         // how far the lens front sits below the head
lid_t = 1.6;
// The lid presses in. Four short tabs hang from its underside along the
// pod's left and right walls, the gap between each side's pair leaving room
// for the LED wires. The tabs print standing up, so bending them pulls the
// layers apart and they snapped off at the root; now they are thick and
// stiff, with a fillet at the root, and a crush rib on each one holds the
// lid by friction instead of a click. They stop above the groove that the
// pod still has for the old snap lid, so the lid fits old and new pods.
lid_tab_t = 3;         // tab thickness; the board edge is below the tab tips
lid_tab_h = 7;         // tab length below the lid, clear of the pod's old groove
lid_grip = 0.2;        // how far each crush rib stands past the pod wall
// Pod groove from the earlier snap lid (the pod keeps it; the lid no longer uses it).
lid_snap = 0.35;
snap_h = 10;
snap_len = 12;         // tab length along the wall
snap_y = 9;            // tab centres either side of the pod's middle
snap_clr = 0.1;        // gap between a tab and the pod wall
// pivot = true: the camera pod is a separate part that hangs off the end
// of the arm on a hinge clamped by a printed thumb knob, so the student can
// tilt it by hand; the clamp holds the angle. pivot = false: the older one-piece
// arm, where the board sits on sloped bosses leaning cam_tilt degrees
// toward the student.
pivot = true;
cam_tilt = pivot ? 0 : 10;
view_tilt = 15;        // tilt shown in the assembly preview (pivot only)

/* [Camera board] */
// Square hole pattern range the slots accept: 38 mm boards use 34,
// 32 mm boards use 28.
board_hole_min = is_b0205 ? 30 : 26;
board_hole_max = 36;
board_screw_d = 2.3;   // M2 clearance
// Square opening for the lens holder (and the B0205's IR LEDs beside it).
lens_hole = is_b0205 ? 27 : 21;
boss_h = 3;            // clearance under the board for solder joints

/* [IR LEDs on the camera board] */
// Some 38 mm night-vision boards have three 5 mm IR LEDs in a column at
// each side edge, standing far enough proud of the board to poke through
// the pod floor. ir_leds = true opens a slot for each column in the arm's
// floor, widening the lens opening sideways; for an arm already printed,
// cut_guide drops into the pod to mark and guide cutting the same slots.
// Measured: LEDs 19 mm tall, columns at the board edges.
ir_leds = false;
ir_led_h = 19;         // LED tips above the board's lens-side face
// LED column centre from the lens axis: half the centre-to-centre distance
// between the two columns. 17 was a guess and the hood's slots came out too
// far apart on a real board; 16 is the corrected estimate.
ir_led_x = 16;
ir_led_y = 7;          // LED pitch within a column
ir_win_x = 21;         // LED slots reach this far out from the lens axis
ir_win_y = 11;         // and this far either side of it
// The board's light sensor hangs off one edge on a wire lead; a notch off
// the lens opening at the front and back lets it poke through and see the
// room, whichever way round the board goes.
ldr_w = 7;
ldr_y = 20;

/* [Lens hood] */
// The lens front sits lens_drop below the pod and the IR LEDs further
// still. The hood presses onto the pod's underside and hides them: a
// window for the lens that widens at 45 degrees, steeper than the edge of
// the camera's view so it never shows in the picture, and a slot per LED
// column so the IR light still gets out. It holds by four short, thick
// tabs with crush ribs that push into the floor opening, so it fits a pod
// you have already printed and wired. Each tab has a solid corner block
// and a fillet at its root, and stops short of the nut pockets so nothing
// overhangs; the crush rib, not the tab, takes up the fit.
hood_h = 14;           // hood depth below the pod; LED tips end 2 mm inside
hood_win = 10;         // window half-width at the lens front, widening 45 deg below it
hood_tab_h = 3;        // tab length into the 4 mm pod floor
hood_tab_t = 2.4;      // tab thickness (6 lines at 0.4 mm)
hood_grip = 0.15;      // how far each tab's crush rib stands past the opening wall
hood_slot_w = 8;       // LED slot width; LEDs are 5 mm, so 1.5 mm play each side

/* [Hinge] */
// The arm ends in a rounded, hollow tip. Two cheeks on the back of the pod
// wrap round it, and a printed thumb knob through each cheek screws into a
// thread printed in the tip's side wall; tightening a knob squeezes that
// cheek onto the tip. The cables run through the hollow tip and straight
// into the pod through a window in its back wall, so nothing shows at the
// hinge. Nothing has to bend to assemble it, and nothing needs to be bought.
hinge_r = 11;          // tip and cheek radius round the axis
hinge_back = 13;       // hinge axis behind the pod's back wall
hinge_z = 11;          // hinge axis above the arm's underside
tip_w = 24;            // arm tip width
tip_wall = 6;          // tip side walls, threaded for the knobs
tip_len = 22;          // straight run from the arm body to the axis
cheek_t = 4;
hinge_gap = 0.3;       // total play between the cheeks and the tip
win_h = 16;            // cable window height, centred on the axis
// The threaded holes print lying on their side, so their tops sag a little;
// the clearance allows for that. Print part = "thread_test" to try the fit
// before printing the arm.
bolt_d = 14;           // printed thread, outer diameter
bolt_pitch = 3;
bolt_e = 0.7;          // thread depth is twice this
thread_clr = 0.5;      // extra all round in the printed nut thread
bolt_clr = 0.8;        // clearance hole through the cheeks
knob_d = 24;
knob_h = 7;

/* [Light switch] */
// A KCD11-size mini rocker snaps into the top of the arm, just in front of
// the column, and breaks the LED strips' 5 V lead. Cut-outs vary a little
// between makers; measure yours.
light_switch = true;
sw_w = 10;             // panel cut-out, across the arm
sw_l = 15;             // and along it
sw_panel = 2;          // arm skin the switch's clips snap under
sw_y = 30;             // switch centre, from the column axis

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
// Each column end and spigot carries a thin crush rib on every face that
// stands this far past the socket wall, so the joints press in snug and
// the stand doesn't wobble. Lower it if they won't go in, raise it if
// they still rock.
grip = 0.25;
// The riser's top socket is this much smaller per side than the other
// sockets, so the top post's spigot (printed at fit/grip) sits snug in it:
// at the plain size that join rocked, and at 0.15 it was too tight to
// press in. Only the riser changes.
riser_snug = 0.1;
rib_d = 2;
joint_len = 15;        // spigot length where column pieces meet
max_seg = 200;         // tallest piece your printer can take
riser_len = 40;        // optional extra piece if the page gets cut off

/* [Cable clips] */
// Small blocks that press into the cable channel under the base and hold
// the USB cable in it. The cable snaps into a round seat whose open side
// faces the channel ceiling, so once the clip is pressed in it can't
// come out. Measure your cable and set cable_d.
cable_d = 4;
clip_len = 12;

/* [Base] */
base_w = 150;
base_d = 150;
base_t = 15;           // was 12; the extra 3 mm all goes to deeper ballast pockets
base_r = 22;
base_front = 20;       // base front edge, ahead of the column centre
sock_depth = 10;       // grip length at the column ends (crush ribs)
// How far the column sits into the base. It deepens along with base_t, so
// the posts, the cable clips and the lens height don't change.
base_sock = base_t - 2;
// The arm's socket is deeper than the base's: at 10 mm the arm pried off
// the top post under the weight of the pod. The top post runs further up
// into the arm, so the arm (and the lens) sits arm_sock - sock_depth lower
// on the same posts; the posts don't change. The cable leaves the top of
// the post into a wide funnel that slopes into the switch pocket.
arm_sock = 18;
// Clearance per side in the arm's socket only, so the arm can be tuned
// without reprinting the post: lower it if the arm still rocks, raise it
// if the arm won't press all the way down.
arm_fit = fit;
// Cable funnel above the post: much roomier than the post's bore.
ramp_w = 16;           // across the arm (the switch pocket is 18)
ramp_d = 12;           // front-back over the post
ramp_h = 10;           // height above the top of the post
tunnel_h = 10;         // cable tunnel height along the arm (was 7); 14 mm wide

/* [Ballast pocket lids] */
// Each ballast pocket under the base closes with a printed lid that sits
// flush with the underside, so no tape or glue. A tongue on the lid's front
// edge hooks into a slot in the pocket's front wall; at the back, a springy
// strip cut into the lid carries a bump that clicks into a groove in the
// back wall. To open, push the strip toward the middle of the lid through
// the fingernail notch in the back wall, and the lid drops out.
plid_t = 2.4;          // lid thickness
plid_clr = 0.2;        // gap between the lid and the pocket wall, each side
latch_bump = 0.8;      // how far the latch bump stands proud; the groove takes up to 1.1
latch_t = 1.6;         // springy strip thickness
tongue_w = 24;         // front tongue width
pocket_w = (base_w - 3 * 10 - 16) / 2;   // 52
// Long enough for 4.75 in (121 mm) weights; the pockets now run forward
// past the column, as far as the base's rounded front corners allow.
pocket_l = 124;
pocket_h = base_t - 2;                   // depth, leaves a 2 mm roof

/* [Arm and head] */
arm_w0 = col_w + 6;    // arm section at the column
arm_h0 = arm_sock + ramp_h + 4;   // room for the deep socket, the cable funnel and a roof
arm_w1 = 20;           // arm section where it meets the pod
arm_h1 = 14;
// The camera seat slopes up toward the front; the pod grows to keep room
// above the raised front edge of the board.
seat_r = 20;           // seat is boss_h high this far behind the lens axis
seat_rise = seat_r * tan(cam_tilt);
pod = 50;              // camera pod, square
wall = 3.5;
head_t = 4;            // pod floor
pod_h = 21 + ceil(2 * seat_rise);
pod_r = 8;
wing_w = pod + 2 * (led_len + 8);   // LED wings, tip to tip
wing_d = 30;
wing_t = 7;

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
col_bottom = base_t - base_sock;
col_len = arm_z + sock_depth - col_bottom;
// Where the arm's underside actually sits on those posts.
arm_seat = arm_z - (arm_sock - sock_depth);
n_seg = ceil(col_len / max_seg);
seg_len = col_len / n_seg;

// Camera sits over the middle of the page.
reach = base_front + page_h / 2;
pod_back = reach - pod / 2;

// Height of the board's lens-side face on the lens axis, pod coordinates.
seat_z = head_t + boss_h + seat_rise;
sock_y = col_d / 2 + fit + 3;
// Hinge axis, arm coordinates.
hinge_y = pod_back - hinge_back;
tip_in = tip_w - 2 * tip_wall;            // hollow inside the tip
cheek_x = tip_w / 2 + hinge_gap / 2;       // cheek inner faces
shank_len = cheek_t + tip_wall - 0.5;
// The arm runs straight into the rounded hinge tip.
arm_end = pivot ? hinge_y - tip_len : pod_back + 6;
// Turn of the knobs in the assembly view that meshes their threads (preview only).
knob_phase = 210;
// The cable ramp reaches the tunnel floor this far ahead of the column axis.
ramp_y = sw_y - 11;
function arm_top(y) = arm_h0 + (arm_h1 - arm_h0) * (y - sock_y) / (arm_end - sock_y);

echo(str("lens height above desk: ", round(lens_h - (arm_sock - sock_depth)), " mm (",
           round(lens_h), " mm wanted; add the riser if the page edges get cut off)"));
if (pivot)
  echo(str("hinged pod: each 5 deg of tilt moves the centre of view about ",
           round(lens_h * tan(5)), " mm"));
else
  echo(str("camera tilt ", cam_tilt, " deg moves the centre of view ",
           round(lens_h * tan(cam_tilt)), " mm further from the column"));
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

// Crush ribs, one centred on each face of a column profile grown by g,
// running from z = 0 up by h. The rib tapers to nothing at the end that
// enters the socket first (lead = 1 bottom, -1 top) so it starts easily.
module ribs(g, h, lead) {
  out = fit + grip - rib_d / 2;   // rib centre outside the face
  for (p = [[col_w / 2 + g + out, 0], [-(col_w / 2 + g + out), 0],
            [0, col_d / 2 + g + out], [0, -(col_d / 2 + g + out)]])
    translate([p[0], p[1], 0]) hull() {
      translate([0, 0, lead > 0 ? 2.5 : 0]) cylinder(d = rib_d, h = h - 2.5, $fn = 12);
      translate([0, 0, lead > 0 ? 0 : h - eps]) cylinder(d = 0.2, h = eps, $fn = 6);
    }
}

// Piece i of the column. Upper pieces carry a slim spigot at the bottom
// that slides into the piece below, so the seam is the only visible line.
// Ends that go into the base or the arm, and every spigot, carry crush ribs.
module column_piece(len, spigot_below, pocket_above, ribs_below = false, ribs_above = false, snug = 0) {
  difference() {
    union() {
      linear_extrude(len) col_profile();
      if (spigot_below)
        translate([0, 0, -joint_len]) {
          linear_extrude(joint_len + eps) col_profile(-2.4 - fit);
          ribs(-2.4 - fit, joint_len - 1, 1);
        }
      if (ribs_below) ribs(0, sock_depth - 1, 1);
      if (ribs_above) translate([0, 0, len - sock_depth + 1]) ribs(0, sock_depth - 1, -1);
    }
    translate([0, 0, -joint_len - 1]) linear_extrude(len + joint_len + 2) bore_profile();
    if (pocket_above)
      translate([0, 0, len - joint_len]) linear_extrude(joint_len + 1) col_profile(-2.4 - snug);
  }
}

module post(i = seg) {
  column_piece(seg_len, i > 0, i < n_seg - 1, i == 0, i == n_seg - 1);
}

module riser() {
  column_piece(riser_len, true, true, snug = riser_snug);
}

// ---------- base ----------

module base() {
  difference() {
    translate([0, base_front - base_d / 2, 0]) soft_slab(base_w, base_d, base_t, base_r, 2);
    // Column socket.
    translate([0, 0, base_t - base_sock]) linear_extrude(base_sock + 1) col_profile(fit);
    // Cable channel on the underside, from under the column out the back.
    translate([-8, base_front - base_d - 1, -eps])
      cube([16, base_d - base_front + 1 + bore_d / 2, base_t - base_sock + 6]);
    // Ballast pockets on the underside, either side of the channel. Fill
    // with steel nuts or coins and snap a pocket_lid over each.
    for (s = [-1, 1]) translate([s * pocket_x, pocket_y, 0]) pocket_cuts();
  }
}

pocket_x = 8 + 10 + pocket_w / 2;
pocket_y = base_front - base_d + 12 + pocket_l / 2;

// One pocket with its lid slot, latch groove and fingernail notch, centred
// on the origin, +Y toward the column. Every overhang is 45 degrees or a
// short bridge, so the base still prints top side up without supports.
module pocket_cuts() {
  translate([0, 0, -eps]) linear_extrude(pocket_h) rrect(pocket_w, pocket_l, 6);
  // Front slot for the lid's tongue: flat floor that carries the tongue,
  // 45 degree ceiling.
  translate([0, pocket_l / 2, 0]) rotate([90, 0, 90])
    linear_extrude(tongue_w + 1, center = true)
      polygon([[-1, 1.0], [2.0, 1.0], [2.0, plid_t + 0.25], [-1, plid_t + 3.25]]);
  // Back groove for the latch bump: flat floor (the catch), 45 degree ceiling.
  translate([latch_x0 - 1.5, -pocket_l / 2, 0]) rotate([90, 0, 90])
    linear_extrude(latch_x1 - latch_x0 + 2)
      polygon([[1, 0.9], [-1.1, 0.9], [-1.1, plid_t + 0.2], [1, plid_t + 2.3]]);
  // Fingernail notch beside the latch strip's free end.
  translate([latch_tip - 3.5, -pocket_l / 2, 0]) rotate([90, 0, 90])
    linear_extrude(10) polygon([[1, -1], [-2, -1], [-2, plid_t + 0.5], [1, plid_t + 3.5]]);
}

// Lid for a base printed before the pocket lids (pockets 9 mm deep, no
// slot or groove). It pushes in flush and is held by six short tabs along
// the long sides, each with a crush rib like the column joints. A notch at
// each end gives a fingernail something to pull on. Raise old_lid_grip if
// it drops out, lower it if it won't push in. Pocket coordinates, desk
// side on z = 0; prints desk side down, tabs up.
old_lid_t = 2;
old_pocket_l = 100;    // pocket length in those older bases
old_lid_tab_h = 5;     // tab height above the lid, inside the 9 mm pocket
old_lid_grip = grip;
module pocket_lid_old() {
  w = pocket_w - 2 * plid_clr;
  l = old_pocket_l - 2 * plid_clr;
  t = 1.6;
  tab_len = 14;
  difference() {
    union() {
      linear_extrude(old_lid_t) rrect(w, l, 6 - plid_clr);
      for (sx = [-1, 1], y = [-30, 0, 30]) {
        translate([sx > 0 ? w / 2 - t : -w / 2, y - tab_len / 2, old_lid_t - eps])
          cube([t, tab_len, old_lid_tab_h + eps]);
        // Crush rib, tapered at the top so it starts easily.
        translate([sx * (w / 2 + plid_clr + old_lid_grip - rib_d / 2), y, old_lid_t - eps]) hull() {
          cylinder(d = rib_d, h = old_lid_tab_h - 1.5, $fn = 12);
          translate([0, 0, old_lid_tab_h - eps]) cylinder(d = 0.2, h = eps, $fn = 6);
        }
      }
    }
    // Keep the ribs on the outside of the tabs.
    for (sx = [-1, 1]) translate([sx > 0 ? w / 2 - t - 3 : -w / 2 + t, -l / 2, old_lid_t])
      cube([3, l, old_lid_tab_h + 1]);
    // Fingernail notches at both ends.
    for (sy = [-1, 1]) translate([-6, sy > 0 ? l / 2 - 2 : -l / 2 - 1, -1]) cube([12, 3, old_lid_t + 2]);
  }
}

// Lid geometry, in pocket coordinates (lid centre at the origin, desk side
// on z = 0, +Y toward the column). It prints the other way up, pocket side
// on the bed, so the tongue and the bump's catch need no support.
latch_root = -14;      // strip is fixed here and free at latch_tip
latch_tip = 9;
latch_x0 = -3;         // bump runs from latch_x0 to latch_x1
latch_x1 = 4;
module pocket_lid() {
  w = pocket_w - 2 * plid_clr;
  l = pocket_l - 2 * plid_clr;
  yb = -l / 2;
  difference() {
    union() {
      linear_extrude(plid_t) rrect(w, l, 6 - plid_clr);
      // Front tongue, on the pocket side of the lid.
      translate([-tongue_w / 2, l / 2 - 1, 1.2]) cube([tongue_w, 1 + 1.6, plid_t - 1.2]);
      // Latch bump on the strip's outer face: flat catch underneath, 45 degree lead-in on top.
      translate([latch_x0, yb, 0]) rotate([90, 0, 90]) linear_extrude(latch_x1 - latch_x0)
        polygon([[0.5, 1.0], [-latch_bump, 1.0], [-latch_bump, plid_t - latch_bump],
                 [0, plid_t], [0.5, plid_t]]);
    }
    // Slot that frees the springy strip along the back edge, and the cut at its tip.
    translate([latch_root, yb + latch_t, -1]) cube([latch_tip + 1.2 - latch_root, 1.2, plid_t + 2]);
    translate([latch_tip, yb - latch_bump - 1, -1]) cube([1.2, latch_t + latch_bump + 1 + eps, plid_t + 2]);
    // Chamfer the front bottom edge so the lid swings up past the slot's lip.
    translate([0, l / 2, 0]) rotate([45, 0, 0]) cube([w + 2, 0.85, 0.85], center = true);
  }
}

// Press-in cable clip for the base channel, built lying in its print
// orientation: the channel section on the bed (x across the channel, y up
// into the base), clip_len tall. The jaws flex in the layer plane, which
// is the strong way for a print. Crush ribs on both sides hold it in the
// channel like the column joints.
chan_w = 16;
chan_h = base_t - base_sock + 6;
module cable_clip() {
  w = chan_w - 2 * fit;
  h = chan_h - 0.3;            // sits flush with the underside, just short of the ceiling
  r = cable_d / 2 + 0.15;
  cy = h - r - 1.2;            // seat centre, height above the underside
  difference() {
    union() {
      translate([-w / 2, 0, 0]) cube([w, h, clip_len]);
      for (sx = [-1, 1], z = [2, clip_len - 3])
        translate([sx * w / 2 - (sx < 0 ? fit + grip : 0), 0.8, z]) cube([fit + grip, h - 2.4, 1]);
    }
    translate([0, cy, -1]) cylinder(r = r, h = clip_len + 2, $fn = 40);
    // Mouth of the seat: narrower than the cable so it snaps in,
    // flared at the top so it starts easily.
    translate([0, 0, -1]) linear_extrude(clip_len + 2)
      polygon([[-0.43 * cable_d, cy], [0.43 * cable_d, cy], [0.43 * cable_d, h - 0.8],
               [0.43 * cable_d + 0.8, h + eps], [-0.43 * cable_d - 0.8, h + eps], [-0.43 * cable_d, h - 0.8]]);
    // Lead-in chamfer on the edges that go into the channel first.
    for (sx = [-1, 1]) translate([sx * w / 2, h, -1]) rotate([0, 0, 45])
      cube([1.4, 1.4, clip_len + 2], center = false);
  }
}

// ---------- arm and head ----------

// Thin slice of the arm's rounded section at y, bottom on z = 0.
module arm_slice(y, w, h) {
  translate([0, y, 0]) rotate([90, 0, 0])
    linear_extrude(0.01, center = true) translate([0, h / 2]) rrect(w, h, min(5, h / 2 - eps));
}

module arm() {
  difference() {
    union() {
      hull() {
        arm_slice(-sock_y, arm_w0, arm_h0);
        arm_slice(sock_y, arm_w0, arm_h0);
        if (pivot) arm_slice(arm_end, tip_w, hinge_z + hinge_r);
        else arm_slice(pod_back + 6, arm_w1, arm_h1);
      }
      // Straight-sided tip ending in a round nose on the hinge axis.
      if (pivot) hull() {
        arm_slice(arm_end, tip_w, hinge_z + hinge_r);
        translate([0, hinge_y, hinge_z]) rotate([0, 90, 0]) cylinder(r = hinge_r, h = tip_w, center = true);
      }
      if (!pivot) head();
    }
    // Column socket underneath.
    translate([0, 0, -eps]) linear_extrude(arm_sock) col_profile(arm_fit);
    // Wide funnel from the top of the post's bore down and forward into the
    // switch pocket (or the tunnel), so the cable pushed up the column turns
    // the corner without snagging. A ledge round it still stops the post.
    hull() {
      translate([0, 0, arm_sock - eps]) linear_extrude(ramp_h) rrect(ramp_w, ramp_d, 3);
      translate([-ramp_w / 2, ramp_y, head_t])
        cube([ramp_w, eps, light_switch ? ramp_h + 8 : tunnel_h]);
    }
    // Cable tunnel from the socket to the pod. On the hinged arm its last
    // few mm taper into the narrower, taller tip hollow so nothing catches.
    translate([-bore_w / 2, ramp_y - eps, head_t])
      cube([bore_w, (pivot ? arm_end - 8 : pod_back + 8) - ramp_y + eps, tunnel_h]);
    if (pivot) hull() {
      translate([-bore_w / 2, arm_end - 8 - eps, head_t]) cube([bore_w, eps, tunnel_h]);
      translate([-tip_in / 2, arm_end - 4, hinge_z - win_h / 2]) cube([tip_in, eps, win_h]);
    }
    // Hinged arm: the tunnel opens into the hollow tip, which is open at
    // its rounded end facing the pod's cable window.
    if (pivot) translate([-tip_in / 2, arm_end - 4, hinge_z - win_h / 2])
      cube([tip_in, tip_len + hinge_r + 6, win_h]);
    if (pivot) hinge_holes();
    if (!pivot) head_cuts();
    if (light_switch) switch_cuts();
  }
}

// Snap-in mini rocker on top of the arm. A through cut-out the size of the
// switch body under a thin skin, and a wider pocket below that opens into
// the cable tunnel, leaves room for the clips, the tabs and the cables
// passing beside it.
module switch_cuts() {
  top = arm_top(sw_y);
  translate([-sw_w / 2, sw_y - sw_l / 2, top - sw_panel - 1]) cube([sw_w, sw_l, sw_panel + 6]);
  translate([-9, sw_y - 11, 2]) cube([18, 22, top - sw_panel - 2]);
}

// A printed nut thread in each side wall of the tip, with a lead-in.
module hinge_holes() {
  for (s = [-1, 1]) translate([s * (tip_w / 2 + eps), hinge_y, hinge_z]) rotate([0, -s * 90, 0]) {
    thread(tip_wall + 2 * eps, thread_clr);
    cylinder(d1 = bolt_d + 1, d2 = bolt_d - 2 * bolt_e, h = 1.5, $fn = 48);
  }
}

// Single-start printed thread along +Z: a circle swept round off-centre
// makes a rounded helix that prints well at this size. grow opens it up
// for the nut.
module thread(len, grow = 0) {
  linear_extrude(height = len, twist = -360 * len / bolt_pitch,
                 slices = ceil(len / bolt_pitch * 36), convexity = 6)
    translate([bolt_e, 0]) circle(r = bolt_d / 2 - bolt_e + grow, $fn = 48);
}

// A short piece of the tip's side wall with its threaded hole, printed the
// same way up as the arm, to check that a knob runs in freely.
module thread_test() {
  difference() {
    translate([0, -12, 0]) cube([tip_wall, 24, hinge_z + hinge_r]);
    translate([-eps, 0, hinge_z]) rotate([0, 90, 0]) {
      thread(tip_wall + 2 * eps, thread_clr);
      cylinder(d1 = bolt_d + 1, d2 = bolt_d - 2 * bolt_e, h = 1.5, $fn = 48);
    }
  }
}

// Thumb knob: a knurled head on a threaded shank. Prints head down.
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
    // Chamfered tip.
    cylinder(d1 = bolt_d + 2 * shank_len, d2 = bolt_d - 2 * bolt_e - 1, h = shank_len, $fn = 48);
  }
}

// The camera pod as its own part, arm coordinates: the old pod and LED
// wings with two hinge cheeks on the back, bored for the knobs, and a
// window in the back wall where the cables come in from the arm tip.
module pod_part() {
  difference() {
    union() {
      head();
      for (s = [-1, 1]) {
        x0 = s > 0 ? cheek_x : -cheek_x - cheek_t;
        hull() {
          translate([x0, pod_back, 0]) cube([cheek_t, 2, pod_h - 1]);
          translate([x0, hinge_y, hinge_z]) rotate([0, 90, 0]) cylinder(r = hinge_r, h = cheek_t);
        }
      }
    }
    head_cuts();
    translate([0, hinge_y, hinge_z]) rotate([0, 90, 0])
      cylinder(d = bolt_d + bolt_clr, h = 2 * (cheek_x + cheek_t) + 2, center = true, $fn = 48);
    translate([-tip_in / 2, pod_back - 1, hinge_z - win_h / 2]) cube([tip_in, wall + 2, win_h]);
  }
}

// LED pockets under the wings, with a shallow step for the diffuser.
module led_pockets() {
  for (s = [-1, 1]) {
    x = s * (pod / 2 + 2 + led_len / 2);
    translate([x - led_len / 2 - 0.3, -(led_w + 0.6) / 2, -eps])
      cube([led_len + 0.6, led_w + 0.6, led_depth + diffuser_t]);
    translate([x - led_len / 2 - 2, -(led_w + 4) / 2, -eps])
      cube([led_len + 4, led_w + 4, diffuser_t + 0.1]);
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
      // Slotted bosses for the camera board stay solid, topped by the
      // sloped seat.
      intersection() {
        for (a = [45 : 90 : 315]) rotate(a) board_slot(6, pod_h);
        below_seat();
      }
    }
    translate([0, 0, pod_h - lid_t]) linear_extrude(lid_t + 1) rrect(pod - 5, pod - 5, pod_r - 2.5);
    // Grooves for the lid's snap bumps, and a fingernail notch at the
    // front to lift the lid back out.
    for (s = [-1, 1]) mirror([s < 0 ? 1 : 0, 0, 0])
      translate([(pod - 7) / 2, 0, pod_h - lid_t]) snap_groove();
    translate([-5, (pod - 5) / 2 - eps, pod_h - lid_t]) cube([10, 1.2, lid_t + 1]);
    // Lens opening.
    translate([-lens_hole / 2, -lens_hole / 2, -eps])
      cube([lens_hole, lens_hole, head_t + 1]);
    // Windows beside it for the board's IR LEDs.
    if (ir_leds || pivot)
      ir_cuts(-eps, head_t + 1, 0, seat_z * tan(cam_tilt));
    // Screw slots through boss and floor (nut goes under the floor).
    for (a = [45 : 90 : 315]) rotate(a)
      translate([0, 0, -eps]) board_slot(board_screw_d, pod_h);
    led_pockets();
    // A closed wire tunnel from the inner end of each pocket, through the
    // pod wall and up into the pod, so the leads and the jumper between
    // the strips run inside the pod, not under it.
    for (s = [-1, 1]) mirror([s < 0 ? 1 : 0, 0, 0]) {
      x0 = pod / 2 - wall + 0.5;   // clear of the IR LED slots
      translate([x0, -2, 1.2]) cube([pod / 2 + 5 - x0, 4, 4]);
      translate([x0, -2, 1.2]) cube([2, 4, 7.3]);
      translate([x0 - 1, -2, head_t + 0.8]) cube([3, 4, 3.7]);
    }
  }
}

module lid() {
  soft_slab(pod - 5.4, pod - 5.4, lid_t, pod_r - 2.7, 0.6);
  for (s = [-1, 1], y = [-snap_y, snap_y]) mirror([s < 0 ? 1 : 0, 0, 0])
    translate([(pod - 7) / 2 - snap_clr, y, 0]) lid_tab();
}

// One stiff lid tab, outer face on x = 0, lid underside on z = 0: a 45
// degree lead-in at the tip, a fillet at the root, and a crush rib that
// tapers to nothing at the tip so it starts easily.
module lid_tab() {
  f = 2;               // root fillet
  rotate([90, 0, 0]) linear_extrude(snap_len, center = true)
    polygon([[0, eps], [0, -lid_tab_h + 0.8], [-0.8, -lid_tab_h], [-lid_tab_t, -lid_tab_h],
             [-lid_tab_t, -f], [-lid_tab_t - f, eps]]);
  translate([snap_clr + lid_grip - rib_d / 2, 0, -lid_tab_h + 0.5]) hull() {
    translate([0, 0, 2]) cylinder(d = rib_d, h = lid_tab_h - 2.5 + eps, $fn = 12);
    cylinder(d = 0.2, h = eps, $fn = 6);
  }
}

// Bump profile of the earlier snap lid, which sets the pod's groove: a
// gentle lead-in at the tip, a 45 degree catch above it. Profile in (out
// from the tab face, height above the tab tip).
snap_lead = 1.2;       // lead-in height
snap_flat = 0.3;
snap_tip = 0.6;        // straight run below the lead-in
function snap_bump_top() = snap_tip + snap_lead + snap_flat + lid_snap;
module snap_profile(b, grow = 0) {
  polygon([[-1, snap_tip - grow], [0, snap_tip - grow], [b + grow, snap_tip + snap_lead],
           [b + grow, snap_tip + snap_lead + snap_flat],
           [0, snap_bump_top() + grow], [-1, snap_bump_top() + grow]]);
}

// Groove in the pod wall that the bump drops into, wall face at x = 0,
// lid underside at z = 0. 45 degree faces both sides so it prints upright.
module snap_groove() {
  d = lid_snap + 0.25;
  z0 = -snap_h + snap_tip + snap_lead / 2;
  z1 = -snap_h + snap_bump_top();   // catch edge
  translate([0, 0, 0]) rotate([90, 0, 0]) linear_extrude(2 * snap_y + snap_len + 2, center = true)
    polygon([[-eps, z0 - d], [d, z0], [d, z1 - d], [-eps, z1]]);
}

// Drops onto the pod floor of an arm printed without the IR LED slots,
// keyed into the lens opening; its cut-outs show where to drill and file
// the floor away. Built in pod coordinates.
// Everything under the camera seat: a plane through seat_z on the lens
// axis, rising toward the front by cam_tilt. Pod coordinates.
module below_seat() {
  translate([0, 0, seat_z]) rotate([cam_tilt, 0, 0])
    translate([-pod, -pod, -2 * pod]) cube([2 * pod, 2 * pod, 2 * pod]);
}

// LED slots beside the lens opening and the light sensor notches, from z0
// up by h; grow pushes the LED slots further out, fwd stretches them toward
// the front for LEDs leaning with a tilted board.
module ir_cuts(z0, h, grow = 0, fwd = 0) {
  for (s = [-1, 1]) {
    translate([s > 0 ? lens_hole / 2 - eps : -ir_win_x - grow, -ir_win_y, z0])
      cube([ir_win_x + grow - lens_hole / 2 + eps, 2 * ir_win_y + fwd, h]);
    translate([-ldr_w / 2, s > 0 ? lens_hole / 2 - eps : -ldr_y, z0])
      cube([ldr_w, ldr_y - lens_hole / 2 + eps, h]);
  }
}

module cut_guide() {
  t = 3;
  difference() {
    union() {
      translate([0, 0, head_t]) linear_extrude(t) rrect(pod - 7.6, pod - 7.6, pod_r - 3.8);
      translate([0, 0, head_t - 2]) linear_extrude(2 + eps) rrect(lens_hole - 0.6, lens_hole - 0.6, 0.5);
    }
    for (a = [45 : 90 : 315]) rotate(a) translate([0, 0, head_t - 1]) board_slot(7, t + 2);
    translate([0, 0, head_t - 3]) cylinder(d = 14, h = t + 4);
    ir_cuts(head_t - 1, t + 2, 2);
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

// ---------- lens hood ----------

// Pod coordinates: pod underside on z = 0, lens axis at the origin, the
// hood below. Prints the other way up, tabs on top.
// One hood tab in the +X +Y corner of the floor opening, root on z = 0: a
// bar along the front (or back) edge from the light sensor notch to the
// corner, ending in a solid corner block, with a 45 degree fillet inside
// the root and a crush rib on the outer face. The outer corner is cut back
// so the tab never sits over the nut pocket below it.
module hood_tab() {
  b = lens_hole / 2 - fit;                 // outer faces
  t = min(hood_tab_t, b - 8.7);            // clear of the lens holder
  a = ldr_w / 2 + 1;                       // clear of the light sensor notch
  i = b - t;                               // inner face
  s = min(2 * b - 0.8, board_hole_min - 6);   // outer corner cut, x + y <= s
  g = 1;                                   // root fillet
  linear_extrude(hood_tab_h)
    polygon([[a, i], [i - 1, i], [i, i - 1], [b, i - 1], [b, s - b], [s - b, b], [a, b]]);
  // Root fillet along the bar's inner face. (None under the corner block:
  // the IR LEDs pass just below it.)
  translate([a, i, 0]) rotate([90, 0, 90]) linear_extrude(i - 1 - a)
    polygon([[0, 0], [-g, 0], [0, g]]);
  // Crush rib, tapering to nothing at the top so it starts easily.
  translate([(a + s - b) / 2, b + fit + hood_grip - rib_d / 2, 0]) hull() {
    cylinder(d = rib_d, h = hood_tab_h - 1.2, $fn = 12);
    translate([0, 0, hood_tab_h - eps]) cylinder(d = 0.2, h = eps, $fn = 6);
  }
}

module hood() {
  difference() {
    union() {
      // Body with a soft bottom edge.
      translate([0, 0, -hood_h]) hull() {
        translate([0, 0, 1.5]) linear_extrude(hood_h - 1.5) rrect(pod - 4, pod, pod_r);
        linear_extrude(hood_h) rrect(pod - 7, pod - 3, pod_r - 1.5);
      }
      // Tabs into the front and back edges of the floor opening, either
      // side of the light sensor notch.
      for (sy = [-1, 1], sx = [-1, 1]) mirror([0, sy < 0 ? 1 : 0, 0]) mirror([sx < 0 ? 1 : 0, 0, 0])
        translate([0, 0, -eps]) hood_tab();
    }
    // Lens window: straight round the barrel, then widening at 45 degrees.
    // The cuts stop at the hood's top face so they leave the tabs whole.
    translate([0, 0, -lens_drop - eps]) linear_extrude(lens_drop + 2 * eps) rrect(2 * hood_win, 2 * hood_win, 3);
    w2 = hood_win + hood_h - lens_drop;
    hull() {
      translate([0, 0, -lens_drop]) linear_extrude(eps) rrect(2 * hood_win, 2 * hood_win, 3);
      translate([0, 0, -hood_h - eps]) linear_extrude(eps) rrect(2 * w2, 2 * w2, 3 + hood_h - lens_drop);
    }
    // A slot for each column of IR LEDs, and the light sensor notches.
    for (sx = [-1, 1]) translate([sx * ir_led_x, 0, -hood_h - 1])
      linear_extrude(hood_h + 1 + eps) hull() for (j = [-1, 1]) translate([0, j * ir_led_y]) circle(d = hood_slot_w);
    for (sy = [-1, 1]) translate([-ldr_w / 2, sy > 0 ? lens_hole / 2 - 1 : -ldr_y, -hood_h - 1])
      cube([ldr_w, ldr_y - lens_hole / 2 + 1, hood_h + 2]);
    // Room for the board's nuts and screw ends under the pod floor.
    for (a = [45 : 90 : 315]) rotate(a) translate([0, 0, -4]) board_slot(7.5, 4 + eps);
  }
}

// ---------- stand-in hardware for the preview ----------

// Pod coordinates, on the tilted seat.
module camera_dummy() {
  bw = is_b0205 ? 38 : 32;
  translate([0, 0, seat_z]) rotate([cam_tilt, 0, 0]) {
    color([0.1, 0.1, 0.12]) translate([-bw / 2, -bw / 2, 0]) cube([bw, bw, 1.6]);
    color("black") {
      translate([-8.5, -8.5, -6]) cube([17, 17, 6]);
      translate([0, 0, -seat_z - lens_drop]) cylinder(d = 14, h = seat_z + lens_drop);
    }
  }
}

// A night-vision board on the floor bosses, LEDs pointing down through the
// floor. Pod coordinates.
module ir_board_dummy() {
  translate([0, 0, seat_z]) rotate([cam_tilt, 0, 0]) {
    color([0.1, 0.1, 0.12]) translate([-19, -19, 0]) cube([38, 38, 1.6]);
    color("black") {
      translate([-8.5, -8.5, -6]) cube([17, 17, 6]);
      translate([0, 0, -seat_z - lens_drop]) cylinder(d = 14, h = seat_z + lens_drop);
    }
    color([0.85, 0.9, 0.95]) for (s = [-1, 1], j = [-1 : 1])
      translate([s * ir_led_x, j * ir_led_y, 0]) mirror([0, 0, 1]) {
        cylinder(d = 5.8, h = 1);
        cylinder(d = 5, h = ir_led_h - 2.5);
        translate([0, 0, ir_led_h - 2.5]) sphere(d = 5);
      }
  }
}

module page_dummy() {
  color("white")
    translate([-page_w / 2, base_front, 0]) cube([page_w, page_h, 0.3]);
}

// The pod and everything it carries, arm coordinates.
module pod_group() {
  color([0.93, 0.93, 0.91]) if (pivot) pod_part(); else children();
  color([0.25, 0.25, 0.27]) translate([0, reach, pod_h - lid_t]) lid();
  if (pivot) color([0.25, 0.25, 0.27]) translate([0, reach, 0]) hood();
  translate([0, reach, 0]) if (ir_leds || pivot) ir_board_dummy(); else camera_dummy();
  color([1, 0.95, 0.75]) for (s = [-1, 1])
    translate([s * (pod / 2 + 2 + led_len / 2) - led_len / 2, reach - led_w / 2, -0.4])
      cube([led_len, led_w, 0.8]);
}

module assembly() {
  c = [0.93, 0.93, 0.91];   // matte white PLA look
  color(c) base();
  for (i = [0 : n_seg - 1])
    color(c) translate([0, 0, col_bottom + i * seg_len]) post(i);
  translate([0, 0, arm_seat]) {
    color(c) arm();
    if (pivot)
      translate([0, hinge_y, hinge_z]) rotate([view_tilt, 0, 0]) translate([0, -hinge_y, -hinge_z])
        pod_group();
    else pod_group();
    if (pivot) for (sd = [-1, 1]) color([0.25, 0.25, 0.27])
      translate([sd * (cheek_x + cheek_t), hinge_y, hinge_z]) rotate([0, -sd * 90, 0])
        rotate(knob_phase) translate([0, 0, -knob_h]) knob();
    if (light_switch) color([0.15, 0.15, 0.17])
      translate([-7.5, sw_y - 10.5, arm_top(sw_y)]) hull() {
        cube([15, 21, 1.5]);
        translate([2.5, 3, 0]) cube([10, 15, 4]);
      }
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
else if (part == "pod") translate([0, -reach, 0]) pod_part();
else if (part == "knob") knob();
else if (part == "thread_test") thread_test();
// The lid prints top face down, tabs pointing up; 100% infill or 4+ walls.
else if (part == "lid") translate([0, 0, lid_t]) rotate([180, 0, 0]) lid();
else if (part == "diffuser") diffuser();
else if (part == "cable_clip") cable_clip();
// The hood prints bottom face down, tabs pointing up.
else if (part == "hood") translate([0, 0, hood_h]) hood();
// Pocket lids print pocket side down; print two.
else if (part == "pocket_lid") translate([0, 0, plid_t]) rotate([180, 0, 0]) pocket_lid();
// Lid for an older base without the lid slot and groove; desk side down, print two.
else if (part == "pocket_lid_old") pocket_lid_old();
// The guide prints upside down, key pointing up.
else if (part == "cut_guide") translate([0, 0, head_t + 3]) rotate([180, 0, 0]) cut_guide();
