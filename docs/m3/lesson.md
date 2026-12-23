# M3 lesson: what the energy counts, in plain words

**The idea.** Every Penrose rhombus has arrows printed on its edges, like the tabs of a jigsaw piece. Where two
tiles share an edge, their two arrows should look the same. The energy of a tiling is simply the number of
shared edges where they do not. A perfect Penrose tiling has energy 0. Nothing else goes into the energy: no
distances, no forces.

**Two kinds of arrow, two very different prices.** Double arrows are the strict ones: in our benchmark a wrong
double arrow is forbidden outright (infinite price). Single arrows are the soft ones: each wrong pair costs 1.
This is the model of Tang and Jaric (1990), the one haidar approved.

**Where the arrows come from.** We do not glue the arrows to the tiles. After every move we read them off the
tiling itself, from a whole number attached to each corner (its "index", 1 to 4). That is why the strict arrows
can never go wrong: the index rule keeps them right by construction, and a move that would break the index
rule is refused.

**What one flip does.** A flip turns three tiles inside a small hexagon. You might expect it to disturb all the
edges around the hexagon. It does not. It changes exactly two edges, on opposite sides of the hexagon: the two
edges where the hexagon is joined to its "worm", the chain of tiles it belongs to. Each of the two edges switches
from good to bad or from bad to good. So one flip can only:
- make two mistakes (+2),
- move one mistake one step along the worm (0),
- or make two mistakes meet and cancel (-2).

A mistake is therefore something that slides freely along a worm, like a bead on a string, and mistakes are born
and die in pairs. This was first counted on the computer; in M3 it is proven with nothing but the angles of the
two tiles (36, 72, 108, 144 degrees).

**What a hole does.** At a hole, or at the outer rim, an edge has a tile on one side only. There is no pair of
arrows there, so it costs nothing. The consequence is worth remembering: next to a hole a single mistake can be
born alone (cost 1 instead of 2), and a mistake that slides into the hole is gone. A hole is a source and a
sink for mistakes.

**A surprise.** With a free rim or a hole, energy 0 does not single out one tiling. Flip a whole worm segment
from one open edge to another and you get a different tiling that also has no mistake. So "healed" has to mean
"no mistakes left", not "exactly the picture we started from". And one more twist: next to a hole there can be
a tiling with no visible mistake that still is not a true Penrose patch, because its mistake is hidden inside
the hole. A second test (do all corners fit in one "window"?) catches that.

**Try it (lab, stage L3).** Click a vertex: two edges on opposite sides of its hexagon light up. Click the next
hexagon along the same worm and watch one red edge move instead of two new ones appearing.

**One number to keep.** In a perfect patch of 4,406 tiles there are 2,258 possible flips. 2,205 of them cost 2,
the 53 at the rim cost 1, and none is free.
