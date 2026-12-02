"""
build_dataset_local.py -- MENTOR script, runs in a normal terminal (venv), no Colab needed.

Downloads the Europa Clipper / Earth / Mars / Jupiter state vectors from JPL HORIZONS
and writes them as CSV files into ./data (or a folder you choose).

Usage (from inside the project folder, with the venv active):

    python build_dataset_local.py --tag pre
    python build_dataset_local.py --tag post --out data
    python build_dataset_local.py --tag pre --only-earth      # quicker: skip the long daily tables

Arguments:
    --tag   "pre"  = predicted trajectory (use before the flyby, freeze on 2 Dec 18:00 IST)
            "post" = updated trajectory (use after NASA/JPL update the ephemeris)
    --out   output folder (default: data)
    --only-earth   skip the 2024-2030 daily tables (saves time; Earth-flyby tables still built)

Requires: numpy, pandas, astropy, astroquery (see the venv install step).
Needs internet access. HORIZONS is a public NASA service.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import sys

import numpy as np
import pandas as pd

from clipper_utils import (AU_KM, RADIUS, HORIZONS_IDS, fetch_horizons_vectors)

SUN, EARTH_C, MARS_C = "500@10", "500@399", "500@499"
ID = HORIZONS_IDS

# Flyby windows (UTC). Earth: +-5 days around 3 Dec 2026 21:15 UTC (NASA: 4:15 PM EST).
EARTH_WIN = ("2026-11-28 21:00", "2026-12-08 21:00")
# Mars: +-5 days around 1 Mar 2025 17:57 UTC (NASA: closest approach).
MARS_WIN = ("2025-02-24 18:00", "2025-03-06 18:00")


def build_jobs(tag, only_earth):
    """Return the list of (filename, target, centre, start, stop, step) jobs."""
    jobs = []
    if not only_earth:
        jobs += [
            ("clipper_helio_daily.csv", ID["Clipper"], SUN, "2024-10-15", "2030-04-11", "1d"),
            ("earth_helio_daily.csv",   ID["Earth"],   SUN, "2024-10-01", "2030-05-01", "1d"),
            ("mars_helio_daily.csv",    ID["Mars"],    SUN, "2024-10-01", "2030-05-01", "1d"),
            ("jupiter_helio_daily.csv", ID["Jupiter"], SUN, "2024-10-01", "2030-05-01", "1d"),
        ]
    jobs += [
        (f"clipper_helio_earthflyby_hourly_{tag}.csv", ID["Clipper"], SUN,     *EARTH_WIN, "60m"),
        ("earth_helio_earthflyby_hourly.csv",          ID["Earth"],   SUN,     *EARTH_WIN, "60m"),
        (f"clipper_geo_earthflyby_hourly_{tag}.csv",   ID["Clipper"], EARTH_C, *EARTH_WIN, "60m"),
        ("moon_geo_earthflyby_hourly.csv",             ID["Moon"],    EARTH_C, *EARTH_WIN, "60m"),
    ]
    if not only_earth:
        jobs += [
            ("clipper_helio_marsflyby_hourly.csv",       ID["Clipper"], SUN,    *MARS_WIN, "60m"),
            ("mars_helio_marsflyby_hourly.csv",          ID["Mars"],    SUN,    *MARS_WIN, "60m"),
            ("clipper_marscentric_marsflyby_hourly.csv", ID["Clipper"], MARS_C, *MARS_WIN, "60m"),
        ]
    return jobs


def utc_string(jd_tdb):
    from astropy.time import Time
    return Time(jd_tdb, format="jd", scale="tdb").utc.strftime("%Y-%m-%d %H:%M")


def save_csv(df, folder, name, manifest):
    path = os.path.join(folder, name)
    df.to_csv(path, index=False)
    sha = hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]
    manifest["files"][name] = {"rows": len(df), "sha256_16": sha,
                               "first": df["date_str"].iloc[0], "last": df["date_str"].iloc[-1]}
    print(f"  saved {name:55s} rows={len(df):5d}")


def one_minute_check(folder, geo_name, out_name, target, center, manifest, half_width_h=3):
    """Re-download a 1-minute window around the minimum of an hourly geocentric table."""
    geo = pd.read_csv(os.path.join(folder, geo_name))
    i = geo["range_au"].idxmin()
    jd0 = geo.loc[i, "jd_tdb"]
    from astropy.time import Time
    start = utc_string(jd0 - half_width_h / 24.0)
    stop = utc_string(jd0 + half_width_h / 24.0)
    df = fetch_horizons_vectors(target, center, start, stop, "1m")
    save_csv(df, folder, out_name, manifest)
    d_km = df["range_au"].min() * AU_KM
    when = df.loc[df["range_au"].idxmin(), "date_str"]
    return d_km, when


def main():
    p = argparse.ArgumentParser(description="Build the Europa Clipper HORIZONS data pack.")
    p.add_argument("--tag", choices=["pre", "post"], default="pre")
    p.add_argument("--out", default="data")
    p.add_argument("--only-earth", action="store_true")
    args = p.parse_args()

    os.makedirs(args.out, exist_ok=True)
    manifest = {"built_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                "tag": args.tag, "files": {}}
    failures = []

    print(f"Building pack: tag={args.tag}, folder={args.out}, only_earth={args.only_earth}")
    for name, tgt, ctr, a, b, step in build_jobs(args.tag, args.only_earth):
        print(f"-> {name}")
        try:
            df = fetch_horizons_vectors(tgt, ctr, a, b, step)
            save_csv(df, args.out, name, manifest)
        except Exception as err:          # keep going so one failed range does not stop the run
            msg = str(err)[:300]
            print(f"  !! FAILED: {msg}")
            manifest["files"][name] = {"error": msg}
            failures.append(name)

    # 1-minute windows around the actual minimum distance
    checks = [
        (f"clipper_geo_earthflyby_hourly_{args.tag}.csv", f"clipper_geo_earthflyby_1min_{args.tag}.csv",
         ID["Clipper"], EARTH_C, "Earth", RADIUS["Earth"], 3200),
    ]
    if not args.only_earth:
        checks.append(("clipper_marscentric_marsflyby_hourly.csv", "clipper_marscentric_marsflyby_1min.csv",
                       ID["Clipper"], MARS_C, "Mars", RADIUS["Mars"], 884))
    for geo_name, out_name, tgt, ctr, body, radius, expected_alt in checks:
        print(f"-> 1-minute window for {body} closest approach")
        try:
            if not os.path.exists(os.path.join(args.out, geo_name)):
                raise FileNotFoundError(f"{geo_name} missing; hourly download failed")
            d_km, when = one_minute_check(args.out, geo_name, out_name, tgt, ctr, manifest)
            alt = d_km - radius
            print(f"   {body}: min distance {d_km:,.0f} km at {when} UTC")
            print(f"   altitude over mean radius: {alt:,.0f} km (expected about {expected_alt} km)")
            manifest[f"{body.lower()}_ca_check"] = {"min_dist_km": d_km, "when_utc": when,
                                                    "altitude_km": alt, "expected_km": expected_alt}
        except Exception as err:
            print(f"   !! 1-minute check failed: {err}")
            failures.append(out_name)

    with open(os.path.join(args.out, "manifest.json"), "w") as fh:
        json.dump(manifest, fh, indent=2)

    print("\nDone.")
    if failures:
        print("Some files failed:", ", ".join(failures))
        print("Re-run the script; HORIZONS occasionally times out. Check the error text above.")
        sys.exit(1)
    print(f"Next: python validate_dataset.py {args.out} {args.tag}")


if __name__ == "__main__":
    main()
