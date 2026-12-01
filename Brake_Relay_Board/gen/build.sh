#!/bin/bash
# Brake Relay Board: schematic -> ERC -> netlist -> PCB placement (add --route to auto-route) -> DRC with parity
set -e
G="$(cd "$(dirname "$0")" && pwd)"; R="$(cd "$G/.." && pwd)"; P="$R/brake_relay_board"
mkdir -p "$R/Reports" "$R/Documentation"
python3 "$G/make_sch.py"
kicad-cli sch erc --severity-all -o "$R/Reports/ERC_report.txt" "$P.kicad_sch" >/dev/null; grep 'ERC messages' "$R/Reports/ERC_report.txt"
kicad-cli sch export netlist --format kicadsexpr -o "$R/Reports/brake_relay_board.net" "$P.kicad_sch" >/dev/null
python3 "$G/check_nets.py"
kicad-cli sch export pdf -o "$R/Documentation/Schematic_brake_relay_board.pdf" "$P.kicad_sch" >/dev/null
kicad-python "$G/make_pcb.py" "$@" 2>&1 | grep -v -i 'memory leak' || true
kicad-cli pcb drc --schematic-parity --severity-all -o "$R/Reports/DRC_report.txt" "$P.kicad_pcb" | grep Found
