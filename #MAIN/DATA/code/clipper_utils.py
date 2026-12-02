"""
clipper_utils.py  --  helper library for the Astronomy Club IITK Winter Project 2026
Project: "Reverse-engineering Europa Clipper's Mars-Earth gravity-assist trajectory"

Conventions (IMPORTANT - read once):
  * Distances in km, speeds in km/s, times in seconds unless a name says otherwise.
  * HORIZONS returns AU and AU/day. Convert with au_to_km() and aud_to_kms().
  * Vectors are numpy arrays of shape (3,). Frame = ecliptic J2000 unless stated.
  * mu = GM (gravitational parameter) in km^3/s^2.
"""
import os
import numpy as np
import pandas as pd

# --------------------------------------------------------------------------
# 1. CONSTANTS
# --------------------------------------------------------------------------
AU_KM = 149_597_870.7            # km  (IAU 2012 definition)
DAY_S = 86_400.0                 # s
AUD_TO_KMS = AU_KM / DAY_S       # 1 AU/day in km/s  (= 1731.4568...)
G0 = 9.80665                     # m/s^2 standard gravity (used with Isp)

MU = {                            # km^3/s^2
    "Sun":     1.32712440018e11,
    "Earth":   398600.4418,
    "Mars":    42828.375816,
    "Jupiter": 1.26686534e8,
}
RADIUS = {"Earth": 6371.0, "Mars": 3389.5, "Jupiter": 69911.0}   # mean radii, km
SMA_AU = {"Earth": 1.00000261, "Mars": 1.52371, "Jupiter": 5.2026}  # semi-major axes

HORIZONS_IDS = {                  # HORIZONS target ids
    "Clipper": "-159",            # VERIFY in Notebook 1 (see verify_horizons_id)
    "Sun": "10", "Earth": "399", "Mars": "499", "Jupiter": "599", "Moon": "301",
}


def au_to_km(x):
    return np.asarray(x) * AU_KM


def aud_to_kms(v):
    return np.asarray(v) * AUD_TO_KMS


def norm(v):
    return float(np.linalg.norm(v))


def unit(v):
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v)


def angle_deg(a, b):
    """Angle between two vectors, degrees."""
    c = np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
    return float(np.degrees(np.arccos(np.clip(c, -1.0, 1.0))))


# --------------------------------------------------------------------------
# 2. ROCKET EQUATION
# --------------------------------------------------------------------------
def rocket_dv(m0, mf, isp):
    """Tsiolkovsky: dv [km/s] = Isp*g0*ln(m0/mf)."""
    return isp * G0 * np.log(m0 / mf) / 1000.0


def mass_ratio(dv_kms, isp):
    """m0/mf needed for a given dv [km/s]."""
    out = np.exp(np.asarray(dv_kms, dtype=float) * 1000.0 / (isp * G0))
    return float(out) if np.ndim(out) == 0 else out


def propellant_needed(m_dry, dv_kms, isp):
    """Propellant mass [same unit as m_dry] to give a dry mass m_dry a delta-v."""
    return m_dry * (mass_ratio(dv_kms, isp) - 1.0)


# --------------------------------------------------------------------------
# 3. TWO-BODY BASICS
# --------------------------------------------------------------------------
def circular_speed(mu, r):
    return float(np.sqrt(mu / r))


def escape_speed(mu, r):
    return float(np.sqrt(2.0 * mu / r))


def vis_viva(mu, r, a):
    """v = sqrt(mu*(2/r - 1/a)). For hyperbola a < 0."""
    return float(np.sqrt(mu * (2.0 / r - 1.0 / a)))


def orbital_period(mu, a):
    return float(2.0 * np.pi * np.sqrt(a ** 3 / mu))


def hohmann(mu, r1, r2):
    """Hohmann transfer between circular coplanar orbits r1 -> r2 about a body mu."""
    a_t = 0.5 * (r1 + r2)
    v1 = circular_speed(mu, r1)
    v2 = circular_speed(mu, r2)
    vp = vis_viva(mu, r1, a_t)
    va = vis_viva(mu, r2, a_t)
    dv1, dv2 = vp - v1, v2 - va
    return {"a_transfer": a_t, "dv1": dv1, "dv2": dv2, "dv_total": abs(dv1) + abs(dv2),
            "tof_s": 0.5 * orbital_period(mu, a_t)}


def escape_burn_from_circular(mu_planet, r_park, v_inf):
    """Burn [km/s] from a circular parking orbit radius r_park to reach hyperbolic excess v_inf."""
    v_peri = np.sqrt(v_inf ** 2 + 2.0 * mu_planet / r_park)
    return float(v_peri - circular_speed(mu_planet, r_park))


def state_to_elements(r, v, mu):
    """Classical quantities from a state vector (works for ellipse and hyperbola)."""
    r, v = np.asarray(r, float), np.asarray(v, float)
    rn, vn = norm(r), norm(v)
    h = np.cross(r, v)
    evec = np.cross(v, h) / mu - r / rn
    e = norm(evec)
    energy = 0.5 * vn ** 2 - mu / rn
    a = -mu / (2.0 * energy)                 # negative for hyperbola
    p = norm(h) ** 2 / mu
    rp = p / (1.0 + e)
    out = {"h": h, "evec": evec, "e": e, "energy": energy, "a": a, "rp": rp,
           "inc_deg": float(np.degrees(np.arccos(h[2] / norm(h))))}
    if e < 1.0:
        out["ra"] = a * (1.0 + e)
        out["period_s"] = orbital_period(mu, a)
    return out


# --------------------------------------------------------------------------
# 4. SPHERE OF INFLUENCE, HYPERBOLIC FLYBY
# --------------------------------------------------------------------------
def soi_radius(a_planet_km, mu_planet, mu_sun=MU["Sun"]):
    """Laplace SOI: r = a*(m/M)^(2/5)."""
    return a_planet_km * (mu_planet / mu_sun) ** 0.4


def hyperbola_from_vinf_rp(mu, v_inf, r_p):
    """Everything about a flyby hyperbola from v_inf [km/s] and periapsis radius r_p [km]."""
    e = 1.0 + r_p * v_inf ** 2 / mu
    a = mu / v_inf ** 2                      # |a|
    delta = 2.0 * np.arcsin(1.0 / e)         # radians
    b = a * np.sqrt(e ** 2 - 1.0)
    vp = np.sqrt(v_inf ** 2 + 2.0 * mu / r_p)
    return {"e": float(e), "a_abs": float(a), "delta_rad": float(delta),
            "delta_deg": float(np.degrees(delta)), "b": float(b), "v_peri": float(vp)}


def flyby_from_state(r_rel, v_rel, mu):
    """
    Given a planet-relative state (r_rel, v_rel) on an incoming OR outgoing leg
    (inside the SOI), return the full 3-D flyby description.
      u_in  : unit vector of incoming asymptote velocity
      u_out : unit vector of outgoing asymptote velocity
      b_hat : unit vector from planet toward the incoming asymptote's closest-approach point
    """
    el = state_to_elements(r_rel, v_rel, mu)
    e = el["e"]
    if e <= 1.0:
        raise ValueError("State is not on a hyperbola (e <= 1).")
    h_hat = unit(el["h"])
    e_hat = unit(el["evec"])
    q_hat = np.cross(h_hat, e_hat)
    s = np.sqrt(e ** 2 - 1.0)
    u_in = (e_hat + s * q_hat) / e
    u_out = (-e_hat + s * q_hat) / e
    v_inf = float(np.sqrt(2.0 * el["energy"]))
    b_hat = np.cross(u_in, h_hat)
    return {"e": e, "v_inf": v_inf, "r_p": el["rp"], "u_in": u_in, "u_out": u_out,
            "b_hat": b_hat, "h_hat": h_hat,
            "delta_deg": float(np.degrees(2.0 * np.arcsin(1.0 / e)))}


def rotate_vinf(u_in, b_hat, delta_rad):
    """Outgoing asymptote direction after turning by delta toward the planet."""
    return np.cos(delta_rad) * np.asarray(u_in) - np.sin(delta_rad) * np.asarray(b_hat)


def heliocentric_energy_gain(V_planet, vinf_in_vec, vinf_out_vec):
    """Change in specific kinetic energy (km^2/s^2): V_planet . (vinf_out - vinf_in)."""
    return float(np.dot(V_planet, np.asarray(vinf_out_vec) - np.asarray(vinf_in_vec)))


def aphelion_from_state(r_helio, v_helio, mu_sun=MU["Sun"]):
    el = state_to_elements(r_helio, v_helio, mu_sun)
    return el


def sweep_altitude(V_planet, V_sc_in, h_hat, mu_planet, R_planet, altitudes_km,
                   r_planet_helio, mu_sun=MU["Sun"]):
    """
    Patched-conic sensitivity sweep.
    Hold the incoming v_inf vector and B-plane orientation fixed, vary only periapsis altitude.
    Returns a DataFrame: altitude, delta_deg, speed_after, a_AU, e, aphelion_AU, perihelion_AU.
    """
    vinf_in = np.asarray(V_sc_in) - np.asarray(V_planet)
    vinf = norm(vinf_in)
    u_in = vinf_in / vinf
    b_hat = unit(np.cross(u_in, h_hat))
    rows = []
    for alt in altitudes_km:
        fb = hyperbola_from_vinf_rp(mu_planet, vinf, R_planet + alt)
        u_out = rotate_vinf(u_in, b_hat, fb["delta_rad"])
        V_out = np.asarray(V_planet) + vinf * u_out
        el = state_to_elements(r_planet_helio, V_out, mu_sun)
        rows.append({"altitude_km": alt, "delta_deg": fb["delta_deg"],
                     "V_out_kms": norm(V_out),
                     "a_AU": el["a"] / AU_KM if el["e"] < 1 else np.nan,
                     "e": el["e"],
                     "aphelion_AU": el["ra"] / AU_KM if el["e"] < 1 else np.inf,
                     "perihelion_AU": el["rp"] / AU_KM})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# 5. NUMERICAL INTEGRATION
# --------------------------------------------------------------------------
def rk4_step(f, t, y, dt):
    k1 = f(t, y)
    k2 = f(t + dt / 2, y + dt / 2 * k1)
    k3 = f(t + dt / 2, y + dt / 2 * k2)
    k4 = f(t + dt, y + dt * k3)
    return y + dt / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)


def rk4_integrate(f, y0, t0, t1, dt):
    """Fixed-step RK4. Returns (times, states)."""
    n = int(np.ceil((t1 - t0) / dt))
    ts = np.empty(n + 1)
    ys = np.empty((n + 1, len(y0)))
    ts[0], ys[0] = t0, y0
    for i in range(n):
        h = min(dt, t1 - ts[i])
        ys[i + 1] = rk4_step(f, ts[i], ys[i], h)
        ts[i + 1] = ts[i] + h
    return ts, ys


def two_body_rhs(mu):
    def f(t, y):
        r = y[:3]
        return np.concatenate([y[3:], -mu * r / np.linalg.norm(r) ** 3])
    return f


def specific_energy_2body(y, mu):
    return 0.5 * np.dot(y[3:], y[3:]) - mu / np.linalg.norm(y[:3])


def make_sun_earth_rhs(earth_pos_func, mu_sun=MU["Sun"], mu_earth=MU["Earth"]):
    """
    Heliocentric equations of motion of a spacecraft under Sun + Earth gravity
    (Earth's position is a given function of time: earth_pos_func(t) -> km, shape (3,)).
    The Sun's acceleration of the (non-inertial) Sun-centred frame is negligible here
    because the Sun is the frame origin; we include the 'indirect' term of Earth on the Sun.
    """
    def f(t, y):
        r = y[:3]
        re = earth_pos_func(t)
        d = re - r
        a_sun = -mu_sun * r / np.linalg.norm(r) ** 3
        a_earth_direct = mu_earth * d / np.linalg.norm(d) ** 3
        a_earth_indirect = mu_earth * re / np.linalg.norm(re) ** 3   # Earth's pull on the Sun
        return np.concatenate([y[3:], a_sun + a_earth_direct - a_earth_indirect])
    return f


# --------------------------------------------------------------------------
# 6. DATA LOADING (HORIZONS with CSV fallback)
# --------------------------------------------------------------------------
VEC_COLS = ["x", "y", "z", "vx", "vy", "vz"]


def jd_tdb_to_utc_ist(jd):
    """Convert JD(TDB) from HORIZONS vectors to (UTC, IST) pandas Timestamps. Needs astropy."""
    from astropy.time import Time
    t = Time(jd, format="jd", scale="tdb").utc
    utc = pd.to_datetime(t.to_datetime())
    return utc, utc + pd.Timedelta(hours=5, minutes=30)


def fetch_horizons_vectors(target, center, start, stop, step, refplane="ecliptic"):
    """
    Query JPL HORIZONS through astroquery.
      target: HORIZONS id string e.g. '-159', '399'
      center: e.g. '500@10' (Sun body centre), '500@399' (Earth geocentre), '500@499' (Mars)
      step  : '1d', '60m', '1m' ...
    Returns a DataFrame with columns: jd_tdb, date_str, x,y,z [AU], vx,vy,vz [AU/day], range_au
    """
    from astroquery.jplhorizons import Horizons
    last_err = None
    for idt in (None, "majorbody"):
        try:
            obj = Horizons(id=target, id_type=idt, location=center,
                           epochs={"start": start, "stop": stop, "step": step})
            tab = obj.vectors(refplane=refplane).to_pandas()
            break
        except Exception as err:       # noqa
            last_err = err
            tab = None
    if tab is None:
        raise RuntimeError(f"HORIZONS query failed: {last_err}")
    out = tab.rename(columns={"datetime_jd": "jd_tdb", "datetime_str": "date_str", "range": "range_au"})
    return out[["jd_tdb", "date_str"] + VEC_COLS + ["range_au"]]


def load_csv(path_or_url):
    """Load one of the pre-downloaded CSVs (works for local path or a raw GitHub/Drive URL)."""
    return pd.read_csv(path_or_url)


def state_km(df, i):
    """Row i of a vector DataFrame -> (r [km], v [km/s]) numpy arrays."""
    r = au_to_km(df.loc[i, ["x", "y", "z"]].to_numpy(float))
    v = aud_to_kms(df.loc[i, ["vx", "vy", "vz"]].to_numpy(float))
    return r, v


def all_states_km(df):
    """Whole DataFrame -> (t [s since first row], R [N,3] km, V [N,3] km/s)."""
    R = au_to_km(df[["x", "y", "z"]].to_numpy(float))
    V = aud_to_kms(df[["vx", "vy", "vz"]].to_numpy(float))
    t = (df["jd_tdb"].to_numpy(float) - df["jd_tdb"].iloc[0]) * DAY_S
    return t, R, V


# --------------------------------------------------------------------------
# 7. SELF-CHECK HELPER FOR STUDENT NOTEBOOKS
# --------------------------------------------------------------------------
def check(label, got, expected, tol=1e-2):
    """Print a tick or cross. tol is RELATIVE tolerance."""
    try:
        ok = np.allclose(got, expected, rtol=tol, atol=0)
    except Exception:
        ok = False
    print(("PASS  " if ok else "FAIL  ") + label + ("" if ok else f"   (you got {got}, expected about {expected})"))
    return ok
