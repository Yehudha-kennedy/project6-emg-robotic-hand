# Selected InMoov-derived hand and wrist meshes

## Contents and scope

The release contains 23 binary STL files in cad_stl/STL_derecha, arranged in four top-level folders and five inventory categories: right-hand i2Hand, SG90 pulleys, i2 transmission, InMoov V4 forearm, and reinforced RotaWrist components. The selected files contain 48 geometric mesh bodies. A mesh body is not necessarily a separate functional part.

This is a selected, incomplete set, not a complete validated hand kit. There is no parametric CAD, STEP source, slicer project, 3MF, G-code, validated scale, measured printer profile, or physical fit record. The STL format does not store a unit declaration. Confirm the displayed dimensions in the slicer before printing.

Use the path-level cad_stl/MANIFEST.csv and STL_derecha/Documentacion/Inventario_STL.csv to check filenames, mesh bytes, triangle counts, SHA-256 values, source inventory, and estimated material. Run python cad_stl/tools/verify_meshes.py from the repository root to check the 23 meshes and regenerate the manifest. The Spanish visual inventory in STL_derecha/Documentacion/Inventario_visual_STL.png is a companion overview.

## Attribution, license, and changes

Attribution: Gaël Langevin / InMoov, The new InMoov Hand (2020), https://inmoov.fr/inmoov-hand/; related Hand i2 page: https://inmoov.fr/hand-i2/; InMoov Download page: https://inmoov.fr/download/.

The upstream InMoov assets are identified by the project as Creative Commons Attribution-NonCommercial 3.0 Unported (CC BY-NC 3.0): https://creativecommons.org/licenses/by-nc/3.0/. This notice is limited to the attributed InMoov-derived STL assets and does not license unrelated project code or documentation. It does not imply InMoov endorsement.

The local preparation records describe these changes:

- The SG90 pulley file is derived from an SG90 4.8 mm base profile and has a circularized, nominal 5.10 mm inner shaft cavity. The nominal cavity is not a verified fit or torque-transmitting coupling.
- The main 29 mm transmission gear was extracted from the split i2_WristGearV1 set and translated to the print origin; its recorded dimensions and teeth were not changed.
- Six i2_WristGearV1 bodies are supplied as separate files. Do not add the old combined seven-body file on top of those splits.
- The RotaWrist3 file is a pre-existing reinforced local variant. This release did not perform a new strength analysis or physical test.
- The remaining files are selected as received in the local set. An exact upstream-file byte comparison was not performed, so that statement does not establish byte identity with a specific upstream archive.

### Secondary repository overlap

At the `fiifidawson/S.A.R.R.A` public repository revision `e7af02821fb1813cdce1e0e7c977571ef15ef1dc`, six selected files have byte-identical Git blob hashes to files in that repository: `robpart2V4.stl`, `robpart3V4.stl`, `robpart4V4.stl`, `robpart5V4.stl`, `RotaWrist1V4.stl`, and `RotaWrist2V3.stl`. Its README describes the mechanical system as an InMoov hand and forearm. This confirms that identical copies are present there, not which archive supplied the local files or who authored the original meshes. The S.A.R.R.A repository also has a root MIT license; this release does not treat that repository-level license as replacing the InMoov terms for these derived design assets. The local preparation note credits both Gaël Langevin/InMoov and Fiifi Dawson/S.A.R.R.A as source context. See `docs/THIRD_PARTY_NOTICES.md` for the attribution boundary. No endorsement by either project is implied.

## Print preparation

Read cad_stl/PRINTING_GUIDE.md before slicing. It separates the selected local reference profile from upstream Hand i2 settings and machine-specific parameters. Print and check a small calibration piece and one pulley before committing material to the full set. Test fit and retention without power, force, or a person wearing electrodes.

The files and their geometric estimates do not establish printability, strength, tendon routing, joint clearances, or assembly. Do not use the printed mechanism with a person until the electrical and mechanical safety path has been independently reviewed.

## Alternate source package

Two content-distinct meshes from the user-supplied [`Mano_stl.zip`](variants/Mano_stl/README.md) are kept under `variants/Mano_stl/` and are covered by the root MIT license based on the repository owner's ownership statement. Thirteen of that archive's other entries match existing curated meshes by SHA-256, and its second pulley filename is an exact duplicate. The variants are not silently substituted into the 23-mesh InMoov-derived baseline; compare dimensions and fit before selecting them.
