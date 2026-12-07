"""Mean, change and slope of a metric over time.

Used for every trajectory feature: behavioural (months and weeks) and NLP (months).
"""

import numpy as np


def trajectory(values, min_points_for_slope=2):
    """Mean, change and slope of one metric. `values` has one row per user and one
    column per period (NaN = the user has no value for that period).

    mean   : average over the observed periods
    change : mean of the last two columns minus mean of the first two columns
    slope  : OLS slope of the metric on the period number, over the observed periods.
             With 5 observed months this is sum_t (t - 3)(m_t - mean) / 10.
    A value that cannot be computed (too few observed periods) stays missing.
    """
    observed = ~np.isnan(values)
    n_observed = observed.sum(axis=1)

    def mean_of(columns):
        part, seen = values[:, columns], observed[:, columns]
        total = np.where(seen, part, 0).sum(axis=1)
        count = seen.sum(axis=1)
        return np.where(count > 0, total / np.maximum(count, 1), np.nan)

    mean = mean_of(slice(None))
    change = mean_of(slice(-2, None)) - mean_of(slice(0, 2))

    t = np.arange(1, values.shape[1] + 1)
    t_mean = np.where(observed, t, 0).sum(axis=1) / np.maximum(n_observed, 1)
    t_dev = np.where(observed, t - t_mean[:, None], 0)
    m_dev = np.where(observed, values - mean[:, None], 0)
    denominator = (t_dev ** 2).sum(axis=1)
    slope = np.where(n_observed >= min_points_for_slope,
                     (t_dev * m_dev).sum(axis=1) / np.where(denominator > 0, denominator, 1), np.nan)
    return mean, change, slope
