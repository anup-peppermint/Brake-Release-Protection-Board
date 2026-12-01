"""Route the CURRENT brake_relay_board.kicad_pcb in place (keeps the user's hand placement).
Bottom layer (B.Cu) only, no vias. Does not touch placement. Run with kicad-python. Backup first; existing tracks are removed."""
import os, subprocess, pcbnew
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(ROOT, "brake_relay_board.kicad_pcb")
FR = os.path.expanduser("~/.cache/kicad-eda-mcp/freerouting.jar")
MM = pcbnew.FromMM
rep = os.path.join(ROOT, "Reports", "freerouting"); os.makedirs(rep, exist_ok=True)
dsn, ses = os.path.join(rep, "brake_relay_board.dsn"), os.path.join(rep, "brake_relay_board.ses")
if os.path.exists(ses): os.remove(ses)
b = pcbnew.LoadBoard(PCB)
ds = b.GetDesignSettings()
for t in list(b.GetTracks()): b.Delete(t)
# auto-named nets (Net-(D1-K) = BRAKE_24V, Net-(D3-K) = SW_REL, ...) fall in Default: route them like 'Brake'
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetTrackWidth(MM(1.0)); nc.SetClearance(MM(0.3)); nc.SetViaDiameter(MM(1.0)); nc.SetViaDrill(MM(0.5))
# user rule: copper on the bottom layer only -> temporary F.Cu keep-out (no tracks/vias) for the export
bb = b.GetBoardEdgesBoundingBox()
ko = pcbnew.ZONE(b); ko.SetIsRuleArea(True); ko.SetLayer(pcbnew.F_Cu)
ko.SetDoNotAllowTracks(True); ko.SetDoNotAllowVias(True)
ko.SetDoNotAllowPads(False); ko.SetDoNotAllowFootprints(False); ko.SetDoNotAllowZoneFills(False)
o = ko.Outline(); o.NewOutline()
for x, y in [(bb.GetLeft(), bb.GetTop()), (bb.GetRight(), bb.GetTop()), (bb.GetRight(), bb.GetBottom()), (bb.GetLeft(), bb.GetBottom())]:
    o.Append(x, y)
b.Add(ko)
assert pcbnew.ExportSpecctraDSN(b, dsn)
subprocess.run(["java", "-jar", FR, "-de", dsn, "-do", ses, "-mp", "60"], cwd=rep,
               stdout=open(os.path.join(rep, "fr.log"), "w"), stderr=subprocess.STDOUT, timeout=900)
assert os.path.exists(ses), "no SES, see fr.log"
b = pcbnew.LoadBoard(PCB)          # reload so the project net classes stay unchanged
for t in list(b.GetTracks()): b.Delete(t)
assert pcbnew.ImportSpecctraSES(b, ses)
pcbnew.SaveBoard(PCB, b)
bad = [t for t in b.GetTracks() if t.GetLayer() != pcbnew.B_Cu or t.GetClass() == "PCB_VIA"]
print("routed items:", len(b.GetTracks()), "not on B.Cu / vias:", len(bad))
