# Laptop mirror clip (experimental)

A clip that hooks over the top edge of a laptop lid and holds a small mirror
just above and in front of the webcam, so the webcam sees the page on the desk
in front of the laptop. It's for students who don't have the camera stand in
[`../camera-arm`](../camera-arm): nothing to wire, just a 2" mirror tile.

![The clip on a laptop lid](preview.png)
![Side view: the webcam looks up into the mirror, which sends its view down to the page](side.png)
![Close-up side view: spring jaw behind the lid, front lip above the webcam, tilting tray](hinge.png)

Because the screen leans back, the mirror is not at 45°. It sits like a
nearly level visor (about 22° down from the screen's normal, so a couple of
degrees from level on the desk), and the webcam sees the page at a shallow
slant, roughly 18–32° below level for a letter page just in front of the
laptop. The tray tilts on a hinge locked by two printed thumb knobs, so it
can be set for however far back the screen leans.

Limits, compared with the overhead camera:

- **Mirrored, slanted image.** The app has to un-mirror it; page
  straightening then flattens the slant.
- **Resolution.** The page fills only about 15° of a typical webcam's 40°
  vertical view, and the far edge gets about a third of the pixels per mm of
  the near edge. With a 1080p webcam that is roughly 2 px/mm near the laptop
  and under 1 px/mm at the far edge, so write large and keep the work in the
  near half of the page. A laptop raised on a stand helps a lot.
- **Webcam busy.** The tutor can't see the student's face while it's on.

## Printed parts

STLs are in [`stl/`](stl/), exported from
[`laptop_mirror_clip.scad`](laptop_mirror_clip.scad) with the defaults.

| File | Qty | Notes |
|---|---|---|
| `clip.stl` | 1 | Prints on its side, as exported, 50 mm tall. Every feature is a straight extrusion, so no supports, and the knob threads come out vertical. PETG is best for the spring jaw; PLA works but may take a set after weeks on the lid. |
| `tray.stl` | 1 | Prints standing on its open front end, as exported, cheeks on top. The knob holes have a flat-topped 45° roof, no supports. |
| `knob.stl` (or `../camera-arm/stl/knob.stl`) | 2 | The camera arm's thumb knob. Head down, 100% infill. |

0.2 mm layers, 4 walls. Plus a **2" (50.8 mm) square mirror tile**, acrylic
or glass, up to 3 mm thick (the same tile as the iPad clip). A first-surface
mirror gives the cleanest image; an ordinary mirror shows a faint double edge.

## Assemble

1. Slide the mirror into the tray from its open front end, **shiny side
   out** (on the side with the narrow lips), until it hits the end stop. Two
   crush ribs hold it; a strip of tape across the end makes sure.
2. Set the tray's cheeks either side of the clip's round knuckle and screw a
   knob through each cheek into the knuckle.
3. Push the clip down over the top of the lid, front lip on the screen side,
   and slide it sideways until the tray is centred over the webcam. The
   spring jaw behind the lid takes lids 3.5–9 mm thick.
4. Put the page flat on the desk just past the front of the laptop, top edge
   toward the laptop, centred on the webcam.
5. Open the camera preview, tilt the tray until the whole page shows (start
   about level with the desk), and tighten the knobs.

## Fit it to your laptop

Open `laptop_mirror_clip.scad` in [OpenSCAD](https://openscad.org) and set
`cam_drop` (webcam centre below the top edge of the screen), `lid_tilt` (how
far the screen leans back) and, if you like, `lid_len`, `deck` and `page_gap`
for your laptop and desk. OpenSCAD prints a fit check when it renders:

```
ECHO: "page seen 18-32 deg below level; set the mirror 22 deg down from the screen's normal"
ECHO: "near edge hits the mirror 11 mm, far edge 29 mm from its back edge (keep both 3-47.8)"
ECHO: "page fills 15 of the webcam's 40 deg; near-edge ray clears the keyboard by 6 mm (keep > 0)"
```

The defaults work for screens leaning back 10–30° and webcams 4–9 mm below
the top edge without changes. If the keyboard clearance goes negative, move
the page further from the laptop (`page_gap`).

- **Lid thickness:** `lid_min` and `lid_max` set the spring jaw's range. If
  the clip is loose, lower `lid_min`; if it's hard to push on, raise it.
- **Front lip:** `lip` stays 2 mm above the webcam (`cam_drop - 2`, at most
  4 mm). If your webcam sits right at the top edge, the clip relies on the jaw
  alone.
- **Mirror:** `mirror_w`, `mirror_l`, `mirror_t` for another tile;
  `mirror_grip` for the slot's crush ribs (falls out: 0.5; won't go in: 0.2).
- **Knob threads:** same as the camera arm (`thread_clr`). Print the arm's
  `thread-test.stl` if you haven't checked your printer's fit yet.

Export with `openscad -D 'part="clip"' -o stl/clip.stl laptop_mirror_clip.scad`
(and `tray`, `knob`). `part="clash"` with `-D clash_a=<deg>` renders what the
tray and clip share at a tilt; it is empty from +20° to −60°.

Not test-printed yet.
