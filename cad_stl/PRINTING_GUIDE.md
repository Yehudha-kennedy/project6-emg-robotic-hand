# General FDM printing guide for the selected STL set

This guide is a transferable starting workflow. It is not a universal slicer profile. The printer model, slicer, nozzle, build volume, filament brand, actual filament diameter, and bed surface were not provided, so this release contains no machine-specific profile or G-code.

## Files and expected material

The selected set has 23 binary STL files and 48 geometric mesh bodies across four top-level folders and five inventory categories. It is not a complete, mechanically validated hand kit. Check cad_stl/MANIFEST.csv and the Spanish inventory inside cad_stl/STL_derecha/Documentacion before slicing.

The grouped local inventory estimates 632.246 g of PLA for the selected geometry at its recorded profile. Rounded per-file rows sum to 632.244 g, a 0.002 g difference from the aggregate caused by rounding; the grouped total is used here. A 10–15% allowance gives approximately 695–727 g. One 1 kg spool is a practical purchase size, not a measured consumption record. The estimate does not include extra slicer supports, brims, purge, failed prints, or calibration pieces and is not a G-code estimate.

## Local profile recorded with this file set

These values describe the local preparation estimate. They are not validated settings for a particular printer and do not prove that the photographed prototype was printed this way.

| Setting | Local reference |
|---|---|
| Material | PLA; brand and actual spool not recorded |
| Scale | 100% on X, Y, and Z after confirming slicer dimensions |
| Infill | 20%, gyroid |
| Layer height | 0.20 mm for hand, adapter, covers, and forearm; 0.16 mm for pulleys, transmission, and wrist |
| Walls/perimeters | 4 for hand, covers, and forearm; 5 for adapter, pulley, transmission, and wrist |
| Top and bottom | At least 0.8 mm combined thickness as a starting target |
| Nozzle and filament reference | 0.4 mm nozzle, 1.75 mm filament, 0.42 mm line width |
| Temperature reference | Nozzle 200–215 °C; bed 50–60 °C |
| Initial speed reference | 30–50 mm/s |

Use values supported by the printer manufacturer, slicer machine preset, and filament spool first. Set the actual nozzle diameter and filament size. Check flow, bed level, adhesion, temperature, and dimensions with the manufacturer's calibration procedure. If a listed value conflicts with the specific hardware or material, follow that hardware and material specification and record the change.

## Adaptable workflow

1. Inspect each STL and confirm the slicer reports the expected approximate scale. STL files do not carry units. Do not use a scale multiplier just because the slicer labels the file differently.
2. Select the correct printer, nozzle, build plate, filament diameter, and filament profile. Do not export G-code for a printer until its exact profile has been selected.
3. Start with a calibration object and one low-cost part. Check the first layer, dimensional scale, holes, and surface quality before slicing the remaining files.
4. Use the orientation shown by the upstream part guidance when it is available. The local set does not include a verified orientation plan. Add support only where the part and slicer preview require it; the upstream Hand i2 guidance identifies support for some covers and tips.
5. Inspect every sliced layer, support interface, wall count, thin feature, and build-volume boundary in preview. Save the slicer project and its machine/material profile separately from the STL.
6. Print the SG90 pulley as an isolated fit check. Its circular cavity is nominally 5.10 mm and was adapted from a 4.8 mm SG90 base model. Check the actual servo shaft and a mechanical retention feature on an unpowered bench. The dimension does not guarantee fit or torque transfer.
7. Assemble and check clearances by hand without power. Confirm tendon routing, friction, and retention before any powered test. Do not attach it to a person.

## Keep upstream guidance separate

The official InMoov Hand i2 page recommends printing a calibration piece first and gives its own upstream recommendations, including up to 0.25 mm resolution, 30% infill, 2 mm wall thickness, and support for some parts. Those settings are not the local 20% gyroid estimate above and should not be silently combined. Check the official pages for the source design and current guidance: https://inmoov.fr/hand-i2/ and https://inmoov.fr/inmoov-hand/.

## Machine and workshop safety

Follow the printer manufacturer’s operating and ventilation instructions. Keep hands clear of the hotend and heated bed. Remove supports with appropriate hand tools and eye protection. Control plastic dust during sanding and clean the work area. Do not use solvents or post-processing chemicals unless their safety instructions and ventilation are understood.

## Reproducibility record

Record the printer model and firmware, slicer and version, nozzle size, filament brand and measured diameter, material and spool lot, bed surface, temperatures, layer height, walls, infill pattern/density, orientation, support and adhesion settings, scale, estimated mass, G-code hash, and outcome. No values for a specific machine were supplied for this release; no machine-specific G-code was generated.
