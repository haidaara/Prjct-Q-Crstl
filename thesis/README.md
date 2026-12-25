# Master's thesis: working draft

*Matching-rule defects in Penrose tilings: equilibrium, healing, and the effect of pores and pinned regions.*

The thesis is written from the same runs as the paper (milestone M10 of the project). Nothing here is a
new result: every number comes from the records in `docs/` and `gates/`, in their corrected form.
**This repository is public.** Author, university, department, advisor and committee are red
placeholders and stay so until submission.

## Build and check

```
cd thesis
latexmk -pdf main.tex                     # needs pdflatex and biber
python figures/make_figures.py            # only to redraw the figures (numpy, matplotlib)
python check/check_model.py               # the formulas of Chapter 3 against the project's code
python check/check_thesis.py              # every number of the text against the records
```

`\draftnotesfalse` in `main.tex` removes the grey draft notes.

## State of each part

| Part | State | Records behind it |
|---|---|---|
| 1 Introduction | drafted | plan, novelty search of December 2026 |
| 2 Penrose tilings, phasons and random tilings | drafted | literature, see `SOURCES.md` |
| 3 The model | drafted, with proofs | `docs/m1`, `docs/m3`, `docs/m7/research-note.md` |
| 4 Measures of order | drafted | `docs/m2` |
| 5 Monte Carlo method and its tests | drafted | `docs/m4`, `gates/` |
| 6 Equilibrium | drafted | `docs/m5` |
| 7 Cooling and healing | extended outline with final numbers | `docs/m6` |
| 8 Pores and pinned regions | extended outline with final numbers | `docs/m7` |
| 9 Ordering behind a moving cold front | placeholder, no results | M8, under way |
| 10 Growth round an obstacle | placeholder, no results | M9, not started |
| 11 Conclusion | outline | |
| Appendices A to D | short drafts | `docs/m3`, `gates/`, amendments in Section 4 of the exit tests |

## Before submission

- **To fill in:** the placeholders in `main.tex` and `front/`, and the layout rules of the university. The
  layout now follows one public set of thesis guidelines as an example.
- **To read:** the sources listed as partly read or not read in `SOURCES.md`. The claim of novelty
  in Section 1.4 depends on them.
- **To check by a second reader:** the proofs of Chapter 3, first of all Corollary 3.7. Its closed form
  2|P² - PQ - Q²| was written for the thesis and is not in the project's records.
- **To deepen:** the theory behind the stiffness law and the term 2β e^(-2β) (Sections 2.6 and 6.2), the
  depth of the traps (7.2, 7.3), and the picture of a wall as source and sink (8.4).
- **To redraw:** the figures of Chapters 7 and 8 in the style of the others.
