# Measuring cell aggregates in brightfield images with CellProfiler and Cellpose

How many intact aggregates are present in a field, and how large are they? A segmentation mask determines both answers. If two touching aggregates receive one label, the count drops and the measured area of that object increases. If debris receives its own label, the count rises and small objects enter the size distribution.

This case study follows my work at Myo Palate across three experiments. I used CellProfiler to extract object-level measurements, investigated a discrepancy between image and instrument sizing, and later selected Cellpose 4 for segmentation of challenging brightfield fields. The endpoint was a measurement table that I could trace back to the objects in an image.

| Experiment | Comparison | Decision it informed |
| --- | --- | --- |
| CellProfiler object filtering | Candidate objects, retained objects and a manual field check | Which detected objects belong in the measurement table? |
| Aggregate sizing across conditions | Image-derived and Multisizer diameter trends | Under which imaging conditions does a mean diameter become hard to interpret? |
| Cellpose model selection | cyto3 and CPSAM overlays on challenging fields | Which segmentation output should feed the next measurement workflow? |

## What counts as an aggregate?

I used CellProfiler to turn brightfield fields into object-level measurements of size, shape, intensity and texture. Background fragments could enter the measurement table alongside intact aggregates. Checking which objects survived filtering was therefore part of the measurement itself.

![Two fields and their CellProfiler object labels](figures/cellprofiler-fields.png)

Across the pilot, filtering reduced 5,696 candidate objects to 2,723 retained aggregates with 107 CellProfiler features. In one inspected field the unfiltered count was 35. After filtering, the count was 21, matching the manual count for that field. Agreement on the count alone leaves boundary accuracy open.

![Example field used for the manual count check](figures/cellprofiler-qc.png)

The pilot retained about 48% of the original candidates. That fraction describes the impact of the filter on this dataset. To estimate sensitivity, a reviewer would also need to identify valid aggregates that detection or filtering missed. For example, the matching count of 21 could conceal one missed aggregate and one retained fragment. Reviewing the overlay alongside the count makes that failure visible.

*Record: CellProfiler image reference pilot, May 2025, pp. 1, 3–4.*

## When does an image-derived diameter change the conclusion?

In a separate 2025 experiment, I compared image-derived sizing with Multisizer measurements across seeding densities. The instrument showed a clearer increase in diameter with density. The image-derived mean changed less and the measurements became more variable at high density. That discrepancy raises a practical question: how much does the boundary assigned to each touching object affect the reported size distribution?

![Summary from the image and instrument measurement comparison](figures/measurement-comparison.png)

Each point of comparison represents a condition observed through two measurement methods. The experiment did not follow the same individual object through both instruments. Crowding and debris were plausible contributors to the discrepancy. To test that explanation, I would inspect boundaries in high-density fields and check whether correcting merges or removing fragments changes the image-derived distribution.

*Record: aggregate sizing by imaging and Multisizer, March 2025, pp. 11–12.*

## Which segmentation works on difficult fields?

In 2026 I compared Cellpose 3 (cyto3) and Cellpose 4 (CPSAM). The same sparse field makes the difference visible: inspect the faint background objects alongside the dark aggregates, especially in the upper half of the image.

| Brightfield input | Cellpose 3 | Cellpose 4 |
| --- | --- | --- |
| ![Sparse field](figures/sparse-input.png) | ![cyto3 overlay](figures/sparse-cyto3.png) | ![CPSAM overlay](figures/sparse-cpsam.png) |

The work log records more background detections with cyto3 and better handling of dense fields with CPSAM. I selected CPSAM for the downstream workflow. The dense example below shows where adjacent masks meet and where a reviewer should inspect boundaries.

| Dense field | Cellpose 4 instance masks |
| --- | --- |
| ![Touching aggregates](figures/dense-input.png) | ![CPSAM instance overlay](figures/dense-result.png) |

## From instance masks to measurement tables

I then used the label images to generate a table with one row per measured object and a per-image summary. This makes the consequences of a missed or merged object visible in both the count and the size distribution.

The recorded Python workflow reads a two-dimensional integer-labelled TIFF. Zero denotes background. For each positive label, `regionprops_table` measures its area by counting its pixels. The coloured overlays above are for human review; the integer labels are the input to measurement.

| Recorded output | Unit of observation | Contents |
| --- | --- | --- |
| `aggregate_measurements_long.csv` | One detected aggregate | Image identifier, per-image aggregate identifier, row index and projected area in pixels |
| `aggregate_summary_by_image.csv` | One field of view | Image identifier, aggregate count, total segmented area and mean object area in pixels |

Keeping both tables matters. If the aggregate count falls while total segmented area stays similar, a reviewer can return to the field and check for merged instances. The same pattern could also arise in a field with genuinely larger aggregates, so the overlay remains part of the interpretation. Physical sizing additionally requires the pixel calibration for the acquisition.

*Record: image analysis work log, March–April 2026, pp. 97–103.*

## Recovered pipeline and measurement code

The [CellProfiler pipeline](code/aggregate-features.cppipe) is the original 24-module pipeline text extracted from the feature-enhanced project archive. It includes illumination correction, primary and secondary object identification, outline generation, measurement of size, intensity, texture, granularity and neighbors, and spreadsheet export. To inspect it, load the pipeline in CellProfiler, review the input filename rules and output directories, then use Test Mode on a sample field. The module sequence was verified from the archive. The pipeline has yet to be rerun on the historical dataset.

The 2026 work log also preserves the Windows Cellpose invocation. The following single-line transcription replaces the original workstation paths with relative directories. It records the options supplied in that run; their behavior depends on the installed Cellpose version.

```sh
python -m cellpose --use_gpu --dir input --pretrained_model cpsam --diameter 120 --save_tif --savedir masks --verbose --flow_threshold 0.38 --cellprob_threshold 0.2
```

The [measurement utility](code/measure_masks.py) is a new portable adaptation of the recorded object-count and pixel-area calculation. With Python 3.10+, NumPy and Pillow installed, run the following from the repository root, using single-plane integer TIFFs named `*_masks.tif` or `*_masks.tiff` and a fresh output directory.

```sh
python code/measure_masks.py masks measurements
```

It exports the original instance ID and projected area per object, and count, total area and mean area per image. A background-only field has count zero and an empty mean. The later historical script also calculated calibrated diameters and shape features. The portable example keeps measurements in pixel units so it can be checked without microscope-specific calibration.

## A shared experiment for a collaboration

The historical runs answer two different questions: how to filter objects for measurement, and which Cellpose version to use on the later images. A matched evaluation would connect them directly. I would use CellProfiler as a common measurement environment so that a change in reported count or size can be traced to the mask supplied by each method.

1. **Select and annotate fields.** Include sparse, noisy and crowded images. Give each intact aggregate an instance ID. Agree in advance on how to handle edge objects, debris and uncertain boundaries. Let a second reviewer adjudicate ambiguous touching objects.
2. **Separate development from evaluation.** Tune the CellProfiler pipeline, cyto3 and CPSAM on development images. Hold out entire wells or batches where those identifiers exist, and keep every crop of an image in the same split. Record model versions and settings before evaluating the held-out set.
3. **Measure all masks consistently.** Import each label image into the same CellProfiler measurement pipeline. Use the same inclusion rules, pixel calibration and diameter definition. For projected area A, the area-equivalent circular diameter is `2 × sqrt(A / π)`.
4. **Report errors at the level where they matter.** Compare predicted and manual counts per field, then inspect split and merge errors against the instance annotations. Plot diameter distributions separately for sparse and crowded fields. Show one successful field and one failure beside the corresponding measurements.
5. **Make the selection reproducible.** Save the input identifier, annotation version, segmentation settings, output mask and measurement table for each evaluation field. This would let a collaborator inspect exactly which objects changed an apparent size trend.

This final comparison is a proposed collaboration experiment. The evidence shown above supports choosing CPSAM for the tested 2026 workflow. A general performance ranking across CellProfiler, cyto3 and CPSAM remains an open question.
