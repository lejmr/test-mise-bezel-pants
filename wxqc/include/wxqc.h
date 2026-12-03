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

/* Flags a change from the previous present reading above max_per_hour scaled to the time between them.
   times_s strictly increasing, max_per_hour > 0. */
int wxqc_step(const double *values, const int64_t *times_s, size_t n, double max_per_hour, uint8_t *flags);

#ifdef __cplusplus
}
#endif

#endif
