# Perigee Zero: Europa Clipper Gravity-Assist Trajectory Reconstruction

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Data: NASA JPL HORIZONS](https://img.shields.io/badge/Data-NASA%20JPL%20HORIZONS-orange.svg)](https://ssd.jpl.nasa.gov/horizons/)
[![Organization](https://img.shields.io/badge/Astronomy%20Club-IIT%20Kanpur-purple.svg)](https://astroclubiitk.in/)

> **Winter Project 2026 · Astronomy Club, IIT Kanpur**  
> An interactive computational astrodynamics curriculum reverse-engineering NASA’s **Europa Clipper Mars–Earth Gravity-Assist (MEGA)** trajectory using real JPL HORIZONS ephemeris data.

## 1. Executive Summary

On **14 October 2024**, NASA launched **Europa Clipper**—the largest planetary exploration spacecraft ever flown by the agency—on a 2.9-billion-kilometer voyage to investigate the habitability of Jupiter's icy moon Europa. Beneath Europa’s fractured ice crust lies a global liquid water ocean harboring more water than all of Earth’s oceans combined.

However, launching a 5,800 kg spacecraft directly into a transfer orbit to Jupiter would demand an impossible quantity of propellant. Instead, mission navigators designed the **Mars–Earth Gravity-Assist (MEGA)** trajectory:

1. **Mars Flyby** — 1 March 2025 (altitude $\approx 884\text{ km}$)
2. **Earth Flyby** — 3 December 2026 (altitude $\approx 3,200\text{ km}$)
3. **Jupiter Orbit Insertion** — 11 April 2030

**Perigee Zero** is an open-source, hands-on educational laboratory created by the Astronomy Club at IIT Kanpur. Students with little to no prior programming background start with pure physics intuition (JEE-level vectors and conics) and progressively build a computational pipeline in Python that ingests real NASA/JPL state vectors, reconstructs the orbital geometry, simulates hyperbolic flybys, and measures the Earth slingshot.

---

## 2. What We Are Doing

Rather than relying on black-box commercial software or opaque astrodynamics toolkits, students build each piece from fundamental physics and vector mathematics:

```
                      [ The Rocket Equation ]
                       (Why not fly direct?)
                                 │
                                 ▼
                     [ Two-Body Orbital Mechanics ]
                  (Vis-viva, Hohmann transfer orbits)
                                 │
                                 ▼
                     [ Hyperbolic Flyby Geometry ]
               (v_infinity, turning angle, impact parameter)
                                 │
                                 ▼
                    [ Real NASA HORIZONS Data ]
               (Heliocentric & planetocentric vectors)
                                 │
                                 ▼
                   [ The Earth Flyby Analysis ]
                (Measuring closest approach & ΔKE)
                                 │
                                 ▼
                    [ The Slingshot Laboratory ]
             (Testing sensitivity: Can one flyby reach Jupiter?)
```

1. **Calculate the Fuel Limit**: Apply Tsiolkovsky's rocket equation to demonstrate mathematically why a direct Earth-to-Jupiter flight would require nearly 20 metric tons of fuel for a 3-ton dry spacecraft.
2. **Derive Two-Body Orbits**: Compute vis-viva velocities, circular and escape thresholds, and standard Hohmann transfer durations and $\Delta v$ budgets.
3. **Model the Hyperbolic Encounter**: Compute the hyperbolic excess speed ($v_\infty$), eccentricity ($e$), turning angle ($\delta$), and impact parameter ($b$) of a planetary gravity assist.
4. **Ingest Real JPL HORIZONS Ephemerides**: Process position and velocity vectors across multiple coordinate frames (ecliptic J2000, heliocentric, geocentric) and time standards (Julian Date TDB, UTC, IST).
5. **Measure the 3 December 2026 Earth Flyby**: Reconstruct Clipper’s encounter using hourly and high-resolution 1-minute ephemeris data, extracting the exact periapsis distance, velocity turn, and heliocentric kinetic energy gain ($\Delta \text{KE}$).
6. **Experiment in the Slingshot Lab**: Run sensitivity sweeps over approach velocity and perigee altitude to test the limits of patched-conic approximations against reality.

---

## 3. Cohort

### Mentors:

- Sayantan Mondal 250996
- Furzaan S Ullah 250378
- Sheetal 251012

### Mentees:

- Aarush Mehta 260016
- Aarush Mishra 260015
- Abhigyan Singh Bhadauria 260030
- Belekar Samyak Dhananjay 260257
- Durvasula Yashaswini Kameswari 261310007
- Eshan Rawat 260388
- Gaurav Goswami 260399
- M Aditya 260574
- Naman 260670
- Ojas Jain 260707
- Paanikarna Chaubey 260715
- Perna Karthikeya 260754
- Rishith Kyatham 260859
- Rishith Raj Raizada 260860
- Rohneesh Sachan 261290013
- Sanketh S Prabhu 260928
- Saurabh Keshri 260956
- Viraj Juneja 261195

---

## 4. References & Attribution

- **Mission Data**: Courtesy of NASA / Jet Propulsion Laboratory (JPL) Solar System Dynamics Group ([HORIZONS System](https://ssd.jpl.nasa.gov/horizons/)).
- **Mission Information**: NASA Science Europa Clipper Mission ([science.nasa.gov](https://science.nasa.gov/mission/europa-clipper/)).
- **Orbital Mechanics**: Curtis, H. D., _Orbital Mechanics for Engineering Students_; Braeunig, R. A., _Basics of Space Flight_.
- **Course Administration**: Designed and mentored by the **Astronomy Club, IIT Kanpur** for Winter Project 2026.

---

_“Somewhere, something incredible is waiting to be known.” — Carl Sagan_
