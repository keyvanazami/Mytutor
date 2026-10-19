# Overhead camera + LED arm

A 3D-printable desk stand that holds a bare USB webcam board and two short LED
strips straight above a letter or A4 page, so the tutor's `lookAtPaper` tool
gets a steady, evenly lit, top-down shot of the student's work.

![Assembled stand over a letter page](preview.png)

The orange outline in the preview is what the camera sees: the whole page
plus about 15 mm of desk on each side. The stand sits behind the top edge of
the page, so the student writes facing it and the image comes out upright.

## Parts to buy

| Part | Notes | Approx. price |
|---|---|---|
| USB camera board | **Arducam B0205** (OV2710, 1080p UVC, 38 × 38 mm board, ~100° M12 lens, IR-cut). Discontinued but still around. For 32 mm boards such as the Arducam UB0234 (105° lens, ~$35) use the `32mm-boards` STLs below. | ~$40 |
| 5V USB LED strip | White, 10 mm wide, 4000–5000 K. You need two 5 cm pieces. | ~$8 |
| USB power for the LEDs | Any phone charger. The camera's own USB goes to the iPad or laptop. | — |
| 4 × M2 × 8 mm screws + nuts | Camera board to head plate. | — |
| 3 × M3 × 35 mm screws + nuts | Optional cross bolts that lock each joint. The square joints already stop rotation. | — |
| Ballast, ~250–300 g | Steel washers, nuts or coins in the four base pockets. Cover with tape. | — |
| 4 × 10 mm stick-on rubber feet | Recesses are on the base underside. | ~$3 |

## Printed parts

STLs are in [`stl/`](stl/), exported from [`camera_arm.scad`](camera_arm.scad)
with the defaults: letter page and the Arducam B0205.

[`stl/32mm-boards/`](stl/32mm-boards/) has a second `arm.stl` and `post.stl` for
32 mm boards with a ~105° lens, such as the Arducam UB0234. Its arm has a
smaller lens opening and slots that reach the 28 mm hole pattern, and its posts
are shorter. The base, riser and diffusers are shared.

| File | Qty | Print orientation | Notes |
|---|---|---|---|
| `base.stl` | 1 | Flat, as exported | 170 × 170 mm |
| `post.stl` | 2 | Upright, socket down | ~114 mm tall each (~104 mm for 32 mm boards) |
| `arm.stl` | 1 | Flat, head plate on the bed | 180 × 202 mm footprint, needs a 220 mm bed |
| `diffuser.stl` | 2 | Flat | Print in white or natural PLA so light passes through |
| `riser.stl` | 0–1 | Upright, socket down | 40 mm spacer if the page edges get cut off |

PLA or PETG, 0.2 mm layers, 3 walls, 20–30 % infill. Every part is designed to
print without supports: sockets open onto the bed and the LED pockets are on
the head plate's underside, which is the bed face. If the joints are too tight
or too loose, change `fit` (clearance per side, default 0.2 mm) and re-export.

![Underside of the arm: lens opening, LED pockets and wire channel](underside.png)

## Assembly

1. Fill the base pockets with ballast and tape over them. Stick the rubber feet underneath.
2. Stack the posts on the base spigot, then the arm on top. Add the M3 cross bolts if you want it rigid.
3. Put the camera board on the four slotted bosses with the lens holder dropping through the square opening. Fix it with M2 screws from above and nuts underneath. On the B0205, check that the IR LEDs beside the lens pass through the opening too; if they still touch the plate, raise `boss_h` and re-export the arm.
4. Stick one 5 cm LED piece into each pocket under the head. Run the leads through the shallow channel to the hole behind the lens, then up into the arm's groove. Press a diffuser into the step over each pocket (a drop of glue or a strip of tape holds it).
5. Run both USB cables along the groove on top of the arm and down the groove on the back of the post. A few zip ties or tape keep them in place.
6. Put the page with its top edge against the front of the base. Go live, say "look at my paper", and check the preview. If the image is upside down, turn the camera board 180°. If the page is rotated 90°, turn it 90°.

Focus the M12 lens once by twisting it in the holder while watching the
preview, then lock it with the holder's set screw.

## Changing the design

Open `camera_arm.scad` in [OpenSCAD](https://openscad.org) and change the
parameters at the top. The post height is computed from the lens and page so
the page fills the frame.

- **A4 paper:** `page_w = 210; page_h = 297;`
- **Another camera:** set `camera = "32mm"` for 32 mm boards, then set
  `cam_hfov` to the lens's horizontal field of view. For the Arducam IMX323
  low-distortion board (83° diagonal) use `cam_hfov = 75`, which makes the posts
  about 180 mm each.
- **A smaller printer:** lower `max_seg` and the post is split into more segments.

Export a part with:

```sh
openscad -D 'part="arm"' -o stl/arm.stl camera_arm.scad
openscad -D 'camera="32mm"' -D 'part="arm"' -o stl/32mm-boards/arm.stl camera_arm.scad
```

The `part` options are `assembly`, `base`, `post`, `riser`, `arm` and
`diffuser`. OpenSCAD prints the lens height and post length when it renders.

## Tips for a readable page

- Light matters more than resolution. The diffusers soften the hot spot that
  pencil graphite can reflect. If you still see glare, add a layer of baking
  paper over each diffuser.
- Once you know where the page sits in the frame, set `?paperCrop=x,y,w,h` in
  the app URL so the model's 768 px all go to handwriting.
- The base sits behind the page, so a hand resting on the page can't knock it.
  Without ballast the stand can tip forward if bumped.
