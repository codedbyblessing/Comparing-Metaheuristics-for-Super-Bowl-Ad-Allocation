# Comparing-Metaheuristics-for-Super-Bowl-Ad-Allocation

Networks that air the Super Bowl currently use a manual approach  with negotiation-driven scheduling and rule-based constraints, not optimization.

This project applies search-based software engineering (SBSE) to the allocation of Super Bowl advertising. Metaheuristic search generates believable game-day scenarios (score margins by quarter, overtime, advertiser cancellations, late bookings, audience drops) and looks for ones in which an ad allocator returns a plan that looks valid (realistic) but under-delivers guaranteed audiences or leaves revenue on the table.

Three search algorithms are compared on the same evaluation budget:

- **NSGA-II**, which optimizes three objectives directly: failure severity, revenue gap to an exact optimum, and unrealism (Mahalanobis distance from a calibrated prior).
- **Weighted-sum genetic algorithm**, which folds the three objectives into one.
- **Random search**, as the baseline.

They are evaluated on hypervolume, IGD, evaluations to first (believable) failure, distinct failure clusters and mutation score, with Mann-Whitney U tests, Vargha-Delaney Â12 effect sizes and Holm-Bonferroni correction.

## Notebooks

| File | What it is |
|---|---|
| `SBSE_ad_allocation.ipynb` | The full experiment: subjects under test, scenario model and oracles, realism prior, search algorithms, metrics, mutation analysis, statistics and plots. Set `MODE = "FULL"` for the paper's 30 runs × 3,000 evaluations, or `FAST` for a run of a few minutes. |
| `SBSE_ad_allocation_demo.ipynb` | A shorter demo of the same pipeline. |
| `results_superbowl_DEMO_real.pkl` | Cached results from a demo run, calibrated on real data. |


<img width="480" height="296" alt="gif (1)" src="https://github.com/user-attachments/assets/a979ff35-751e-4807-8b54-8fd03c93bc0e" />

[Super Bowl ad visualization](viz/demo.gif) 

## Data sources

1. **Super Bowl Dataset (I–LIX)** on Kaggle, by Ronit Agarwal:
   <https://www.kaggle.com/datasets/ronitagarwal1/super-bowl-dataset-i-lix/data>
   Game results for Super Bowls I through LIX. The final margins are used to reweight playoff games so the prior matches how often Super Bowls end in close games or blowouts.

2. **nflfastR**, from the nflverse project:
   <https://github.com/nflverse/nflfastR/>

   nflfastR is an R package of functions to efficiently scrape NFL play-by-play data. It expands on nflscrapR and holds play-by-play data back to 1999, including drive and series information and its own models for Expected Points, Win Probability, Completion Probability and Expected Yards After the Catch. Its README recommends getting the data from the [nflverse-data play-by-play release](https://github.com/nflverse/nflverse-data/releases/tag/pbp) or with the `nflreadr` package rather than scraping. Those files cover complete seasons, both regular season and postseason, and are updated nightly during the season. This project loads that data in Python (`nflreadpy`, or the older `nfl_data_py`) and takes the end-of-quarter score margins of postseason games and the overtime rate to build the realism prior.

   The nflfastR README credits the original [nflscrapR](https://github.com/maksimhorowitz/nflscrapR) team (Maksim Horowitz, Ronald Yurko and Samuel Ventura) and Nick Shoemaker for [JSON play-by-play back to 1999](https://github.com/CroppedClamp/nfl_pbps). 

   > Carl, S., & Baldwin, B. *nflfastR: Functions to Efficiently Access NFL Play by Play Data.* R package. MIT License. <https://www.nflfastr.com/>, <https://github.com/nflverse/nflfastR>

4. **FiveThirtyEight Super Bowl ads**:
   <https://github.com/fivethirtyeight/superbowl-ads>
   The data behind FiveThirtyEight's story [*According To Super Bowl Ads, Americans Love America, Animals And Sex*](http://projects.fivethirtyeight.com/super-bowl-ads). `superbowl-ads.csv` lists ads from the 10 brands with the most Super Bowl ads from 2000 to 2020, each coded on seven traits (funny, shows product quickly, patriotic, celebrity, danger, animals, uses sex). This project uses it to measure how often competing brands in one category advertise in the same game, which sets the prior on the category-conflict gene.
