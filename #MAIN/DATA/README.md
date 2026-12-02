# Building and checking the Perigee Zero data

This file explains how to run `build_dataset_local.py` and `validate_dataset.py`, what the **pre** and **post** data mean, and what to do on Windows if the scripts won't run.

---

## 1. What the data means

| Tag                      | What it is                                                                                                                       | When it becomes available                                     |
| ------------------------ | -------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| **pre** (predicted)      | The trajectory NASA planned before the flyby, including planned course corrections.                                              | Already available.                                            |
| **post** (reconstructed) | The trajectory NASA computes after the flyby, from processed tracking data. This is the best estimate of what actually happened. | Only after NASA publishes it. Timing is not known in advance. |

The difference between pre and post measures how well navigation predicted the flyby. It is a result, not an error in our work.

**The rules:**

- Students work with **pre** for the main analysis. Do not switch them to post in the middle of the course.
- Every number in a report must state its tag.
- Quote NASA's official statement for what happened. Our files show what the data says.

---

## 2. What the build script produces

`build_dataset_local.py` queries JPL HORIZONS and writes these files:

| File                                                                       | Contents                                                                          | Used in                                 |
| -------------------------------------------------------------------------- | --------------------------------------------------------------------------------- | --------------------------------------- |
| `clipper_helio_daily.csv`                                                  | Clipper around the Sun, one row per day, 2024 to 2030                             | Notebook 4                              |
| `earth_helio_daily.csv`, `mars_helio_daily.csv`, `jupiter_helio_daily.csv` | Planets around the Sun, one row per day                                           | Notebook 4                              |
| `clipper_helio_earthflyby_hourly_<tag>.csv`                                | Clipper around the Sun, one row per hour, 28 Nov to 8 Dec 2026                    | Notebook 5                              |
| `earth_helio_earthflyby_hourly.csv`                                        | Earth around the Sun, same window (no tag: it is the same for both)               | Notebook 5                              |
| `clipper_geo_earthflyby_hourly_<tag>.csv`                                  | Clipper around Earth, one row per hour                                            | Notebook 5 (bend)                       |
| `clipper_geo_earthflyby_1min_<tag>.csv`                                    | Clipper around Earth, one row per minute, 3 hours either side of closest approach | Notebook 5 (closest approach, altitude) |
| `manifest.json`                                                            | Build time, row counts, checksums, closest-approach check                         | Provenance                              |

Files marked `<tag>` carry `pre` or `post` in their name.

The **one-minute** file matters: near closest approach Clipper moves about 39,000 km per hour, so an hourly table can miss the closest point by thousands of kilometres.

---

## 3. Before you start

You need:

- Python 3.9 or newer (check with `python --version`, or `py --version` on Windows).
- An internet connection (the build downloads from NASA).
- The `code/` folder, which contains `clipper_utils.py`, `build_dataset_local.py` and `validate_dataset.py`.

Keep the scripts in one folder, and run every command from that folder. Running from elsewhere causes `ModuleNotFoundError`.

---

## 4. Windows: opening a terminal

**Option A: Git Bash (recommended)**

1. You have git bash installed in desktop. Open that and navigate towards the code folder.
2. You can also open the terminal, and while adding a new tab, select gitbash.

**Option B: Command Prompt or PowerShell**
Use the commands in Section 5, replacing `source venv/bin/activate` with `venv\Scripts\activate`.

---

## 5. Set up the environment (once)

Inside the project folder, in Git Bash (this takes a lot of time):

```bash
python -m venv venv
source venv/Scripts/activate
python -m pip install --upgrade pip
python -m pip install numpy pandas scipy matplotlib astropy astroquery ipython
```

You should see `(venv)` at the start of the prompt. Every later command must run with it showing. If you close the window, activate again.

Check the install:

```bash
python -c "import numpy, pandas, scipy, astropy; print('OK')"
```

It should print `OK`.

---

## 6. Build the pre data (before the flyby)

The pre pack is built once and frozen. Build it into its own folder:

```bash
python build_dataset_local.py --tag pre --out data_pre
python validate_dataset.py data_pre pre
```

- The build takes a few minutes, because it makes several queries to NASA.
- The validation lines should all say **PASS**, and the last line should say **ALL CHECKS PASSED**.
- Note the closest-approach altitude the build prints (expected close to 3,200 km), and the build time.
- Copy the contents of `data_pre/` into `data/` for students. Keep `data_pre/` as the archive.
- Record the checksums from `data_pre/manifest.json`.

---

## 7. Build the post data (after the flyby)

Do this only once NASA has published the reconstructed trajectory. Check HORIZONS first, because the post data may not be ready.

```bash
python build_dataset_local.py --tag post --out data_post
python validate_dataset.py data_post post
```

- `--out data_post` keeps the post build away from the frozen `data/` folder. **Never build post into `data/`**, because that would overwrite the files students use.

**Check that the post data is really new.** If the post file is identical to the pre file, HORIZONS is still serving the prediction, and the reconstruction is not ready:

```bash
python -c "import pandas as pd; a=pd.read_csv('data_pre/clipper_geo_earthflyby_1min_pre.csv'); b=pd.read_csv('data_post/clipper_geo_earthflyby_1min_post.csv'); print('max difference in range_au:', (a.range_au-b.range_au).abs().max())"
```

A result of `0.0` means nothing has changed yet. Wait, and try again later.

**Record the provenance:** the retrieval date and time, the command you ran, and the new `manifest.json`, kept next to `data_post/`.

---

## 8. Deactivate the Python virtual environment

When you are finished, run this in the same terminal where the environment is active:

```bash
deactivate
rm -rf venv
```

The `(venv)` marker should disappear from the prompt. The second line removes all the installed dependencies to free up the extra space that was required. Closing the terminal also ends the activated session.

---

## 9. What validate_dataset.py checks

It reads one folder and one tag, and checks:

- every file has the expected column names,
- there are no missing values,
- time always increases,
- Earth stays about 1 AU from the Sun,
- the spacecraft's position from Earth matches its distance,
- the closest-approach altitude is in the expected range,
- the spacecraft spends a plausible number of hours inside Earth's sphere of influence.

Any line marked **FAIL** means a file is wrong or incomplete. Do not share a folder that fails.

---

## 10. If Windows will not run the scripts

**Symptom:** a message such as "Windows protected your PC", "This app has been blocked", or the script or `python` is blocked from running.

**Cause:** Windows 11 **Smart App Control** can block software it does not recognise. Git Bash and Python scripts can be affected.

**First, try again from Git Bash.** Many problems go away if you use the Git Bash route in Section 4.

**If it is still blocked, turn Smart App Control off temporarily:**

1. Open **Settings → Privacy & security → Windows Security → App & browser control**.
2. Open **Smart App Control settings**, and switch it **Off**.
3. Run the build and validation commands.
4. Switch Smart App Control back on afterwards.

**Important:** on Windows 11, once Smart App Control is turned off, Windows may not let you turn it back on without reinstalling Windows. Read the prompt carefully before you confirm. If you are not sure, ask a more experienced member before you change it, and keep the change as short as possible.

Only turn it off for trusted files that you have downloaded from this project's repository.

---

## 11. Common errors

| Message                              | Cause                               | Fix                                                            |
| ------------------------------------ | ----------------------------------- | -------------------------------------------------------------- |
| `ModuleNotFoundError: clipper_utils` | Wrong folder                        | Run commands from the project folder                           |
| `ModuleNotFoundError: astroquery`    | Venv not active, or install missing | Activate `venv`, reinstall                                     |
| `HORIZONS query failed`              | Network, or NASA service busy       | Wait and re-run. The script keeps going and lists failed files |
| Validation shows FAIL                | Incomplete or changed files         | Rebuild that folder. Do not edit files by hand                 |
| The post file equals the pre file    | Reconstruction not yet published    | Wait. Do not present as post                                   |

---

## 12. For mentees (this is optional)

Students do **not** need to build the data. The pre files in `data/` are everything they need for the course.

If you are curious how the data is obtained, it comes from NASA's JPL HORIZONS service. The optional astroquery mini-notebook shows how to ask it for a table yourself. Otherwise you may leave this alone.
