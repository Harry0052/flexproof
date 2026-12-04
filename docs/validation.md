# Validation

Reproduced by `make verify` from the pinned Building Data Genome Project 2 electricity file. The public meter is `Panther_office_Catherine`: 14,155 measured hours, no duplicate timestamps, and 466 missing hours between the first reading (2016-05-01 19:00) and the last (2017-12-31 23:00). No simulated meter rows are used. Figures below are the values `assess` emits for that pinned file.

For the source-clock window 2017-02-15 14:00–17:00 the baseline is 175.8739 kWh, measured energy is 154.3098 kWh, and the signed difference is +21.5641 kWh (+7.1880 kW on average). The historical-error sensitivity range is −21.84420 to +75.85465 kWh. It crosses zero, so the sign is not robust.

Of the 16 preceding same-weekday windows, each fit using only data preceding its own start, 9 have an absolute total error at least as large as 21.5641 kWh. Observed total errors on those windows run from −54.29055 to +43.40830 kWh. Interval RMSE is 9.1578 kWh for the median and 9.3695 kWh for the otherwise identical mean. Relative to the mean observed placebo interval, normalized RMSE is 15.2442% and signed normalized bias is +2.2366% (predicted minus observed, out of sample, without a regression degrees-of-freedom adjustment). These are descriptive residuals, not a confidence interval and not a claim of future coverage.

The 18 January 2017 14:00 window is one of those 16 calibration windows (four weeks earlier) and is the second selectable replay, at −23.8447 kWh. Its own sensitivity range is −56.27095 to +30.44585 kWh and also crosses zero. The 14 February 18:00 window is missing 19:00 and 20:00 and is withheld, not imputed.

The source does not document dispatch timestamps, occupancy, or weather interventions for these windows. The results are retrospective baseline diagnostics, not measured causal effects and not ASHRAE settlement estimates.
