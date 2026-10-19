# iPad mirror clip (experimental)

A clip that hooks over the top edge of an iPad on a stand and holds a small
mirror in front of the front camera, so the iPad can see the student's page
on the desk in front of it. No extra camera needed.

![Clip on the iPad's top edge](preview.png)
![Side view: the clip hooks over the edge and the mirror slopes down and forward](side.png)

This is the experimental option. The overhead arm in
[`../camera-arm`](../camera-arm) gives a sharper, straight-down view. With the
clip, the camera sees the page at a slant through a mirror, so:

- the image is mirrored and keystoned, and the app flattens it using four page
  corners you click once (see **Calibrate** below);
- the far end of the page gets fewer pixels than the near end, so very small
  handwriting may read worse;
- the iPad has to stay put on its stand, and its front camera is busy.

## Parts

| Part | Notes |
|---|---|
| `stl/clip.stl` | Print on its side, as exported. No supports. PLA or PETG, 0.2 mm layers. |
| 2" (50.8 mm) square mirror tile | Craft glass tile or acrylic mirror, up to 3 mm thick. A first-surface mirror gives the cleanest image; ordinary mirrors show a faint double edge. |
| A strip of tape or a dot of glue | Stops the mirror sliding out of the open end of its slot. |
| An iPad stand | Anything that holds the iPad in landscape, leaning back about 15°. |

## Fit it to your iPad

Open `ipad_mirror_clip.scad` in [OpenSCAD](https://openscad.org) and set:

- `ipad_t`: the thickness at the top edge, including any case. iPad 10th gen
  7.0, iPad Air 6.1, iPad Pro 5.1–5.3 mm. The clip should push on snugly.
- `lens_from_edge`: how far the front camera sits below the top edge of the glass.
- `lean`, `cam_height`, `page_dist`: how the iPad sits on its stand. They set
  the mirror angle, which OpenSCAD prints when it renders (about 32° by default).

Then export: `openscad -D 'part="clip"' -o stl/clip.stl ipad_mirror_clip.scad`.

## Set up

1. Stand the iPad in landscape with the front camera along the top edge.
2. Slide the mirror into its slot from the open end, reflective side down, and
   tape across the end.
3. Push the clip onto the top edge and slide it sideways until the opening sits
   over the front camera.
4. Put the page flat in front of the iPad, top edge toward the iPad, and tape
   it or the stand down so neither moves between sessions.

## Calibrate (once)

Open the app on the iPad with:

```
?paperCam=front&paperCalibrate=1
```

Go live. The raw camera view appears large under the controls. Click the
page's four corners in order: **top-left, top-right, bottom-right,
bottom-left**, as the student reads the page (not as they look in the mirrored
image). The app saves them into the page URL as `paperCorners=...`; bookmark
that URL. From then on every "look at my paper" photo is flattened to an
upright letter page.

If the iPad or the page moves, run the calibration again.
