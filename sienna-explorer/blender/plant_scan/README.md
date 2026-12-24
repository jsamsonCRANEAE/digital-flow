# From the state's laser scan to building shapes

These three scripts made `data/factory/shell.json`. They need numpy, scipy, laspy (with lazrs), rasterio and shapely.

1. Put the six tiles N075E298, N075E299, N076E298, N076E299, N077E298 and N077E299 in a folder named `laz`. They come from `https://kyfromabove.s3.us-west-2.amazonaws.com/elevation/PointCloud/Phase1/`. Make an empty folder named `out` beside it.
2. Run `1_roofs.py`, then `2_shapes.py`, then `3_shell.py path/to/shell.json`.

The scan has about 3 points per square metre, so a wall can be off by about half a metre. Roof heights fit flat planes to about 3 cm.
