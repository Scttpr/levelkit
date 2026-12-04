#!/usr/bin/env python3
"""Self-test of check_netlist.py: the mock-up must pass, corrupted copies must fail with the right message.

    source hardware/tools/kicad-env.sh
    py hardware/tools/selftest.py WORKDIR        # WORKDIR: scratch directory, files are left there for inspection

Builds, from hardware/boards/lk-io4.kicad_pcb and hardware/io4/nets.json:
  ok.kicad_pcb          untouched copy                                   -> exit 0
  corrupt.kicad_pcb     U1 pins 3/4 un-crossed, R4.1 disconnected, R9 = 220, D2 on SOT-23-5, SW1.4 moved to VREF
  ok.xml / corrupt.xml  KiCad XML netlists (same structure as `kicad-cli sch export netlist --format kicadxml`)
                        corrupt.xml: R16 missing, TP8 + R18 added, D1 shorted (PU_T = VREF), renamed net, LED open
(designators of IO-4 v0.4)
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import quoteattr, escape

import pcbnew

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = ROOT / "hardware/io4/nets.json"
BOARD = ROOT / "hardware/boards/lk-io4.kicad_pcb"
CHECK = Path(__file__).with_name("check_netlist.py")


def xml_netlist(comps, nets, path):
    out = ['<?xml version="1.0" encoding="utf-8"?>', '<export version="E">', "  <components>"]
    for ref, c in comps.items():
        out.append(f"    <comp ref={quoteattr(ref)}>\n      <value>{escape(c['value'])}</value>\n"
                   f"      <footprint>{escape(c['footprint'])}</footprint>\n    </comp>")
    out.append("  </components>\n  <nets>")
    for i, (name, pads) in enumerate(nets.items(), 1):
        out.append(f'    <net code="{i}" name={quoteattr(name)} class="Default">')
        out += [f'      <node ref={quoteattr(p.split(".")[0])} pin={quoteattr(p.split(".")[1])} pintype="passive"/>'
                for p in pads]
        out.append("    </net>")
    out.append("  </nets>\n</export>")
    path.write_text("\n".join(out) + "\n")


def run(design, expect, *must_contain):
    r = subprocess.run([sys.executable, "-B", str(CHECK), str(GOLDEN), str(design)], capture_output=True, text=True)
    text = "\n".join(l for l in (r.stdout + r.stderr).splitlines() if "Debug:" not in l)
    print(f"\n$ check_netlist.py nets.json {design.name}\n{text}\nexit code {r.returncode}")
    ok = r.returncode == expect and all(m in text for m in must_contain)
    for m in must_contain:
        if m not in text:
            print(f"SELFTEST: expected message not found: {m!r}")
    return ok


def main():
    work = Path(sys.argv[1])
    work.mkdir(parents=True, exist_ok=True)
    golden = json.loads(GOLDEN.read_text())
    results = []

    shutil.copy(BOARD, work / "ok.kicad_pcb")
    results.append(run(work / "ok.kicad_pcb", 0, "PASS"))

    b = pcbnew.LoadBoard(str(BOARD))
    pad = {f"{f.GetReference()}.{p.GetNumber()}": p for f in b.GetFootprints() for p in f.Pads()}
    fp = {f.GetReference(): f for f in b.GetFootprints()}
    net = b.GetNetsByName()
    pad["U1.3"].SetNet(net["XA2"])                         # un-cross channels 2/3 on the TXU
    pad["U1.4"].SetNet(net["XA3"])
    pad["R4.1"].SetNetCode(0)                              # EN_LSF pull-down left open
    fp["R9"].SetValue("220")                               # 22 R inrush resistor with the wrong value
    fp["D2"].SetFPID(pcbnew.LIB_ID("Package_TO_SOT_SMD", "SOT-23-5"))
    pad["SW1.4"].SetNet(net["VREF"])                       # pole B throw (OE_TXU) tied to VREF
    b.Save(str(work / "corrupt.kicad_pcb"))
    results.append(run(work / "corrupt.kicad_pcb", 1,
                       "U1.3 is on net 'XA2'", "U1.4 is on net 'XA3'", "R4.1 is not connected, expected on net EN_LSF",
                       "R9 value is '220'", "D2 footprint is SOT-23-5", "SW1.4 is on net 'VREF'",
                       "FAIL: 6 difference(s)"))

    comps = {r: {"value": (c.get("value_accept") or [c["value"]])[0], "footprint": "Lib:" + c["footprint"]}
             for r, c in golden["components"].items()}     # doc values (4k7, 100nF, TXU0204PWR...), lib nicknames
    nets = {n: list(p) for n, p in golden["nets"].items()}
    nets.update({f"unconnected-({p.replace('.', '-Pad')})": [p] for p in golden["no_connect"]})
    xml_netlist(comps, nets, work / "ok.xml")
    results.append(run(work / "ok.xml", 0, "PASS"))

    del comps["R16"]
    nets["EN_RAW"].remove("R16.1"); nets["GND"].remove("R16.2")
    comps["TP8"] = {"value": "TestPoint", "footprint": "TestPoint:TestPoint_Pad_D1.0mm"}
    nets["GND"].append("TP8.1")
    comps["R18"] = {"value": "10k", "footprint": "Resistor_SMD:R_0603_1608Metric"}
    nets["3V3"].append("R18.1"); nets["Net-(R18-Pad2)"] = ["R18.2"]
    nets["VREF"] += nets.pop("PU_T")                       # D1 bypassed: phantom-VREF path back (v0.3 bug)
    nets["/host/S1"] = nets.pop("H1")                      # renamed only
    nets["LED_K"] = ["LED1.2"]; nets["LED_A"].remove("LED1.2")
    xml_netlist(comps, nets, work / "corrupt.xml")
    results.append(run(work / "corrupt.xml", 1,
                       "R16 (10k, R_0603_1608Metric) is not in the design", "R18 (10k", "R18.1 (not in the golden netlist) is on net '3V3'",
                       "golden nets PU_T and VREF are one net ('VREF')", "golden net H1 is named '/host/S1'",
                       "net 'Net-(R18-Pad2)' connects only R18.2", "LED1.2 is on net 'LED_K' (single-pad net)",
                       "TP8 (TestPoint) not in the golden netlist, allowed"))

    (work / "bad.xml").write_text("<export><components/></export>")
    results.append(run(work / "bad.xml", 2, "not a KiCad XML netlist"))
    print(f"\nSELFTEST: {sum(results)}/{len(results)} cases behaved as expected")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
