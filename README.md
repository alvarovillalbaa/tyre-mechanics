# Tyre mechanics

**Does wider load and slip excitation reduce held-out tyre-force error?**

- [ME-01 · Excitation and tyre model error](studies/ME-01/README.md)
- [ME-01 · Reconstructing the TUMFTM fitting baseline](studies/ME-01/reference/README.md)

## Reproduce

Run the following offline checks from this repository using CPython 3.12. Each check preserves the original observations.

```sh
python3.12 -B studies/ME-01/reference/run.py --verify
python3.12 -B studies/ME-01/run.py --verify
```

The linked reports specify the evidence boundary, input sources and transfer limits.
