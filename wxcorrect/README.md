# wxcorrect

Quality control of a station's observations with the wxqc checks (a Zig library loaded through ctypes) and the
thresholds of wxconfig, and replacement values for what it flags. Taken out of admin-api so other services can run
QC too. The wheel carries `libwxqc`, copied from `../wxqc/zig-out/lib` by `hatch_build.py`.
