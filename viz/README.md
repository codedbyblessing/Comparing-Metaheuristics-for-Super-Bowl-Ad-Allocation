# Super Bowl ad allocation: animated visualization

An interactive, animated presentation built with **raylib** (via its Python binding, `pyray`).
It runs on the project's own results: the scenario model and allocators from
`SBSE_ad_allocation.ipynb`, the exact MILP optimum, and the cached search results in
`results_superbowl_DEMO_real.pkl`.

## Scenes

1. **The price of 30 seconds**: the average price of a 30-second Super Bowl spot from 1967 to 2026,
   and a stopwatch that spends one spot's price over 30 seconds of airtime (about $283K per second).
2. **On air**: a TV plays a 30-second ad for a made-up car brand, in real time, with a score
   bug and ad countdown on screen. Beside it the bill runs live: money paid so far, cost per
   second, viewers watching, cost per viewer, and how many years of US median household income
   (Census 2023, $80,610) each second costs. Press R to replay it, Space to pause.
3. **Same ad, wrong break**: two TVs play the same ad at the same time. On the left it airs in
   the busiest break of a close game, and on the right in the emptiest break of a blowout, where
   viewers are switching off. Squares fill in as viewers are reached (one square = 1M viewers,
   gold outline = the audience the advertiser was promised). At the end the right break has
   delivered and the wrong one shows the shortfall in red and the make-good refund the network owes.
4. **Not every commercial break is equal**: viewers in each break of the game. Breaks below the
   audience a guaranteed advertiser must reach turn red. Press 1, 2 or 3 to watch the bars change
   between a close game, a blowout and the game the search found.
5. **Naive vs optimized placement**: spots drop into the breaks, greedy (or CP-SAT, press C)
   on top and the exact optimum below, with ad sales, make-good refunds, net revenue and the
   money left on the table. Hover a spot for its advertiser, price and guarantee.
6. **Money left on the table**: the revenue gap for both allocators in all three games.

## Run it

Python 3.9 or newer. On a Mac use `python3` and `pip3`:

```bash
cd sbse_notebook/viz
pip3 install raylib                # provides the pyray module
python3 viz/superbowl_ads_viz.py
```

`viz_data.json` is already included btw

### Controls

| Key | Action |
|---|---|
| Right / Left (or N / P) | next / previous scene |
| 1 / 2 / 3 | close game / blowout / game found by search |
| C | compare the optimum with greedy or CP-SAT |
| Space | pause / resume |
| R | replay the current scene |
| F | fullscreen |

## Rebuild the data (optional)

`build_viz_data.py` re-runs the project's allocators and the exact optimum on the three games and
rewrites `viz_data.json`. Run it after changing the allocators, the scenario model or the pickle.

```bash
pip3 install numpy scipy ortools
python3 build_viz_data.py
```

It uses `sbse_core.py` and `allocators.py` from the notebook folder if the notebook has written
them, otherwise it extracts them from the notebook's `%%writefile` cells into this folder.

The three games:
- **Close game** and **Blowout** are the two example scenarios from the notebook.
- **Found by search** is the believable scenario (inside the 95% Mahalanobis realism radius) from the
  cached results where the greedy allocator's revenue gap is largest.

## Notes on the numbers

- Price history: reported average cost of a 30-second spot (Ad Age and Statista figures as reported
  in the press). These are approximate, so check them before citing on a slide.
- Spot prices, audiences and guarantees inside the game come from the project's scenario model
  (`sbse_core.py`, $7M to $10M per 30 seconds, 115M to 140M viewers per break).
- "Make-good refunds" are what the project's oracle (`assess`) says the network owes guaranteed
  advertisers for under-delivered audience. The optimum sometimes accepts a small make-good on
  purpose when that still earns more overall.
