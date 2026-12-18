"""Reproducible computational pilot. Only --capture writes, once."""
import argparse
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encode(data):
    return json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--capture", action="store_true")
    mode.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    protocol = ROOT / "protocol.json"
    spec = json.loads(protocol.read_bytes())
    inputs = {name: digest(ROOT / name) for name in spec["inputs_sha256"]}
    for name, pin in spec["previous_sha256"].items():
        require(digest(ROOT.parent / name) == pin, "first experiment changed")
    require(inputs == spec.get("inputs_sha256", {}), "exchange fixture mismatch")
    result = {
        "id": spec["id"], "version": spec["version"], "evidence": spec["evidence"],
        "protocol_sha256": digest(protocol), "code_sha256": digest(Path(__file__)),
        "inputs_sha256": inputs, **experiment(),
    }
    output = ROOT / "result.json"
    data = encode(result)
    if args.capture:
        with output.open("x", encoding="utf-8") as file:
            file.write(data)
    else:
        require(output.read_bytes() == data.encode(), "result mismatch")
    print(encode(result["summary"]), end="")


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def sources():
    import csv
    import io
    import tomllib
    files = json.loads((ROOT / "fixtures.json").read_bytes())["files"]
    spec = json.loads((ROOT / "protocol.json").read_bytes())
    license_bytes = (ROOT / "TUMFTM-LICENSE.txt").read_bytes()
    require(git_blob(license_bytes) == spec["reference_blobs"]["LICENSE"], "license changed")
    rejected = {}
    for name, row in files.items():
        raw = row["source_text"]
        require(git_blob(raw.encode()) == row["git_blob"], "upstream blob mismatch")
        if name.startswith("inputs/"):
            values = list(csv.DictReader(io.StringIO(raw)))
            all_zero = all(float(x) == 0 for sample in values for x in sample.values())
            require(len(values) == 1 and all_zero, "input differs from single zero example")
            rejected[name] = "one all-zero sample, no excitation or temporal variation"
    require(len(rejected) == 4, "incomplete example coverage")
    params = files["outputs/default/tire_params_nelder.csv"]["source_text"]
    options = tomllib.loads(files["setup/config.toml"]["source_text"])
    return next(csv.DictReader(io.StringIO(params))), options, rejected


def curve(x, coefficients):
    b, c, d, e = coefficients
    angle = b * x
    return d * math.sin(c * math.atan(angle - e * (angle - math.atan(angle))))


def nelder(cost, start, lower, upper):
    # Four-dimensional bounded simplex, with reflection, expansion and contraction.
    def point(values):
        p = tuple(max(lo, min(hi, v)) for lo, hi, v in zip(lower, upper, values))
        return cost(p), p

    simplex = [point(start)]
    for j in range(4):
        seed = list(start)
        delta = abs(start[j]) * 0.05 or 0.00025
        seed[j] += -delta if start[j] + delta > upper[j] else delta
        simplex.append(point(seed))
    for iteration in range(2500):
        simplex.sort()
        best, worst = simplex[0], simplex[-1]
        radius = max(abs(x - y) for _, p in simplex for x, y in zip(p, best[1]))
        if radius < 1e-8 and worst[0] - best[0] < 1e-6:
            return best, iteration, "converged"
        centroid = [sum(col) / 4 for col in zip(*(p for _, p in simplex[:-1]))]

        def extrapolate(factor):
            return point(x + factor * (x - y) for x, y in zip(centroid, worst[1]))

        reflected = extrapolate(1.0)
        if reflected[0] < best[0]:
            simplex[-1] = min(reflected, extrapolate(2.0))
        elif reflected[0] < simplex[-2][0]:
            simplex[-1] = reflected
        else:
            outside = reflected[0] < worst[0]
            compressed = extrapolate(0.5 if outside else -0.5)
            if compressed[0] < min(reflected[0], worst[0]):
                simplex[-1] = compressed
            else:
                simplex = [best] + [point((x+y)/2 for x, y in zip(best[1], p))
                                    for _, p in simplex[1:]]
    return min(simplex), 2500, "iteration_limit"


def experiment():
    row, options, rejected = sources()
    lo, hi, start = [tuple(options["params_" + name][k] for k in "BCDE")
                     for name in ("min", "max", "init")]
    count = options["nelder_options"]["sample_points"]
    summary = {"zero_example_inputs_rejected": len(rejected)}
    cases, check_errors = [], []
    for axle in ("front", "rear"):
        b, c, d, e, offset, bias = [
            float(row[axle + "_axle_x/" + key]) for key in ("B", "C", "D", "E", "S_H", "S_V")]
        truth = b, c, d, e

        def reference(slip, load):
            angle = b * (slip - offset)
            theta = math.atan2((1 - e)*angle + e*math.atan2(angle, 1), 1)
            return bias + load*d*math.cos(math.pi/2 - c*theta)

        tangent = (curve(1e-8, truth) - curve(-1e-8, truth)) / 2e-8
        require(abs(tangent - b*c*d) < 1e-9, "tangent check")
        test = [(sign * s, z) for s in (0.013, 0.037, 0.091, 0.147)
                for sign in (-1, 1) for z in (2500, 4400)]
        for label, half in (("low", 0.02), ("wide", 0.16)):
            # Aggregate the repeated nearest-neighbour indices, preserving SSE.
            weights = [0] * 41
            for i in range(count):
                weights[round(40*i/(count-1))] += 1
            require(sum(weights) == count and min(weights) > 0, "nearest neighbour weights")
            observations = []
            for i, weight in enumerate(weights):
                slip = half * (i-20) / 20
                require(all(slip != other for other, _ in test), "test slip overlaps")
                force = 3500 * curve(slip - offset, truth) + bias
                check_errors.append(abs(force - reference(slip, 3500)))
                observations.append((slip - offset, force, weight))

            def cost(p):
                return sum(w * (3500 * curve(x, p) + bias - force)**2
                           for x, force, w in observations)

            require(cost(truth) == 0, "generator mismatch")
            fits = [nelder(cost, seed, lo, hi) for seed in (start, (15, 1.2, 1.1, 0))]
            best = min(range(len(fits)), key=lambda j: fits[j][0][0])
            require(fits[best][0][0] < cost(start), "failed to improve initial coefficients")
            for j, ((value, coefficients), iterations, status) in enumerate(fits):
                errors = [load * curve(slip - offset, coefficients) + bias - reference(slip, load)
                          for slip, load in test]
                rmse = math.sqrt(sum(x*x for x in errors)/len(test))
                if j == best:
                    summary[axle + "_" + label + "_rmse_N"] = round(rmse, 6)
                cases.append({"axle": axle, "slip_half_width": half, "start": j,
                              "selected": j == best, "status": status, "iterations": iterations,
                              "coefficients_BCDE": coefficients, "training_sse_N2": value,
                              "source_initial_sse_N2": cost(start), "held_out_rmse_N": rmse,
                              "boundary_parameters": [key for key, x, a, z in zip("BCDE", coefficients, lo, hi)
                                                      if min(x - a, z - x) <= 1e-6]})
    require(max(check_errors) < 1e-8, "trigonometric reference")
    return {"summary": summary, "cases": cases, "input_rejections": rejected,
            "checks": {"max_reference_error_N": max(check_errors), "target_count": count,
                       "example_and_config_blobs": 6, "tangent_and_zero_residual": True}}



if __name__ == "__main__":
    main()
