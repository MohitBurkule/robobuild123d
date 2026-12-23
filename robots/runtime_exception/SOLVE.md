# How the dimensions were read from the photos

One pinhole camera per photo and one set of robot dimensions were fitted together (least squares with a soft L1 loss) to
hand-picked landmarks: screw heads, plate corners, rail ends, tails, plough and sheet corners, wheel rims. The robot is mirrored
left/right, so each landmark counts for both sides. Scale: half width over the guards = 50 mm (the old 101.6 mm cube, the only
absolute size available). A different true width scales everything with it.

| Photo | Setup | Camera azimuth (+ = robot's right of the nose) | Elevation |
|---|---|---|---|
| aws69 (wiki, not in this folder) | plough + top sheet | -50 | 53 |
| aws70 | plough + top sheet | +26 | 49 |
| aws72 | clear forks, no sheet | -49 | 35 |
| aws74 | plough + top sheet | +34 | 30 |

Four starts for the two least certain azimuths end at the same solution. aws70 was labelled `front_left_iso`; the solve and the
picture (plough faces the viewer and the image right, right wheel at the image left) both say front-right.

## Solved sizes (mm, floor z = 0, y forward), used in `src/runtime_exception/params.py`

| What | Value |
|---|---|
| clear plate top | z 15.5 |
| belly | z 1.1 (model 1.5) |
| chamfer | shoulder y 12.5, nose y 39.2, nose half width 28.5 |
| rear | y -24.7 |
| rails | x 7.6 to 21.2, top z 19.9, front y 26.7, tail y -22.5 and z 23.9 |
| screw rows on the rails | x 10.7 and 16.9, y 14.5 / 2.2 / -10.2 |
| wheels | r 12, y -9.1, x 39 to 46.6 |
| plough | top edge y 30.8 z 19.6, tip y 60.3, fold at x 31.7 |
| top sheet | rear y -18.1, half width 33.9, wings to x 48.8, front y 25.9 |

Typical residual is 10 of 1000 image widths (about 1.5 mm). The worst ones, up to 45, are the dented sheet and plough corners.

## Read from the text and the pictures, not solved

- The wiki lists the weapon as a flipper ("two-wheeled front-hinged flipper-user"). aws72 shows the hinge pin across the nose, the
  servo label under the plate and the arm made of the two rails.
- Inside layout (servo position, linkage, board, switch) is not visible. It is designed here to fit the solved shell.
