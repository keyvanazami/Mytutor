# Phone tripod

A 3D-printable tripod that holds a phone above and behind the top edge of the
page, tipped forward so its rear camera sees the whole letter page. It's the
phone alternative to the USB camera stand in [`../camera-arm`](../camera-arm):
nothing to wire, and nothing to buy but the phone you already have.

![Tripod with a phone, and the camera's view over a letter page](preview.png)
![Side view: the camera looks down and forward, clear of the legs](side.png)

The phone lies on its back in a tilting tray, cameras at the front edge, and
gravity holds it against the low lip, so it takes any case and needs no clamp
or spring. The cameras hang past the front of the tray, so nothing is in the
way of the lens. An end stop puts the lens in the same spot every time.
The tray tilts on a hinge locked by two printed thumb knobs, the same knobs
as the camera arm.

Compared with the overhead arm, the camera sees the page at a slant (36° from
straight down by default), so the far edge of the page is seen at about 60% of the
near edge's resolution. The app's page straightening flattens it. All three
feet stay behind the page and out of the picture, and the phone sits behind
the page, so it doesn't shade it under a ceiling light.

## Printed parts

STLs are in [`stl/`](stl/), exported from [`phone_tripod.scad`](phone_tripod.scad)
with the defaults: a 6.1" phone in a case (150 × 75 × 10 mm), landscape,
letter page.

| File | Qty | Notes |
|---|---|---|
| `hub.stl` | 1 | Prints upright on its flat bottom, as exported, 90 mm tall. The three angled sockets have a short bridged ceiling; no supports needed. |
| `leg.stl` | 3 | Prints flat on its side, 219 mm long; lay it diagonally on a 220 mm bed. The feet are cut flat for the desk. |
| `tray.stl` | 1 | Prints standing on the back of its lip, as exported, 160 × 45 mm. The knob holes are teardrops, no supports. |
| `../camera-arm/stl/knob.stl` | 2 | Thumb knobs. Same print notes as for the arm: head down, 100% infill. |

PLA or PETG, 0.2 mm layers, 4 walls for the hub and legs.

## Assemble

1. Push the three legs into the hub, spigot first, until their shoulders sit
   on the hub. Crush ribs in the sockets hold them; a drop of glue makes it
   permanent.
2. Slide the tray's two cheeks over the hub's round tip and screw a knob
   through each cheek into the tip.
3. Stand it behind the page with the single leg at the back. The page's top
   edge goes about 85 mm in front of the lens, centred on the lens, which sits
   off to the camera end of the phone (the phone itself is centred over
   the hub for balance).
4. Lay the phone on the tray on its back, in landscape, with the cameras along
   the front (high) edge and the camera end against the end stop. Tip the tray
   to about 36°, check the camera preview shows the whole page, and tighten
   the knobs.
5. A rubber band round the phone and the notches at the tray ends stops a bump
   knocking it off. Felt pads under the feet stop it sliding.

## Fit it to your phone

Open `phone_tripod.scad` in [OpenSCAD](https://openscad.org) and set
`phone_len`, `phone_w`, `phone_t` (with the case on) and the main (1x) lens
position on the back: `lens_from_top` (to the camera end) and
`lens_from_side` (to the nearer long side). The tray's depth, the pivot and
the hub height all follow, so the lens lands at `cam_h` (260 mm) for the
default `tilt`. OpenSCAD prints a fit check when it renders:

```
ECHO: "lens 260 mm up, 85 mm behind the page; hinge axis 231 mm"
ECHO: "page reaches 89% of the half-frame"
```

Keep that below about 95%. `cam_long_fov` and `cam_short_fov` are the
camera stream's field of view; the defaults (64° × 41°) assume a 16:9 stream
from the 1x camera, the tightest case. A 4:3 stream sees more.

- **Portrait:** `landscape = false` turns the tray for a phone standing on
  its bottom edge. The page's width then falls across the camera's narrow
  side, so the lens has to be higher: `cam_h = 300; tilt = 24; page_gap = 120;
  neck_h = 90;` (a longer neck keeps the legs at 210 mm).
- **A4:** `page_w = 210; page_h = 297;`, then check the fit line.
- **Leg fit:** `leg_grip` (0.2 mm) is how far the socket ribs bite. Lower it
  to 0.1 if a leg won't go in, raise it to 0.3 if it wobbles. Reprint the hub.
- **Hinge:** `hinge_gap`, `thread_clr` and `bolt_pitch` match the camera arm;
  `../camera-arm/stl/thread-test.stl` checks a knob against your printer.

Export with:

```sh
openscad -D 'part="hub"' -o stl/hub.stl phone_tripod.scad
openscad -D 'part="leg"' -o stl/leg.stl phone_tripod.scad
openscad -D 'part="tray"' -o stl/tray.stl phone_tripod.scad
openscad -D 'part="knob"' -o stl/knob.stl phone_tripod.scad
```

## Using the phone as the tutor's camera

The board page already picks its paper camera from a list and straightens a
slanted page, so a phone running the board page can choose its "Back Camera".
On this stand the phone's screen faces up and away from the student, though,
so the student would still want the iPad or laptop as the board. Using the
phone purely as a remote camera for a session running on another device
needs a small "camera only" page that streams frames to the same session;
that isn't built yet.
