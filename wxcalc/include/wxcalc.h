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

/* Station pressure reduced to sea level with the standard lapse rate. station_hpa
   must be positive, temp_c above absolute zero, elevation_m above -500. */
int wx_sea_level_pressure(double station_hpa, double elevation_m, double temp_c, double *out);

/* Inverse of wx_dew_point. dew_point_c must not exceed temp_c. */
int wx_relative_humidity(double temp_c, double dew_point_c, double *out);

/* Vector mean of n wind readings: speeds >= 0, directions in [0, 360] degrees
   (meteorological, where the wind blows from). Writes the mean speed and direction. */
int wx_wind_mean(const double *speed_ms, const double *direction_deg, size_t n, double *out_speed, double *out_direction);

/* WMO rain intensity class of an hourly amount: 0 none, 1 light, 2 moderate, 3 heavy, 4 violent.
   mm_per_hour >= 0. */
int wx_precip_intensity(double mm_per_hour, int *out);

/* Steadman's apparent temperature (no radiation): rh_pct in [0, 100], wind_ms >= 0. */
int wx_apparent_temperature(double temp_c, double rh_pct, double wind_ms, double *out);

#ifdef __cplusplus
}
#endif

#endif
