# Third-party notices

## InMoov-derived STL assets

Attribution: Gaël Langevin / InMoov, *The new InMoov Hand* (2020), https://inmoov.fr/inmoov-hand/; related Hand i2 page: https://inmoov.fr/hand-i2/; additional forearm/wrist source listing: https://inmoov.fr/download/.

The official InMoov pages identify the relevant design files with the Creative Commons Attribution-NonCommercial 3.0 Unported license (CC BY-NC 3.0): https://creativecommons.org/licenses/by-nc/3.0/. This notice applies only to the 23 attributed InMoov-derived STL assets in `cad_stl/STL_derecha/`. It does not license unrelated project code, schematics, data, or documentation.

The local selection record describes a circularized nominal 5.10 mm SG90 pulley cavity, a main transmission gear extracted and translated to the print origin, six split wrist-gear bodies, and a pre-existing reinforced RotaWrist3 variant. The exact upstream archive revision and file-by-file byte identity were not verified. No endorsement by InMoov is implied. See `cad_stl/README.md` and `cad_stl/MANIFEST.csv` for file-level details and hashes.

Two content-distinct meshes from the user-provided `Mano_stl.zip` are retained as alternatives in `cad_stl/variants/Mano_stl/`. Their exact upstream revision and licence were not supplied; the files' consistency with an InMoov-derived hand does not establish their licensing terms. Review the local `MANIFEST.csv` before selecting either. This notice does not grant a licence to these two variants.

### Secondary repository overlap

At the public `fiifidawson/S.A.R.R.A` repository revision `e7af02821fb1813cdce1e0e7c977571ef15ef1dc`, Git blob hashes match six local files byte for byte: `robpart2V4.stl`, `robpart3V4.stl`, `robpart4V4.stl`, `robpart5V4.stl`, `RotaWrist1V4.stl`, and `RotaWrist2V3.stl`. Its README identifies the mechanical system as an InMoov hand; the path by which those bytes entered the local set is unknown. This overlap supports attribution context to Fiifi Dawson / S.A.R.R.A as a repository where identical files are available, not an assertion of authorship. The S.A.R.R.A repository has a root MIT license, but this release does not apply that license to InMoov-derived geometry or treat it as changing the upstream CC BY-NC 3.0 conditions. Sources: https://github.com/fiifidawson/S.A.R.R.A/tree/e7af02821fb1813cdce1e0e7c977571ef15ef1dc and https://github.com/fiifidawson/S.A.R.R.A/blob/e7af02821fb1813cdce1e0e7c977571ef15ef1dc/LICENSE.

## Software dependencies

- Arduino ESP32 platform and ESP32Servo are external build dependencies and are not vendored here. Install them from their official distribution channels and follow their respective licence terms.
- Python analysis dependencies are pinned in `requirements.txt`; acquisition-interface dependencies are in `adquisicion/python/requirements.txt`. Their upstream licences remain applicable.

## User-supplied project code

Acquisition, control, and analysis files from `mano-robotica-emg_1.zip`, plus the alternative LED control sketch, were supplied by the user. No code licence or upstream attribution file accompanied those archives. Do not assign a licence or claim authorship until the team confirms origin, course-edition eligibility, and redistribution rights.
