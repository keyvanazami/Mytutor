# Overhead camera + LED arm

A 3D-printable desk stand, styled like a desk lamp, that holds a USB camera
board and two short LED strips straight above a letter or A4 page, so the
tutor's `lookAtPaper` tool gets a steady, evenly lit, top-down shot of the
student's work.

![Assembled stand over a letter page](preview.png)

The camera pod is its own part and hangs off the end of the arm on a
hinge clamped by two printed thumb knobs, one each side; nothing to buy.
The camera cable runs through the middle of the hinge, so none of it shows.
Loosen a knob, tip the pod until the preview shows the whole page, and
tighten it. Each 5° moves the centre of the picture about 2 cm.
The two white LED strips under the wings are optional and have their
own on/off rocker switch on top of the arm.

The column is slim and smooth, the arm tapers toward a small camera pod with
an LED wing on each side, and every cable runs inside: up the column, along
the arm and out a channel under the base. The stand sits behind the top edge
of the page, so the student writes facing it and the image comes out upright.

## Parts to buy

| Part | Notes | Approx. price |
|---|---|---|
| USB camera board | **Arducam B0205** (OV2710, 1080p UVC, 38 × 38 mm board, ~100° M12 lens, IR-cut). For 32 mm boards such as the Arducam UB0234 (105° lens, ~$35) use the `32mm-boards` STLs below. | ~$40 |
| 5V USB LED strip (optional light) | White, 10 mm wide, 4000–5000 K, high CRI if you can get it. The 120 LEDs/m kind is about twice as bright as 60/m. You need two 5 cm pieces. | ~$8 |
| Mini rocker switch (optional light) | KCD11 size, 2-pin SPST on/off, snap-in, 10 × 15 mm cut-out. Usually sold in packs of 10. | ~$6 |
| Hook-up wire + heat-shrink | A few cm of thin wire for the switch, about 15 cm of two-core for the jumper to the second strip, and heat-shrink. The LEDs run off the camera's USB cable, so there's still one cable to the computer. | — |
| 4 × M2 × 10 mm screws + nuts | Camera board to the pod floor (board, boss and floor are 8.6 mm together, so 8 mm screws are too short; 12 mm also fits, with or without the lens hood). | — |
| Ballast, ~250–400 g | Steel washers, nuts or coins in the two pockets under the base. Printed lids click over them, no tape or glue. | — |
| Felt or cork pads (optional) | Stop the stand sliding on a smooth desk. Keep them off the pocket lids so the lids still open. | ~$5 |

## Printed parts

STLs are in [`stl/`](stl/), exported from [`camera_arm.scad`](camera_arm.scad)
with the defaults: letter page and the Arducam B0205.

| File | Qty | Notes |
|---|---|---|
| `base.stl` | 1 | 150 × 150 mm and 15 mm thick, prints top side up. The two ballast pockets underneath are 124 × 52 mm and about 10.5 mm deep under the lid, long enough for 4.75 in (121 mm) weights, and have a slot at the front and a groove and fingernail notch at the back for the pocket lids |
| `pocket-lid.stl` | 2 | Closes a ballast pocket, flush with the underside. Prints as exported, pocket side down, no supports. Holds about 15% less ballast than the old taped pockets |
| `post-1.stl` | 1 | Lower column piece, ~123 mm |
| `post-2.stl` | 1 | Upper column piece, prints upside down so its spigot points up |
| `arm.stl` | 1 | Prints flat on its underside, 30 × 144 mm. Its 18 mm deep socket grips the top post; reprint it if an older arm falls off the column. Ends in a hollow, round-nosed tip with a printed thread in each side, and has the switch cut-out |
| `pod.stl` | 1 | The camera pod with its LED wings and the two hinge cheeks on its back. Prints floor down, 170 × 74 mm |
| `knob.stl` | 2 | Thumb knob with a 14 mm printed thread. Prints head down, shank up, with 100% infill (or at least 4 walls); a hollow shank can twist off. 0.12–0.16 mm layers give the smoothest thread |
| `thread-test.stl` | 1 | Optional, about 10 minutes: a slice of the arm's threaded wall, printed the same way up. Check that a knob runs in by hand before you print the arm |
| `lid.stl` | 1 | Pod cover that presses in. Four thick tabs with crush ribs hold it by friction; they don't bend, so they don't snap off at the layer seam like the old snap tabs. Fits any pod you've printed. Prints top face down, tabs pointing up, no supports. Use 4 walls (or 100% infill) so the tabs are solid. Print in a contrasting colour for the two-tone look |
| `hood.stl` | 1 | Optional lens hood that hides the lens and the IR LEDs under the pod. Presses into the pod's floor opening from below, so it fits a pod you already printed and wired. Prints as exported, bottom face down, tabs up, no supports; use 4 walls (or 100 % infill) so the tabs print solid. Matches the lid in a contrasting colour |
| `diffuser.stl` | 2 | Print in white or natural PLA so light passes through |
| `cable-clip-4mm.stl` | 3 | Holds the USB cable in the channel under the base. Measure your cable and pick the 3.5, 4, 4.5 or 5 mm version. Prints flat, about 5 minutes each |
| `riser.stl` | 0–1 | 40 mm column extension if the page edges get cut off |

The pod's floor already has the slots for boards with IR LEDs beside the
lens and the notches for the light sensor, so there's no separate IR version.

[`stl/32mm-boards/`](stl/32mm-boards/) has `arm.stl`, `pod.stl`,
`post-1.stl` and `post-2.stl` for 32 mm boards with a ~105° lens, such as the
Arducam UB0234. The base, knob, lid, riser and diffusers are shared.

[`stl/fixed-tilt/`](stl/fixed-tilt/) keeps the earlier one-piece arm with the
camera fixed at 10° (`arm.stl`, `arm-ir-leds.stl`, `arm-32mm.stl` and the
`cut-guide.stl` for opening IR LED slots in it). They come from
`camera_arm.scad` with `pivot = false`.

**Upgrading a stand you already printed:** print the new arm, the pod and two knobs.
The base, column and diffusers don't change. The press-in lid fits
any pod, old or new.

To close the ballast pockets without tape or glue, reprint `base.stl` and
print two `pocket-lid.stl`. An older base has no slot or groove for those
lids; to keep it, print two `pocket-lid-old-base.stl` instead. They push in
flush and are held by crush ribs on six short tabs; pull one out by a
fingernail notch at either end.
The column, arm and cable clips fit the new base unchanged.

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

The riser's top socket is `riser_snug` (0.1 mm) smaller per side than
the other sockets, because the top post rocked in it at the plain size
and was too tight to press in at 0.15. That only changes `riser.stl`, so
the posts you already have still fit. If the top post still won't press
into the riser, lower `riser_snug` to 0.05; if it rocks, raise it to 0.12.

The arm's socket is 18 mm deep (`arm_sock`), not 10 like the base's: at
10 mm the weight of the pod pried the arm off the top post. The arm is
taller at the column to make room. Above the post the cable comes out
into a wide funnel (16 × 12 mm, 10 mm tall) that slopes forward into the
switch pocket, so it turns the corner easily as you push it up the column.
Along the arm the tunnel is 14 mm wide and 10 mm tall (it was 7), and it
tapers into the hollow tip instead of stepping in. The posts don't change, so the top
post just runs 8 mm further into the arm and the lens sits 8 mm lower
(222 mm instead of 230 mm); add the riser if the page edges get cut off.
To tune the arm without reprinting the post, change `arm_fit` (default
0.2 mm per side): lower it if the arm still rocks, raise it if the arm
won't press all the way down.

![The hinge, its parts, a section with the cable through it, the knobs from above, and the pod tilted both ways](pivot.png)

The arm ends in a hollow tip with a round nose. Two cheeks on the back of
the pod wrap round it, and a thumb knob goes through each cheek and screws
into a thread printed in the tip's side wall. Tightening a knob squeezes its
cheek onto the tip. The knobs stop short of the hollow middle, so the
camera cable and the LED lead pass straight through the hinge, between the
knobs, and into the pod through a window in its back wall. They cross right
on the pivot axis, so tilting the pod barely moves them. Nothing bends to
put it together, so every part can be thick.

![Camera cable route through the stand](cable-route.png)

## Assembly

1. Turn the base over and fill the two pockets with ballast, level with the
   pocket rim or a little below. Close each one with a pocket lid: hook the
   lid's front tongue (the end with the wide lip) into the slot in the
   pocket's front wall, toward the column, then swing the back end down until
   the latch clicks. To open a pocket, put a fingernail in the notch in the
   back wall, push the latch strip toward the middle of the lid, and the back
   end drops out. Leave the cable channel's exit at the back open.
   Once the cable is in (step 3), snap it into the round seat of each cable
   clip, open side up, and press the clips up into the channel until they are
   flush with the underside: one near the back exit, one in the middle, one
   near the column. The channel ceiling closes the seat, so the cable can't
   pull out. A clip pries back out with a small screwdriver.
2. Push the lower column piece into the base socket, then the upper piece onto
   it, and the arm onto the top. They are press fits; a drop of glue makes
   them permanent.
3. Feed the cables up from the back of the base, through the column and along
   the arm into the pod: the camera cable's small board connector first, and
   the LED strip strip-end first. The USB plugs stay at the base end. If you
   are fitting the light, wire the switch now (see "The light and its
   switch" below).
4. Push each LED piece's wires up the little tunnel at the inner end of its
   pocket, so they come out inside the pod beside the board. Stick the
   piece into its pocket and press a diffuser into the step over it. No
   wire shows under the pod.
5. Screw the camera board onto the four slotted bosses in the pod, lens
   down through the floor opening, with M2 × 10 screws and nuts under the floor.
   Tall IR LEDs and the light sensor go through the slots and notches beside
   the lens.
6. Pull the camera cable and the LED lead out of the open end of the arm
   tip, thread them through the window in the pod's back wall, and plug the
   cable into the board, leaving 1-2 cm of slack inside the pod.
7. Slide the pod's cheeks over the arm tip, line up the holes, and screw a
   knob in from each side until the pod holds its angle. If the cable is in
   the way of the holes, push it to the middle.
8. Press the lid on, tabs toward the LED wings, until it sits flush. Lift it
   back out by the fingernail notch at the front.
   If you printed the hood, push its four tabs up into the floor opening
   under the pod, LED slots toward the wings, until it sits flat. The light
   sensor goes through the notch at the front or back of the hood. To take
   it off, pull it straight down; levering it off one side snaps the tabs.
   To open it, put a fingernail in the notch in the front of the rim and lift.
9. Put the page with its top edge against the front of the base, or a few
   centimetres in front of it. Go live, say "look at my paper", and aim the
   pod (below). If the image is upside down, turn the camera board 180°. If
   the page is rotated 90°, turn it 90°.

## Aiming the camera

Loosen one knob a quarter turn, tip the pod while watching the preview, and
tighten it finger-tight. One knob is enough to hold the pod; the second
makes it stiffer. Tilting the lens toward the student moves the
picture away from the base; each 5° is about 2 cm. The hinge clears the arm
45° either way, but past about 25° toward the student the far side of the
picture is mostly the room rather than the desk.

A knob should turn in by hand with almost no effort until its head meets
the cheek; only the last quarter turn tightens. If it gets stiff before
that, stop: back it out, clean any strings or blobs out of the hole, and run
it in and out a few times. Never force it, and don't use pliers; a printed
shank twists off. If it is still stiff, raise `thread_clr` (0.1 at a time)
and reprint the arm, or try it on `thread-test.stl` first. If it bottoms out
before the pod is held, the tip is printing thin: lower `hinge_gap`.

If a knob has snapped off in its hole, the broken end can be unscrewed from
inside the hollow tip: push a small flat screwdriver into the broken face,
or melt a hot screwdriver tip into it, and turn it out. Use a fresh knob.

Focus the M12 lens once by twisting it in the holder while watching the
preview, then lock it with the holder's set screw.

## The light and its switch

The light is two 5 cm pieces of 5 V white LED strip under the wings and a
rocker switch on top of the arm, just in front of the column. It takes its
power from the camera's own USB cable, so the stand still has just one
cable to the laptop or iPad. The light is optional: leave the strips and
switch out and the stand works the same.

Power: a 5 cm piece of 120 LEDs/m strip has 6 LEDs and draws about 0.1 A at
5 V, so both pieces take about 0.2 A (1 W). With the camera's ~0.2 A that's
about 0.4 A on one port, inside the 0.5 A any USB port gives; a USB-C iPad
supplies that too. An older Lightning iPad through Apple's camera adapter
can't: use 60 LEDs/m strip there (about 0.1 A for both pieces) or put a
powered USB hub in between. The KCD11 is rated 3 A or more.

Wiring (all inside the arm's switch pocket, plus the jumper between the
strips):

![Wiring: LEDs and switch tapped off the camera's USB cable](wiring.png)

The same as text ([`wiring.svg`](wiring.svg) is the editable source):

```
 laptop / iPad ── camera USB cable up the column ──┐
                                                   │ in the arm, under the switch:
            data wires, red, black ── uncut, on to the camera board
            red (+5 V)  ── tapped ── switch tab 1
                                     switch tab 2 ── red ──┐
            black (GND) ── tapped ──────────── black ──────┤
                                                           │
  pod: 2-core lead through the hinge ──► strip A wires (up its tunnel into the pod)
       strip A wires ── 2-core jumper inside the pod ──► strip B wires (up its tunnel)
```

1. Cut the USB plug off the LED strip and keep its two-core lead; it
   becomes the wire from the switch to the strips.
2. Where the camera cable will sit under the switch (about 30 mm in front
   of the column), peel back about 3 cm of its outer sheath. Scrape a few
   millimetres of insulation off the red and the black wire without cutting
   them, and leave the data wires alone.
3. Solder a short red wire from the camera's red to one switch tab, the
   strip lead's red to the other tab, and the strip lead's black to the
   camera's black. Cover every joint with heat-shrink or tape, then wrap
   the opened sheath.
4. Push the switch up through the pocket from below and snap it into the
   cut-out in the arm top, with the ON side toward the pod if you want "push
   toward the light" to switch it on. Tuck the cable alongside it.
5. Run the strip lead along the tunnel and through the hinge with the camera
   cable, into the pod. Solder it to strip A's wires, and run a 2-core
   jumper (about 10 cm) from there across the inside of the pod, behind the
   board, to strip B's wires. Mind the + and − marks on the strip. Each
   strip's wires reach the inside of the pod through the tunnel at the end
   of its pocket, so the joints and the jumper all sit under the lid.

No soldering: a USB "Y" splitter cable (one plug to the computer, two
sockets) at the base also works, with the camera and an LED strip that has
an in-line button plugged into it. The rocker switch is then not needed.

If your switch's cut-out isn't 10 × 15 mm, change `sw_w` and `sw_l` and
re-export the arm. `sw_panel` is the thickness of the arm skin its clips
snap under.

The IR LEDs on a night-vision board are a different thing: the board's own
light sensor switches them on in the dark, they light only for the camera's
black-and-white night mode, and neither this switch nor the app controls
them.

## Boards with IR LEDs beside the lens (fixed-tilt arm)

This section is only for the earlier fixed-tilt arm in `stl/fixed-tilt/`;
the hinged pod has the slots built in.

Some 38 mm night-vision boards have three 5 mm IR LEDs in a column at each
side edge, standing about 19 mm proud of the board. They sit outside the
pod floor's lens opening, so the board can't seat on the bosses until the
LEDs can pass through. Through the floor they stick out about 12 mm under
the pod and light the page in the camera's night mode. The fix widens the
lens opening sideways into one 22 mm slot per LED column, out to the pod
wall, and adds a 7 mm notch at the front and back for the board's light
sensor, which hangs off one edge on its wire lead and needs to see the room.

**Already printed the arm:** print `fixed-tilt/cut-guide.stl` and drop it into the pod
(its key fits the lens opening). Its cut-outs show the floor to remove:
drill a row of holes inside each one, then cut and file back to the guide's
edges. Lift the guide out and seat the board as in step 5 below, with the
sensor pushed through whichever notch is nearer.

**Printing fresh:** use `fixed-tilt/arm-ir-leds.stl`, which has the slots
and notches open already, or better, the hinged arm and pod.

![Cut guide, the floor slots from below, the board fitted, and a section](ir-leds.png)

The LED height is measured (19 mm); the columns are taken from a photo as
17 mm either side of the lens axis, 7 mm pitch, and the slots leave a few
millimetres to spare. If yours don't fit, change `ir_win_x`, `ir_win_y` or
`ldr_w` and re-export:

```sh
openscad -D pivot=false -D light_switch=false -D 'part="cut_guide"' -o stl/fixed-tilt/cut-guide.stl camera_arm.scad
openscad -D pivot=false -D light_switch=false -D 'part="arm"' -D ir_leds=true -o stl/fixed-tilt/arm-ir-leds.stl camera_arm.scad
```

## Changing the design

Open `camera_arm.scad` in [OpenSCAD](https://openscad.org) and change the
parameters at the top. The column height is computed from the lens and page so
the page fills the frame.

- **A4 paper:** `page_w = 210; page_h = 297;`
- **Another camera:** set `camera = "32mm"` for 32 mm boards, then set
  `cam_hfov` to the lens's horizontal field of view. For the Arducam IMX323
  low-distortion board (83° diagonal) use `cam_hfov = 75`.
- **Camera aim:** with the hinged pod you set it by hand. `hinge_gap`,
  `thread_clr` and `bolt_pitch` tune the hinge; `view_tilt` is only the
  angle drawn in the preview. With `pivot = false` you get the older
  one-piece arm instead, leaning `cam_tilt` degrees (10° by default).
- **Lens hood:** `hood_h` (default 14 mm) is the hood's depth below the pod;
  the IR LED tips end about 2 mm inside it. If your LEDs still poke out,
  raise it; the lens window widens with it, so the picture stays clear.
  The tabs are 2.4 mm thick (`hood_tab_t`) with a corner block and a root
  fillet, and their crush ribs stand `hood_grip` (0.15 mm) past the floor
  opening. If the tabs won't press in, lower `hood_grip` to 0.1; if the
  hood falls off, raise it to 0.25. The LED slots sit `ir_led_x` (16 mm)
  either side of the lens axis, half the centre-to-centre distance between
  the two LED columns, and are `hood_slot_w` (8 mm) wide. If they don't
  line up with your LEDs, measure that distance, set `ir_led_x` to half of
  it and reprint the hood.
- **Pocket lids:** `latch_bump` (default 0.8 mm) is how far the latch bump
  stands proud. If a lid is hard to click in, lower it to 0.6; if it falls
  out or doesn't click, raise it to 1.0 (the groove takes up to 1.1). If the
  lid is tight in the pocket all round, raise `plid_clr` from 0.2 to 0.3.
  Only `pocket-lid.stl` needs reprinting for either.
- **Lids for an older base:** if `pocket-lid-old-base.stl` won't push in,
  lower `old_lid_grip` from 0.25 to 0.15; if it drops out when you lift the
  stand, raise it to 0.35. Reprint the lid only.
- **Pod lid:** `lid_grip` (default 0.2 mm) is how far each tab's crush rib
  stands past the pod wall. If the lid is hard to press in, lower it to 0.1;
  if it falls out, raise it to 0.3. Only the lid needs reprinting.
- **No light switch:** `light_switch = false` leaves the arm top solid.
- **A taller printer:** raise `max_seg` (default 200 mm) and the column prints
  in one piece once it fits.

Export a part with:

```sh
openscad -D 'part="arm"' -o stl/arm.stl camera_arm.scad
openscad -D 'part="pod"' -o stl/pod.stl camera_arm.scad
openscad -D 'part="knob"' -o stl/knob.stl camera_arm.scad
openscad -D 'part="lid"' -o stl/lid.stl camera_arm.scad
openscad -D 'part="base"' -o stl/base.stl camera_arm.scad
openscad -D 'part="pocket_lid"' -o stl/pocket-lid.stl camera_arm.scad
openscad -D 'part="pocket_lid_old"' -o stl/pocket-lid-old-base.stl camera_arm.scad
openscad -D 'part="hood"' -o stl/hood.stl camera_arm.scad
openscad -D 'part="cable_clip"' -D cable_d=4 -o stl/cable-clip-4mm.stl camera_arm.scad
openscad -D 'part="thread_test"' -o stl/thread-test.stl camera_arm.scad
openscad -D 'part="post"' -D seg=1 -o stl/post-2.stl camera_arm.scad
openscad -D 'camera="32mm"' -D 'part="arm"' -o stl/32mm-boards/arm.stl camera_arm.scad
```

The `part` options are `assembly`, `base`, `post` (with `seg` = 0, 1, …),
`riser`, `arm`, `pod`, `knob`, `thread_test`, `lid`, `diffuser`, `cable_clip`, `pocket_lid`, `pocket_lid_old`, `hood` and `cut_guide` (fixed-tilt arm
only). OpenSCAD prints the lens height and
column pieces when it renders.

## Tips for a readable page

- Light matters more than resolution. The diffusers soften the hot spot that
  pencil graphite can reflect. If you still see glare, add a layer of baking
  paper over each diffuser.
- Once you know where the page sits in the frame, set `?paperCrop=x,y,w,h` in
  the app URL so the model's 768 px all go to handwriting.
- Without ballast the stand can tip forward if bumped.
