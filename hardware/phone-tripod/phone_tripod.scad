// MyTutor phone tripod.
//
// A printed tripod that holds a phone above and behind the top edge of the
// page, tipped forward so its rear camera looks down at the whole letter
// page. The phone lies on its back in a tilting tray and gravity holds it
// against the low lip, so it works with any case and needs no clamp.
// The tray tilts on a hinge locked by two printed thumb knobs, the same
// knobs as the overhead camera arm (../camera-arm/stl/knob.stl fits).
//
// Coordinates: the stand's hub is at x = y = 0, +y runs toward the student
// across the page, +z is up, the desk is z = 0. The page lies in front of
// the stand, top edge toward it, and the app straightens the slanted view.
//
// part = "assembly" (preview) | "hub" | "leg" | "tray" | "knob"

part = "assembly";

/* [Phone] */
// Defaults are a 6.1" phone in a case (iPhone 15/16 size). Measure yours.
phone_len = 150;       // long side, incl. case
phone_w = 75;          // short side, incl. case
phone_t = 10;          // thickness, incl. case
// Main (1x) rear lens centre, measured on the back of the phone:
lens_from_top = 20;    // to the top end (the end the cameras are at)
lens_from_side = 20;   // to the nearer long side
// Landscape puts the page's width across the camera's wide axis, so the
// phone can sit lower and still see the whole page. Portrait also works,
// but needs a taller stand (see README).
landscape = true;

/* [Camera] */
// Field of view of the camera stream the browser gets. Phone 1x cameras are
// about 67 x 53 deg at 4:3; a 16:9 stream crops the short side to ~41.
cam_long_fov = 64;     // along the phone's long side, degrees
cam_short_fov = 41;    // along the short side, degrees

/* [Placement] */
// Found with the fit check below: lens 260 mm above the desk, tipped 36 deg
// from straight down, page top edge 85 mm in front of the lens. The page
// then fills about 90% of the frame on its tightest side.
cam_h = 260;           // lens height above the desk
tilt = 36;             // camera axis from straight down (tray from level)
page_gap = 85;         // lens to the page's top edge, along the desk
page_w = 216;          // letter; A4 is 210 x 297
page_h = 279;

/* [Tripod] */
splay = 28;            // legs out from vertical
leg_az = [180, 60, -60];  // leg directions, degrees from +y (toward the page)
leg_t = 16;            // leg width in the splay plane
leg_w = 14;            // leg thickness (its print height)
sp_len = 22;           // spigot length in the hub socket
sp_b = 10;             // spigot width; the 3 mm shoulders each side stop it
sock_clr = 0.2;        // socket clearance all round
// Crush ribs in each socket stand this far into the leg's path. If a leg is
// too tight to push in, lower it to 0.1; if it wobbles, raise it to 0.3.
leg_grip = 0.2;
hub_r = 18;
sock_r0 = 11;          // socket tops off the hub axis
hub_wall = 3;
hub_drop = 20;         // hub's flat bottom below its centre
neck_h = 50;           // hub top to the hinge axis
neck_d = 18;           // neck depth (y); its width is tip_w

/* [Hinge] */
// Same printed thread and knobs as the camera arm's pod hinge.
hinge_r = 11;
tip_w = 24;
cheek_t = 4;
hinge_gap = 0.3;
bolt_d = 14;
bolt_pitch = 3;
bolt_e = 0.7;
thread_clr = 0.5;
bolt_clr = 0.8;
knob_d = 24;
knob_h = 7;
shank_len = cheek_t + 6 - 0.5;   // matches ../camera-arm knob.stl

/* [Tray] */
plate_t = 4;
lip_t = 4;
lip_h = phone_t + 2;   // lip and end stop above the plate
fit = 1;               // play at the end stop
lens_clear = 14;       // tray front edge stays this far behind the lens
wall = 3;

$fn = 48;
eps = 0.01;

// Phone as it lies on the tray: "across" runs along x, "up" runs up the slope.
across_len = landscape ? phone_len : phone_w;
up_len = landscape ? phone_w : phone_len;
lens_x_end = landscape ? lens_from_top : lens_from_side;   // from the -x end
lens_up = landscape ? lens_from_side : lens_from_top;      // from the high edge
fov_x = landscape ? cam_long_fov : cam_short_fov;          // across the page
fov_y = landscape ? cam_short_fov : cam_long_fov;          // along the page

// Tray, in its own frame: u up the slope, x across, w off the plate; the
// origin is the hinge axis. The phone's low edge rests on the lip at u = -pivot_u.
plate_w0 = hinge_r + 1.5;
w_s = plate_w0 + plate_t;                 // plate top: the phone's back
lens_from_lip = up_len - lens_up;
tray_depth = lens_from_lip - lens_clear;  // lip to the tray's front edge
pivot_u = min(up_len / 2, tray_depth - hinge_r - 2);
lens_u = lens_from_lip - pivot_u;
stop_x = -across_len / 2 - fit;           // the phone is centred over the hub
lens_x = -across_len / 2 + lens_x_end;
tray_x0 = stop_x - wall;
tray_x1 = across_len / 2 + 6;

// Stand heights follow from the lens height and tilt.
lens_dz = lens_u * sin(tilt) + w_s * cos(tilt);
lens_dy = lens_u * cos(tilt) - w_s * sin(tilt);
sock_z0 = 6;                              // socket tops above the hub centre
hub_top = sock_z0 + hub_wall;
axis_z = cam_h - lens_dz;
hub_z = axis_z - neck_h - hub_top;
cam = [lens_x, lens_dy, cam_h];
page_y0 = cam[1] + page_gap;

// Leg: socket top P0 in the leg's plane (r out, z up from the hub centre),
// running down D = (sin, -cos) to the desk.
function ground_k(x) = (hub_z + sock_z0 + x * sin(splay)) / cos(splay);
leg_len = ground_k(-leg_t / 2);
foot_r = sock_r0 + (hub_z + sock_z0) * tan(splay);

// Page fit: the page corners in the camera frame, as a fraction of the
// half-frame (1 = on the edge of the picture).
cf = [0, sin(tilt), -cos(tilt)];
cu = [0, cos(tilt), sin(tilt)];
function frac(p) = let(d = p - cam, f = d * cf)
  max(abs(d[0]) / f / tan(fov_x / 2), abs(d * cu) / f / tan(fov_y / 2));
corners = [for (x = [-1, 1], y = [0, 1]) [lens_x + x * page_w / 2, page_y0 + y * page_h, 0]];
page_fill = max([for (c = corners) frac(c)]);

echo(str("lens ", round(cam_h), " mm up, ", round(page_gap), " mm behind the page; hinge axis ", round(axis_z), " mm"));
echo(str("page reaches ", round(page_fill * 100), "% of the half-frame", page_fill > 0.95 ? "  <-- too tight: raise cam_h or page_gap" : ""));
echo(str("leg length ", round(leg_len + sp_len), " mm (print diagonally if your bed is smaller); feet ", round(foot_r), " mm out"));
echo(str("tray ", round(tray_depth + lip_t), " mm deep, pivot ", round(pivot_u), " mm above the lip"));

module rrect(w, d, r) { offset(r) square([w - 2 * r, d - 2 * r], center = true); }

// ---------- Hub ----------

module leg_frame(az) {
  translate([0, 0, hub_z]) rotate(90 - az) translate([sock_r0, 0, sock_z0]) rotate([0, -splay, 0]) children();
}

module boss() {
  translate([-(sp_b / 2 + hub_wall), -(leg_w / 2 + hub_wall), -sp_len]) cube([sp_b + 2 * hub_wall, leg_w + 2 * hub_wall, sp_len + hub_wall]);
}

module socket() {
  difference() {
    translate([-(sp_b / 2 + sock_clr), -(leg_w / 2 + sock_clr), -sp_len - 1]) cube([sp_b + 2 * sock_clr, leg_w + 2 * sock_clr, sp_len + 1]);
    // Crush ribs on the two flat faces.
    for (sx = [-1, 1], sy = [-1, 1])
      translate([sx * sp_b / 4 - 0.75, sy > 0 ? leg_w / 2 - leg_grip : -leg_w / 2 - sock_clr - 1, -sp_len - 1])
        cube([1.5, sock_clr + leg_grip + 1, sp_len - 1]);
  }
}

module tip() {
  translate([-tip_w / 2, 0, axis_z]) rotate([0, 90, 0]) cylinder(r = hinge_r, h = tip_w);
}

module hub() {
  difference() {
    union() {
      hull() {
        // Flat bottom, below the socket bosses, so the hub prints upright.
        translate([0, 0, hub_z - hub_drop]) cylinder(r = hub_r, h = hub_top + hub_drop);
        for (a = leg_az) leg_frame(a) boss();
      }
      // Neck tapering up into the hinge tip.
      hull() {
        translate([-tip_w / 2 - 3, -neck_d / 2 - 3, hub_z + hub_top - 1]) cube([tip_w + 6, neck_d + 6, 1]);
        translate([-tip_w / 2, -neck_d / 2, axis_z - hinge_r - 6]) cube([tip_w, neck_d, 1]);
      }
      translate([-tip_w / 2, -neck_d / 2, axis_z - hinge_r - 6]) cube([tip_w, neck_d, hinge_r + 6]);
      tip();
    }
    for (a = leg_az) leg_frame(a) {
      socket();
      // A shallow seat for the leg below its shoulder.
      translate([-(leg_t / 2 + sock_clr), -(leg_w / 2 + sock_clr), -sp_len - 100])
        cube([leg_t + 2 * sock_clr, leg_w + 2 * sock_clr, 100]);
    }
    // Threaded holes for the knobs, one from each side, with a lead-in.
    for (s = [-1, 1]) translate([s * (tip_w / 2 + eps), 0, axis_z]) rotate([0, -s * 90, 0]) {
      thread(tip_w / 2 - 1, thread_clr);
      cylinder(d1 = bolt_d + 1, d2 = bolt_d - 2 * bolt_e, h = 1.5);
    }
  }
}

// ---------- Leg ----------

// Profile in the leg's plane: x across the leg, y along it (0 = spigot top,
// negative down). Extruded leg_w thick, it prints flat on its side.
module leg2d() {
  ch = 1;
  offset(r = 1.5) offset(delta = -1.5) union() {
    polygon([[-sp_b / 2 + ch, 0], [sp_b / 2 - ch, 0], [sp_b / 2, -ch],
             [sp_b / 2, -sp_len - eps], [-sp_b / 2, -sp_len - eps], [-sp_b / 2, -ch]]);
    polygon([[-leg_t / 2, -sp_len], [leg_t / 2, -sp_len],
             [leg_t / 2, -ground_k(leg_t / 2)], [-leg_t / 2, -ground_k(-leg_t / 2)]]);
  }
}

module leg_print() { linear_extrude(height = leg_w) leg2d(); }

module leg_in_place(az) {
  leg_frame(az) rotate([90, 0, 0]) linear_extrude(height = leg_w, center = true) leg2d();
}

// ---------- Tray ----------

module tray_local() {
  u0 = -pivot_u - lip_t;
  u1 = tray_depth - pivot_u;
  difference() {
    union() {
      // Plate the phone's back lies on.
      translate([tray_x0, u0, plate_w0]) cube([tray_x1 - tray_x0, u1 - u0, plate_t]);
      // Low lip the phone's edge rests on.
      translate([tray_x0, u0, plate_w0]) cube([tray_x1 - tray_x0, lip_t, plate_t + lip_h]);
      // End stop that puts the lens in the same place every time.
      translate([tray_x0, u0, plate_w0]) cube([wall, u1 - u0, plate_t + lip_h]);
      // Hinge cheeks either side of the hub's tip.
      for (s = [-1, 1]) {
        x = s > 0 ? tip_w / 2 + hinge_gap / 2 : -tip_w / 2 - hinge_gap / 2 - cheek_t;
        hull() {
          translate([x, 0, 0]) rotate([0, 90, 0]) cylinder(r = hinge_r, h = cheek_t);
          translate([x, -hinge_r, plate_w0]) cube([cheek_t, 2 * hinge_r, eps]);
        }
      }
    }
    // Knob clearance holes, teardropped toward +u (up when printed on the lip).
    for (s = [-1, 1]) translate([s > 0 ? tip_w / 2 - 1 : -tip_w / 2 - cheek_t - 2, 0, 0]) rotate([0, 90, 0])
      linear_extrude(height = cheek_t + 3) rotate(90) hull() {
        circle(d = bolt_d + bolt_clr);
        translate([(bolt_d + bolt_clr) / 2 * sqrt(2) - eps, 0]) square(eps, center = true);
      }
    // Notches for a rubber band across the phone, if wanted.
    for (x = [tray_x0 + wall + 12, tray_x1 - 12])
      translate([x - 3, u1 - 4, plate_w0 - 1]) cube([6, 5, plate_t + 2]);
  }
}

module tray_in_place(t = tilt) {
  translate([0, 0, axis_z]) rotate([t, 0, 0]) children();
}

// Prints standing on the back of its lip: plate, stop and cheeks all vertical.
module tray_print() {
  translate([0, 0, pivot_u + lip_t]) rotate([90, 0, 0]) tray_local();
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

module phone_local() {
  translate([-across_len / 2, -pivot_u, w_s]) {
    color("#2b2d31") cube([across_len, up_len, phone_t]);
    // Lens bump, on the underside.
    color("#111") translate([lens_x_end, lens_from_lip, -1.2]) cylinder(d = 12, h = 1.2 + eps);
  }
}

module view_cone() {
  tx = tan(fov_x / 2); ty = tan(fov_y / 2);
  dirs = [for (a = [[-1, -1], [1, -1], [1, 1], [-1, 1]]) cf + a[0] * tx * [1, 0, 0] + a[1] * ty * cu];
  pts = [cam, for (d = dirs) cam + d * (-cam[2] / d[2])];
  color("#4a90d9", 0.12) polyhedron(pts, [[0, 2, 1], [0, 3, 2], [0, 4, 3], [0, 1, 4], [1, 2, 3, 4]]);
}

module assembly() {
  color("#e9e4d8") translate([lens_x - page_w / 2, page_y0, 0]) cube([page_w, page_h, 0.3]);
  color("#3a6ea5") hub();
  color("#3a6ea5") for (a = leg_az) leg_in_place(a);
  tray_in_place() {
    color("#f2a541") tray_local();
    phone_local();
    color("#f2a541") for (s = [-1, 1])
      translate([s * (tip_w / 2 + hinge_gap / 2 + cheek_t), 0, 0]) rotate([0, -s * 90, 0]) translate([0, 0, -knob_h]) knob();
  }
  view_cone();
}

if (part == "assembly") assembly();
else if (part == "hub") translate([0, 0, hub_drop - hub_z]) hub();   // prints upright
else if (part == "leg") leg_print();
else if (part == "tray") tray_print();
else if (part == "knob") knob();
