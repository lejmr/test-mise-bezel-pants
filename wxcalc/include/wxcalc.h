#ifndef WXCALC_H
#define WXCALC_H

#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#define WX_OK 0
#define WX_INVALID_ARGUMENT 1

typedef struct {
    double min;
    double max;
    double mean;
} WxSummary;

/* Trailing mean over up to `window` points. out has n elements; the first
   window-1 outputs average the shorter prefix. Requires n > 0, window > 0. */
int wx_moving_average(const double *in, size_t n, size_t window, double *out);

/* Requires n > 0. */
int wx_summary(const double *in, size_t n, WxSummary *out);

/* Magnus formula. rh_pct must be in (0, 100]. */
int wx_dew_point(double temp_c, double rh_pct, double *out);

/* NWS Rothfusz regression. Below 26.7 C the heat index is defined as the air
   temperature. rh_pct must be in [0, 100]. */
int wx_heat_index(double temp_c, double rh_pct, double *out);

#ifdef __cplusplus
}
#endif

#endif
