# Tangram: bow tie

Make a tangram picture of **bow tie** (bow-shaped necktie).

## Pieces

Use all seven pieces of the standard tangram set, the one that tiles a 4×4 square (total area 16):

| id | shape | sides | area |
|---|---|---|---|
| L1, L2 | large right isosceles triangle | legs 2√2, hypotenuse 4 | 4 |
| M | medium right isosceles triangle | legs 2, hypotenuse 2√2 | 2 |
| S1, S2 | small right isosceles triangle | legs √2, hypotenuse 2 | 1 |
| SQ | square | side √2 | 2 |
| P | parallelogram (may be flipped) | sides 2 and √2, angles 45° and 135° | 2 |

## Rules

1. Use every piece exactly once at its true size. Pieces may be rotated by any angle and flipped.
2. No two pieces may overlap. Sharing an edge or a vertex is not an overlap.
3. All pieces must form one connected figure. Touching at a single vertex counts as connected.

## Orientation

The y axis points up. The judges see the silhouette exactly as your coordinates draw it: it is
never rotated or mirrored for them. Build bow tie **upright**, the way it is normally seen. An
upside-down or sideways figure will not be recognised.

## Answer

Write `/app/answer.json` giving the absolute vertex coordinates of each piece:

```json
{"pieces": [
  {"id": "L1", "vertices": [[0, 0], [4, 0], [2, 2]]},
  {"id": "SQ", "vertices": [["2", "2"], ["3", "3"], ["2", "4"], ["1", "3"]]},
  ...
]}
```

Each of the seven ids appears once. Vertices may be listed clockwise or counter-clockwise.
A coordinate is a number or a string expression using `sqrt`, `sin`, `cos`, `tan`, `radians` and `pi`
(angles in radians), such as `"2+sqrt(2)/2"` or `"1+2*cos(pi/6)"`. Give decimals to at least 4 places.
Pieces closer than 0.005 count as touching, and a shared region thinner than 0.005 does not count as an overlap.
For reference, this layout of the seven pieces is the 4×4 square:

```json
{"pieces": [{"id": "L1", "vertices": [[0, 0], [4, 0], [2, 2]]}, {"id": "L2", "vertices": [[0, 0], [2, 2], [0, 4]]}, {"id": "M", "vertices": [[4, 4], [2, 4], [4, 2]]}, {"id": "SQ", "vertices": [[2, 2], [3, 3], [2, 4], [1, 3]]}, {"id": "S1", "vertices": [[0, 4], [1, 3], [2, 4]]}, {"id": "S2", "vertices": [[2, 2], [3, 1], [3, 3]]}, {"id": "P", "vertices": [[3, 1], [4, 0], [4, 2], [3, 3]]}]}
```

`cd /app && python3 -m tangram.check answer.json` applies the same geometric checks as the grader.
`cd /app && python3 -m tangram.render answer.json out` draws `out_silhouette.png` and `out_pieces.png`.

## Scoring

1. **Legality gate.** A program checks the rules above exactly. An answer that breaks any rule scores 0.
2. **Design quality (primary score).** A valid answer is drawn as a plain black silhouette on white
   (no colours, no seams, scaled and centred, never rotated or mirrored). A vision judge that sees only
   this silhouette and the target name rates it against a fixed rubric: is it recognisably bow tie,
   are its key features present, are its proportions and pose right, and is it a clean, economical
   tangram design.
3. **Recognition (secondary).** Several vision models are also asked, blind, to pick what the silhouette
   shows from a list of options. The fraction that pick "bow tie" is reported as a diagnostic.
