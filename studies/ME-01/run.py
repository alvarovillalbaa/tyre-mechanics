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
    inputs = {path.name: digest(path) for path in ROOT.glob("ME-*.json")}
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


def friction(slip, load, model, alternate=False):
    mu, slope, exponent = model
    peak = mu * (load / 3500) ** (-exponent)
    x = slope * slip / peak
    shape = 2 * math.atan(math.pi * x / 2) / math.pi if alternate else math.tanh(x)
    return load * peak * shape


def experiment():
    truth = (1, 12, 0.1)
    grid = [(mu, slope, e) for mu in (0.8, 0.9, 1, 1.1, 1.2)
            for slope in (10, 11, 12, 13, 14) for e in (0, 0.1, 0.2)]
    narrow = [(s, 3500) for s in (-0.025, -0.01, 0.01, 0.025)]
    broad = [(s, z) for z in (2400, 4600) for s in (0.06, 0.12, 0.18)]
    test = [(s, z) for z in (2100, 3100, 4100, 4900) for s in (-0.14, 0.04, 0.09, 0.20)]
    require(not set(test).intersection(narrow + broad), "overlapping conditions")
    symmetry = max(abs(friction(-s, z, m) + friction(s, z, m))
                   for m in grid for s, z in test)
    derivative = max(abs(friction(1e-8, z, m) / (z * 1e-8) - m[1])
                     for m in grid for z in (2000, 5000))
    require(symmetry == 0 and derivative < 1e-10, "odd symmetry or tangent")
    summary, cases, ensembles = {}, [], {}
    for label, inputs in (("narrow", narrow), ("enriched", narrow + broad)):
        readings = [(s, z, 10 * round(friction(s, z, truth) / 10) + (-20, 10, 20, -10)[i % 4])
                    for i, (s, z) in enumerate(inputs)]
        errors = [(max(abs(friction(s, z, m) - f) for s, z, f in readings), m)
                  for m in grid]
        accepted = [m for residual, m in errors if residual <= 90]
        require(truth in accepted, "known generator omitted")
        ensembles[label] = accepted
        summary[label + "_accepted"] = len(accepted)
        for alternate in (False, True):
            squared, covered = [], 0
            for s, z in test:
                ref = friction(s, z, truth, alternate)
                predictions = [friction(s, z, m) for m in accepted]
                covered += min(predictions) - 1e-8 <= ref <= max(predictions) + 1e-8
                squared.append((sum(predictions) / len(predictions) - ref) ** 2)
            name = label + ("_atan" if alternate else "_tanh")
            summary[name + "_rmse_N"] = round(math.sqrt(sum(squared) / len(test)), 5)
            cases.append({"name": name, "covered": covered, "held_out": len(test),
                          "residuals_N": [round(v, 3) for v, m in errors]})
    choices = []
    for s, z in broad:
        predictions = [friction(s, z, model) for model in ensembles["narrow"]]
        bins = [math.floor(pred / 90) for pred in predictions]
        choices.append((max(bins.count(b) for b in bins), s, z))
    count, s, z = min(choices)
    summary.update(extra_test_slip=s, extra_test_load_N=z, largest_bin_models=count)
    exchange = {"producer": "ME-01@1.0", "domain": "assumed tanh grid, uncalibrated",
                "columns": ["mu_at_3500_N", "slope_per_unit_slip", "load_exponent"],
                "nominal": truth, "models": ensembles["narrow"]}
    return {"summary": summary, "cases": cases, "exchange": exchange,
            "checks": {"maximum_odd_error_N": symmetry,
                       "maximum_tangent_error": derivative,
                       "grid_size": len(grid), "disjoint_inputs": True}}



if __name__ == "__main__":
    main()
