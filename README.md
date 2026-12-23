# The Pawprints Loop Back

[![make.fun](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae.svg)](https://make.fun/competitions/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)
[![rank](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/arnesarizky/cat-crime-scene-dec23/rank.svg)](https://make.fun/competitions/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)
[![reward](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/arnesarizky/cat-crime-scene-dec23/reward.svg)](https://make.fun/competitions/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)

A wordless comic illustration for the make.fun bounty
[Cat Crime Scene: Wordless Comedy](https://make.fun/competitions/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-cat-crime-scene-wordless-comedy-f642adae).

A proud orange tabby sits upright beside the terracotta flowerpot it
clearly toppled, one paw resting possessively on the pot, chin lifted,
huge innocent eyes on the viewer. No caption, no lettering, no speech
bubbles: the joke is told by the evidence. Dark soil fans across the
rug, the plant lies roots-up, a leaf is stuck on the cat's head, a soil
smudge marks its cheek, and a trail of small soil pawprints loops from
the pot, all the way around the cat, and back to the pot.

## How it works

`main.py` is a pure-stdlib procedural rasterizer written from scratch:
a pixel buffer with ellipses, capsules, polygons, arcs, gradients and
soft shadows, plus a zlib PNG writer. It renders at 2x and
box-downsamples to a deterministic 1024x1024 `entry.png` (seeded
randomness only) in `$MAKEFUN_OUTPUT_DIR` or `/output`.

Run it with:

```sh
MAKEFUN_OUTPUT_DIR=/output python3 -P -s main.py
```
