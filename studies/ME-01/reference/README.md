# ME-01 · Reconstructing the TUMFTM fitting baseline

**The public example files do not contain a driving series.** At [revision d7ae2abf](https://github.com/TUMFTM/Tire_Parameter_and_Uncertainty_Estimation/tree/d7ae2abfad0d23d530a141d42375dbdce4df3c13) the filtered and three raw CSVs each have one all-zero data row. The [input audit](result.json) records four rejections. An estimate from observed force and slip remains open.

The fallback tests how well a bounded Nelder–Mead fit recovers **generated** front and rear longitudinal forces from the toolbox’s [published default coefficients](https://github.com/TUMFTM/Tire_Parameter_and_Uncertainty_Estimation/blob/d7ae2abfad0d23d530a141d42375dbdce4df3c13/outputs/default/tire_params_nelder.csv). Increasing the training slip range from ±0.02 to ±0.16 cut rear held-out error from **210.62 to 1.76 N**. Both front fits stayed below 0.001 N. The front solution reached the C and E bounds within 10⁻⁶.

| Generated observations | Front RMSE (N) | Rear RMSE (N) |
| --- | ---: | ---: |
| 41 slip points from −0.02 to 0.02 | 0.000789 | 210.620704 |
| 41 slip points from −0.16 to 0.16 | 0.000006 | 1.755210 |

## Identification and checks

We independently implemented the [Magic Formula Simple function](https://github.com/TUMFTM/Tire_Parameter_and_Uncertainty_Estimation/blob/d7ae2abfad0d23d530a141d42375dbdce4df3c13/src/utils/tiremodels.py) and [bounded least-squares fitting design](https://github.com/TUMFTM/Tire_Parameter_and_Uncertainty_Estimation/blob/d7ae2abfad0d23d530a141d42375dbdce4df3c13/src/param_fitting/param_fitting.py). The scalar shape is D sin(C atan(x − E(x − atan x))) with x equal to B times horizontally shifted slip. Normal load multiplies this shape and the vertical shift adds a force offset.

* Use exact generated forces at 3500 N with both offsets fixed at the published values. The [source settings](https://github.com/TUMFTM/Tire_Parameter_and_Uncertainty_Estimation/blob/d7ae2abfad0d23d530a141d42375dbdce4df3c13/setup/config.toml) supply the initial shape coefficients, their bounds and 1500 nearest-neighbour targets. Their repeated indices determine weights for the 41 observations.
* Compare the source start with a second prescribed start. Select by training sum of squared residuals. The two-start rule, clipped simplex implementation, 2500-iteration cap and convergence settings are local choices. The [result](result.json) retains all eight attempts.
* Challenge each fit at eight off-grid signed slips and two new loads. Check an independently rearranged trigonometric expression, the small-slip tangent and the generating coefficients' zero residual. The latter is a known global lower bound. The selected wide rear fit still has 4134 N² weighted training error, so simplex convergence did not guarantee parameter recovery.

This synthetic reconstruction uses the model family and objective from the [authors' study](https://arxiv.org/abs/2504.20863). It does not rerun their JAX/SciPy implementation, preprocessing, Bayesian estimator or empirical experiments. The force observations are noiseless and share a generating family with the fit. Independent tyre measurements are required for calibration and validation.

## Provenance and replay

[Local fixtures](fixtures.json) contain the six original CSV and configuration payloads encoded as JSON strings. The runner checks each original Git blob ID and the bundled [MIT notice](TUMFTM-LICENSE.txt) from Sven Goblirsch. The [protocol](protocol.json) records upstream implementation identities and SHA-256 pins for the local fixture, notice and [initial study](../README.md).

Run `python3.12 -I -S -B run.py --verify` in this directory for an offline byte comparison with the CPython 3.12.14 receipt. Simplex trajectories can be sensitive to floating-point library differences. Keep any mismatches for investigation.
