# Goobers: build notes

- `pip install build123d` pulls a newer release with a different OCP binding and breaks the verifier (`TopoDS_Solid` type errors).
  Install the checkout: `pip install -e '.[robot]'`.
- Rounding inside corners one edge at a time took minutes and still failed. What worked: make each hollow from a 2D plan with the
  posts left out, round that plan (offset in, then out), extrude, then fillet only floor or ceiling edges.
- Upright corner radius must differ clearly from the floor/ceiling radius. 1.35 against 1.3 gave a valid B-rep but an open mesh.
- `hole(..., into="insert")` with `side="both"` also cuts the insert bore in the head part. Use `side="head"` there. `grip` counts from
  `at`, so include the counterbore depth.
- Square grooves next to a joint count as sharp corners. Scooped 1.4 mm radius grooves pass and look more like the photo.
