"""
validate_dataset.py -- run after build_dataset.py. Prints PASS/FAIL for every sanity check.
    python validate_dataset.py data pre
(rehearse offline with:  python validate_dataset.py data_synth synthetic)
"""
import sys, os
import numpy as np, pandas as pd
from clipper_utils import AU_KM, RADIUS, MU, soi_radius, SMA_AU, all_states_km

folder = sys.argv[1] if len(sys.argv) > 1 else "data"
tag = sys.argv[2] if len(sys.argv) > 2 else "pre"
SCHEMA = ["jd_tdb", "date_str", "x", "y", "z", "vx", "vy", "vz", "range_au"]
ok_all = True


def report(label, ok, extra=""):
    global ok_all
    ok_all &= bool(ok)
    print(("PASS  " if ok else "FAIL  ") + label + (("   " + extra) if extra else ""))


def rd(name):
    p = os.path.join(folder, name)
    return pd.read_csv(p) if os.path.exists(p) else None


files = [f for f in os.listdir(folder) if f.endswith(".csv")]
for f in sorted(files):
    d = pd.read_csv(os.path.join(folder, f))
    report(f"schema {f}", list(d.columns[:9]) == SCHEMA)
    report(f"no NaN  {f}", not d[SCHEMA[2:]].isna().any().any())
    report(f"time increasing {f}", bool((np.diff(d["jd_tdb"]) > 0).all()))

# helio distance of Earth ~ 1 AU
e = rd("earth_helio_earthflyby_hourly.csv")
if e is not None:
    r = np.linalg.norm(e[["x", "y", "z"]].to_numpy(), axis=1)
    report("Earth heliocentric distance ~ 1 AU (0.98-1.02)", ((r > 0.98) & (r < 1.02)).all(), f"range {r.min():.4f}-{r.max():.4f}")

# helio - helio == geo
c, g = rd(f"clipper_helio_earthflyby_hourly_{tag}.csv"), rd(f"clipper_geo_earthflyby_hourly_{tag}.csv")
if c is not None and e is not None and g is not None:
    same_time = np.allclose(c.jd_tdb, e.jd_tdb, atol=1e-9) and np.allclose(c.jd_tdb, g.jd_tdb, atol=1e-9)
    report("Earth-flyby tables share identical epochs", same_time)
    if same_time:
        diff = (c[["x", "y", "z"]].to_numpy() - e[["x", "y", "z"]].to_numpy() - g[["x", "y", "z"]].to_numpy())
        err_km = np.linalg.norm(diff, axis=1).max() * AU_KM
        report("Clipper_helio - Earth_helio == Clipper_geo (max err < 100 km)", err_km < 100, f"max err {err_km:.2f} km")
        rg = g["range_au"].to_numpy() * AU_KM
        alt = rg.min() - RADIUS["Earth"]
        print(f"INFO  hourly-grid minimum altitude {alt:,.0f} km (coarse; the 1-min file gives the exact value)")
        r_soi = soi_radius(SMA_AU["Earth"] * AU_KM, MU["Earth"])
        n_in = int((rg < r_soi).sum())
        report("spacecraft spends 30-120 h inside Earth's SOI", 30 <= n_in <= 120, f"{n_in} hourly samples inside {r_soi:,.0f} km")

m = rd("clipper_marscentric_marsflyby_1min.csv")
if m is not None:
    alt = m["range_au"].min() * AU_KM - RADIUS["Mars"]
    report("Mars flyby altitude ~ 884 km (+-60)", abs(alt - 884) < 60, f"{alt:,.0f} km")
z = rd(f"clipper_geo_earthflyby_1min_{tag}.csv")
if z is not None:
    alt = z["range_au"].min() * AU_KM - RADIUS["Earth"]
    report("Earth flyby altitude ~ 3200 km (+-150)", abs(alt - 3200) < 150, f"{alt:,.0f} km")

print("\nALL CHECKS PASSED" if ok_all else "\nSOME CHECKS FAILED - read the FAIL lines")
