#ifndef WXQC_H
#define WXQC_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Return codes are wxcalc's: 0 ok, 1 invalid argument. A missing reading is NaN and is never flagged.
   Each check ORs its bit into flags[i]; clear flags before the first check. */
#define WXQC_FLAG_STEP 1
#define WXQC_FLAG_FLATLINE 2
#define WXQC_FLAG_SPIKE 4
#define WXQC_FLAG_RANGE 8

/* Flags a change from the previous present reading above max_per_hour scaled to the time between them.
   times_s strictly increasing, max_per_hour > 0. */
int wxqc_step(const double *values, const int64_t *times_s, size_t n, double max_per_hour, uint8_t *flags);

/* Flags every present reading of a run of equal values lasting at least min_duration_s (a stuck sensor).
   Missing readings inside the run do not break it. min_duration_s > 0. */
int wxqc_flatline(const double *values, const int64_t *times_s, size_t n, int64_t min_duration_s, uint8_t *flags);

/* Flags a reading more than sigma standard deviations from the mean of up to half_window present neighbours
   on each side, itself excluded; needs four neighbours. 0 < half_window <= 64, sigma > 0. */
int wxqc_spike(const double *values, size_t n, size_t half_window, double sigma, uint8_t *flags);

/* Flags a present reading outside [low, high] (the station's climate). low <= high. */
int wxqc_range(const double *values, size_t n, double low, double high, uint8_t *flags);

#ifdef __cplusplus
}
#endif

#endif
