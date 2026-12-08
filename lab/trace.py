"""Laboratório do fork: repete UMA execução (cenário + decoy) do run dev com o rastro do motor ligado.

Usa o pacote, a biblioteca e as configurações que scripts/run.py --mode dev deixou em .work/lab, o mesmo
binário e o mesmo isolamento Docker. Só lê; não muda nada do harness. Rastro em .work/lab/simulation/trace-*.
Uso (de dentro do harness): python3 <este arquivo> <work_dir> <scenario_id> <decoy_index> [<decoy_index> ...]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "verifier"), str(ROOT / "simulator")]
import isolation  # noqa: E402


def main():
    work = Path(sys.argv[1]).resolve()
    sid = sys.argv[2]
    idxs = [int(x) for x in sys.argv[3:]]
    package, output, configs = work / "simulation-package", work / "simulation", work / "scenario-configs"
    cfg = (configs / (sid + ".cfg")).read_text()
    kv = dict(line.split(" = ", 1) for line in cfg.splitlines() if " = " in line)
    seeds = kv["seeds"].split(",")
    for k in idxs:
        v = dict(kv)
        # `seeds` lists execution indices; the faulty set of execution k stays the k-th of the full list
        v.update(trace="true", trace_split="true", runs="1", max_runs="1", jobs="1", seeds=seeds[k])
        name = f"trace-{sid}-{k}"
        (configs / (name + ".cfg")).write_text("".join(f"{a} = {b}\n" for a, b in sorted(v.items())))
        binary = ROOT / "simulator/src/build/sim"
        mounts = [(package, "/package", False), (output, "/output", True),
                  (binary, "/tools/sim", False), (isolation.lean_prefix(ROOT), "/opt/lean", False),
                  (configs, "/scenarios", False)]
        common = ["--protocol_c", "/package", "--lean_prefix", "/opt/lean", "--cache", "/output/cache", "--jobs", "1"]
        if kv.get("memoize"):
            common += ["--memoize", kv["memoize"]]
        isolation.run(ROOT, work, "simulate", ["/tools/sim", "run", "--config", "/scenarios/" + name + ".cfg",
                      *common, "--out", "/output/" + name], mounts, work / (name + ".log"), timeout=900,
                      cwd="/output")
        print(name, "ok", flush=True)


if __name__ == "__main__":
    main()
