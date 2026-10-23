# Overhead camera + LED arm

A 3D-printable desk stand, styled like a desk lamp, that holds a USB camera
board and two short LED strips straight above a letter or A4 page, so the
tutor's `lookAtPaper` tool gets a steady, evenly lit, top-down shot of the
student's work.

![Assembled stand over a letter page](preview.png)

The camera seats on sloped bosses so it leans 10° away from the column,
toward the student, which keeps the top of the page in view and moves the
centre of the picture about 4 cm further from the base than straight down.

The column is slim and smooth, the arm tapers toward a small camera pod with
an LED wing on each side, and every cable runs inside: up the column, along
the arm and out a channel under the base. The stand sits behind the top edge
of the page, so the student writes facing it and the image comes out upright.

## Parts to buy

| Part | Notes | Approx. price |
|---|---|---|
| USB camera board | **Arducam B0205** (OV2710, 1080p UVC, 38 × 38 mm board, ~100° M12 lens, IR-cut). For 32 mm boards such as the Arducam UB0234 (105° lens, ~$35) use the `32mm-boards` STLs below. | ~$40 |
| 5V USB LED strip | White, 10 mm wide, 4000–5000 K. You need two 5 cm pieces. | ~$8 |
| USB power for the LEDs | Any phone charger. The camera's own USB goes to the iPad or laptop. | — |
| 4 × M2 × 8 mm screws + nuts | Camera board to the pod floor. | — |
| Ballast, ~250 g | Steel washers, nuts or coins in the two pockets under the base. | — |
| Adhesive felt or cork sheet | Covers the underside of the base, holds the ballast in, and stops the stand sliding. | ~$5 |

## Printed parts

STLs are in [`stl/`](stl/), exported from [`camera_arm.scad`](camera_arm.scad)
with the defaults: letter page and the Arducam B0205.

| File | Qty | Notes |
|---|---|---|
| `base.stl` | 1 | 150 × 150 mm, prints top side up |
| `post-1.stl` | 1 | Lower column piece, ~123 mm |
| `post-2.stl` | 1 | Upper column piece, prints upside down so its spigot points up |
| `arm.stl` | 1 | Prints with the pod's underside on the bed; 170 × 196 mm footprint, needs a 220 mm bed |
| `lid.stl` | 1 | Pod cover. Print in a contrasting colour for the two-tone look |
| `diffuser.stl` | 2 | Print in white or natural PLA so light passes through |
| `riser.stl` | 0–1 | 40 mm column extension if the page edges get cut off |
| `cut-guide.stl` | 0–1 | For camera boards with IR LEDs (see below): drops into an already printed pod to mark and guide cutting the LED slots |
| `arm-ir-leds.stl` | 0–1 | `arm.stl` with the LED slots and light sensor notches already open, if you'd rather reprint than cut |

[`stl/32mm-boards/`](stl/32mm-boards/) has `arm.stl`, `post-1.stl` and
`post-2.stl` for 32 mm boards with a ~105° lens, such as the Arducam UB0234.
The base, lid, riser and diffusers are shared.

Matte white or light grey PLA looks best, 0.2 mm layers (0.12 mm for the
column if you want the smoothest finish), 3 walls, 20 % infill. Nothing needs
supports: the sockets, ballast pockets and LED pockets all open onto the bed,
and the cable tunnels are short bridges.

Each column end that goes into the base or the arm, and each spigot, has a
thin crush rib down every face. The ribs stand 0.25 mm past the socket wall
and shave down as you push the piece in, so the joint ends up snug however
your printer runs. If a joint won't go in, lower `grip`; if it still rocks,
raise it (0.4 is about the most that presses in by hand) and reprint the
posts. `fit` is the clearance of the joint itself, default 0.2 mm per side.

![Underside of the arm: lens opening, LED pockets and wire channel](underside.png)

## Assembly

1. Fill the two pockets under the base with ballast and cover the whole
   underside with felt or cork. Leave the cable channel's exit at the back open.
2. Push the lower column piece into the base socket, then the upper piece onto
   it, and the arm onto the top. They are press fits; a drop of glue makes
   them permanent.
3. Feed the cables up from the back of the base, through the column and along
   the arm into the pod: the camera cable's small board connector first, and
   the LED strip strip-end first. The USB plugs stay at the base end.
4. Pass each LED piece down through the slot in the pod floor, stick it into
   its pocket under a wing, tuck the wires into the channel, and press a
   diffuser into the step over each pocket.
5. Seat the camera board on the four slotted bosses with the lens dropping
   through the floor opening, and fix it with M2 screws and nuts. On the
   B0205, check that the IR LEDs beside the lens pass through the opening too.
   A board with tall IR LEDs at its edges needs the LED holes first (see
   below).
6. Plug the cable into the board and press the lid on.
7. Put the page with its top edge against the front of the base, or a few
   centimetres in front of it. Go live, say
   "look at my paper", and check the preview. If the image is upside down, turn
   the camera board 180°. If the page is rotated 90°, turn it 90°.

Focus the M12 lens once by twisting it in the holder while watching the
preview, then lock it with the holder's set screw.

## Boards with IR LEDs beside the lens

Some 38 mm night-vision boards have three 5 mm IR LEDs in a column at each
side edge, standing about 19 mm proud of the board. They sit outside the
pod floor's lens opening, so the board can't seat on the bosses until the
LEDs can pass through. Through the floor they stick out about 12 mm under
the pod and light the page in the camera's night mode. The fix widens the
lens opening sideways into one 22 mm slot per LED column, out to the pod
wall, and adds a 7 mm notch at the front and back for the board's light
sensor, which hangs off one edge on its wire lead and needs to see the room.

**Already printed the arm:** print `cut-guide.stl` and drop it into the pod
(its key fits the lens opening). Its cut-outs show the floor to remove:
drill a row of holes inside each one, then cut and file back to the guide's
edges. Lift the guide out and seat the board as in step 5 below, with the
sensor pushed through whichever notch is nearer.

**Printing fresh:** use `arm-ir-leds.stl`, which has the slots and notches
open already.

![Cut guide, the floor slots from below, the board fitted, and a section](ir-leds.png)

The LED height is measured (19 mm); the columns are taken from a photo as
17 mm either side of the lens axis, 7 mm pitch, and the slots leave a few
millimetres to spare. If yours don't fit, change `ir_win_x`, `ir_win_y` or
`ldr_w` and re-export:

```sh
openscad -D 'part="cut_guide"' -o stl/cut-guide.stl camera_arm.scad
openscad -D 'part="arm"' -D ir_leds=true -o stl/arm-ir-leds.stl camera_arm.scad
```

## Changing the design

Open `camera_arm.scad` in [OpenSCAD](https://openscad.org) and change the
parameters at the top. The column height is computed from the lens and page so
the page fills the frame.

- **A4 paper:** `page_w = 210; page_h = 297;`
- **Another camera:** set `camera = "32mm"` for 32 mm boards, then set
  `cam_hfov` to the lens's horizontal field of view. For the Arducam IMX323
  low-distortion board (83° diagonal) use `cam_hfov = 75`.
- **Camera aim:** `cam_tilt` (default 10°) leans the lens away from the
  column. If the picture still shows mostly the desk next to the base, raise
  it; if the far edge of the page gets cut off, lower it. Each 5° moves the
  centre of view about 2 cm. Only the arm needs reprinting.
- **A taller printer:** raise `max_seg` (default 200 mm) and the column prints
  in one piece once it fits.

Export a part with:

```sh
openscad -D 'part="arm"' -o stl/arm.stl camera_arm.scad
openscad -D 'part="post"' -D seg=1 -o stl/post-2.stl camera_arm.scad
openscad -D 'camera="32mm"' -D 'part="arm"' -o stl/32mm-boards/arm.stl camera_arm.scad
```

The `part` options are `assembly`, `base`, `post` (with `seg` = 0, 1, …),
`riser`, `arm`, `lid`, `diffuser` and `cut_guide`. OpenSCAD prints the lens height and
column pieces when it renders.

## Tips for a readable page

- Light matters more than resolution. The diffusers soften the hot spot that
  pencil graphite can reflect. If you still see glare, add a layer of baking
  paper over each diffuser.
- Once you know where the page sits in the frame, set `?paperCrop=x,y,w,h` in
  the app URL so the model's 768 px all go to handwriting.
- Without ballast the stand can tip forward if bumped.
