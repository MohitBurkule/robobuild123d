# Relativity: what was hard

- The first model was a generated bar spinner with wheels. It was dropped and rebuilt from a solve of the photo cameras.
- The automatic labels were wrong: 2 wheels (it is a shufflebot), weapon half the robot's width (it is about 0.9), and AWS 74
  seen from the left (it is the right). The evidence is next to each value in `REFERENCE.json`.
- One static blade pose cannot match three photos. `make_spec.py` writes the blade angle of AWS 74 and 76 as `pose` in
  `REFERENCE.json`; a second spec for a turned blade failed the full verify, because its size checks read the parked blade.
- Filleting the finished tub crashed or hung OCC. Rounds are made on simple oversize pieces, then joined.
- Rounds that end exactly flush with a face leave hair-thin edges and open meshes. Ease the outer corner first and let the
  round run past the face before clipping.
- A one-piece camshaft cannot take the feet. Three keyed eccentrics per side can, and the whole unit drops in from above.
- The blade hangs on the motor only, as on the real robot. That is a weak point against side hits.
