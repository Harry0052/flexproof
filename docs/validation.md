# Validation

For 2017-02-15 14:00–17:00 on the source clock, the reproduced baseline was 175.8739 kWh, measured energy 154.3098 kWh, and the signed difference +21.5641 kWh (+7.1880 average kW). Sixteen preceding same-weekday placebo windows, each fit using only data preceding its own start, give a 9.1578 kWh interval RMSE for the median versus 9.3695 kWh for the otherwise identical mean comparator. Relative to the mean observed placebo interval, normalized RMSE is 15.2442% and signed normalized bias is +2.2366% (predicted minus observed, out of sample, without regression degrees-of-freedom adjustments).

The historical aggregate prediction error ranged from −54.29055 to +43.40830 kWh. Subtracting that observed envelope from the event difference gives a −21.84420 to +75.85465 kWh sensitivity range. Because that range spans zero, even the direction is not robust to plausible historic variation. This is a descriptive range, not a probabilistic confidence interval or claim of future coverage.

The second real window is −23.8447 kWh; the incomplete third window is withheld, not imputed. The source does not document dispatch timestamps, occupancy or weather interventions for these windows. These are retrospective baseline diagnostics, not measured causal effects under ASHRAE settlement procedures. No simulated meter data or unvalidated estimated payouts are shipped.
