# M9 lesson: what happens when the cold meets a hole

For the learning track. The full account is in `research-note.md` and `exit-test.md`.

## The picture to keep

Take the hot, shuffled tiling of M8 and cut a hole in it. Then let the cold come from one side. The cold line reaches the hole, bends round it on both sides, and the two arms meet behind it.

You might expect two things. The hole is an open edge, so mistakes could walk to it and fall out: a hole should **clean** its neighbourhood. And where the two arms meet, they might not fit: there should be a **trail** behind the hole.

The runs found neither.

## The turnstile

A mismatch walks along its ribbon. Where the ribbon ends at the hole, it meets a turnstile.

* At some ends the turnstile is locked for good. Nothing ever passes.
* At the others it lets one mismatch through and then turns: the next must be of the opposite side. One plus, one minus, one plus, and so on.

So a hole can never collect mismatches of one kind. Whatever surplus a ribbon had when the hole was cut, it keeps, up to one per open end. This is proved in a few lines, and all 123,668 ribbon pieces in the runs obeyed it.

## What the runs showed

1. **The wall remembers, the front does not.** A hole cut into a shuffled tiling leaves about 0.72 mismatches for every edge length of its wall. Fast cold, slow cold, straight or bent, everything at once: the same number, to about 1%.
2. **A hole that fits leaves nothing.** If the wall follows the ordered tiling, the repaired tiling is as good as without a hole.
3. **Few use the door.** Even at an open turnstile most mismatches vanish by meeting a partner of the opposite side. After a sudden cooling only 4 in 100 leave through the door, behind a slow front 34 in 100.
4. **An open door is no faster.** The repair takes as long as with the door shut.
5. **No trail.** Behind the hole it looks like behind the same cold line without a hole. A small trail, less than about a third of what is there anyway, could have been missed.

## What is not understood

After a long wait there are still pairs of mismatches that ought to be able to vanish, about four in five of them on ribbons that never touch the hole. Even the best tiling found for a hole has more mismatches than the simple count demands. These runs do not tell why. Some of the pairs may be forced after all, by a rule that the simple count does not know; others were just not removed in time.

## Beside the real experiment

Wang and co-workers watched a real quasicrystal grow round pores and imitated it with a million particles. In their simulation a line of poor order appears where the two arms close behind the pore, and then fades. I looked for that line afterwards and did not find it. The likely reason: their crystal *grows*, tile by tile, and two arms have to join.
My tiling is already whole, and only the cold arrives from two sides. Two other things that they saw are here as well: the order rises slowly everywhere, and the tiling is strained along the wall of the pore. In theirs the wall is loose and disordered; in mine it is rigid, and the strain stays.

## What went wrong on the way

* **Small trials can shout.** Eight trial runs said that an open door makes the repair twice as slow, "2.2 give or take 0.2". With 80 runs it is 0.97. The "give or take" was itself a guess from only four starting tilings. I had written the line down as an expected failure and left it in; it passed.
* **A predicted number was off.** I expected 0.6 per edge length and measured 0.72. The test allowed 0.12 and, as I worked out afterwards, it was 0.115 off: passed, but only just. The law is right, my number was not.
* **Tests can sleep.** Before the real runs, mistakes were planted in the programs on purpose, twice and independently. Many of them passed all tests. New tests were written until each was caught. This also turned up two real slips: a check that would not have noticed a ribbon piece that had gone, and a line of the analysis that did not do what the text said. Both were put right before the real runs.

## Try it yourself

`python -m pytest tests/m9` runs the tests in about eight minutes (needs a C compiler). `python scripts/m9/figures.py` draws the figures from the stored runs.
