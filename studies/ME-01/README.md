# ME-01 · Excitation and tyre model error

**Does wider load and slip excitation reduce held-out tyre-force error?**

The narrow experiment retained **24 of 75** force laws. Adding six readings left one. That fit reproduced every held-out tanh force exactly, yet its error against the alternative law increased from **396.46 to 475.66 N**. The enriched prediction envelope covered 0 of 16 alternate forces, down from 7 of 16. More excitation eliminated coefficient ambiguity inside the assumed family while leaving the discrepancy between families exposed.

## What was measured

For signed slip s, normal load F and m = μ(F / 3500 N)^(-e), the force is F m tanh(Cs/m). The 75 candidate combinations span five μ levels, five slopes and three load exponents. The synthetic generator uses (1, 12, 0.1). Rounding to 10 N and a repeated signed perturbation of at most 20 N create the observations. The residual gate is 90 N for every reading. The retained set is a deterministic sensitivity ensemble, with no fitted probability interpretation.

The narrow screen uses four slips at 3500 N. The additional six observations cover two new loads and three larger slips. Both arms predict the **mean force** across surviving curves on the same 16 held-out load–slip pairs. The challenger replaces tanh(x) by 2 atan(πx/2)/π, preserving slope and limiting force. The runner checks sign symmetry and the small-slip derivative.

Among six possible extra measurements, 0.18 slip and 4600 N minimize the largest 90 N prediction bin to two models. Bin alignment is assumed and a real noisy reading could overlap adjacent bins. This criterion does not establish value for a downstream suspension decision.

## Transfer

The [result exchange](result.json) gives ME-02 the narrow ensemble and nominal coefficients with column meanings. Vertical tyre stiffness remains an independent assumption. Next, hold out an independently sourced force dataset and compare mixed model families under the same excitation budget.

## Scope and reproducibility

The [IV 2025 tyre identification study](https://arxiv.org/abs/2504.20863) motivates varying excitation. This pilot uses its own finite grid and synthetic data.
All values are explicit study assumptions or synthetic outputs. Held-out conditions were excluded from selection. They were visible to the author.

[Study protocol](protocol.json) · [Calculation](run.py) · [First result and case records](result.json)

Run `python3.12 -B run.py --verify` in this directory. The standard-library runner recomputes the cases and checks exact JSON bytes, including source, protocol and input hashes. The original runtime was CPython 3.12.14. A different math library can change the last digits. Preserve any discrepancy for investigation. The capture option uses exclusive creation to protect the initial record.
