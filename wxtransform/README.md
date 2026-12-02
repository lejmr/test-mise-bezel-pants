# wxtransform

Calculations and transformations of observations: derived values (dew point, heat index, sea level pressure) and
series operations, over the wxcalc C library through ctypes. The wheel carries `libwxcalc`, copied from
`../wxcalc/zig-out/lib` by `hatch_build.py`; build wxcalc first.

`wxtransform.units` converts between the units stations report in and the stored ones (formerly the wxunits member).
