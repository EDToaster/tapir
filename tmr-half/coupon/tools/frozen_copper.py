#!/usr/bin/python3
"""Replay the accepted two-layer routing without FreeRouting or scratch boards."""
import json
import math
import sys
import pcbnew as k
from design import ROOT, STEM, uid
from place_board import W, H, RADIUS, xy
from route_board import windows, window_outline, retain_placement, POUR_EDGE_INSET

PLACED=ROOT / "build" / (STEM+".kicad_pcb")
FINAL=ROOT / (STEM+".kicad_pcb")
ROUTING=ROOT / "routing" / (STEM+".copper.json")
LAYERS={"F.Cu":k.F_Cu,"B.Cu":k.B_Cu}


def extract(board):
    rows=set()
    for t in board.GetTracks():
        net=t.GetNetname()
        if t.Type()==k.PCB_VIA_T:
            row=("via",net,*t.GetPosition(),t.GetWidth(k.F_Cu),t.GetDrillValue())
        elif t.Type()==k.PCB_TRACE_T:
            a,b=sorted((tuple(t.GetStart()),tuple(t.GetEnd())))
            row=(board.GetLayerName(t.GetLayer()),net,*a,*b,t.GetWidth())
        else:
            raise ValueError(f"Unexpected copper object: {t.Type()}")
        if row in rows:
            raise ValueError(f"Duplicate copper object: {row}")
        rows.add(row)
    if not rows:
        raise ValueError("No frozen copper")
    return sorted(rows)


def polygons(board):
    for i,(cx,cy) in enumerate(windows(),1):
        cut=k.ZONE(board)
        cut.SetIsRuleArea(True); cut.SetLayerSet(k.LSET.ExternalCuMask())
        cut.SetZoneName(f"K{i} optical window fill setback")
        for setter in (cut.SetDoNotAllowTracks,cut.SetDoNotAllowVias,cut.SetDoNotAllowPads,
                       cut.SetDoNotAllowFootprints):
            setter(False)
        cut.SetDoNotAllowZoneFills(True)
        cut.Outline().NewOutline()
        for x,y in window_outline(cx,cy,.405):
            cut.Outline().Append(xy(x,y))
        cut.SetUuid(k.KIID(uid("zone/"+cut.GetZoneName())))
        board.Add(cut)
    for name,layer in LAYERS.items():
        z=k.ZONE(board)
        z.SetLayer(layer); z.SetNet(board.FindNet("GND"))
        z.SetZoneName("GND fill "+name)
        z.SetUuid(k.KIID(uid("zone/"+z.GetZoneName())))
        z.SetLocalClearance(k.FromMM(.20)); z.SetMinThickness(k.FromMM(.20))
        z.SetPadConnection(k.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(k.FromMM(.25)); z.SetThermalReliefSpokeWidth(k.FromMM(.20))
        z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS)
        arc_radius=RADIUS-POUR_EDGE_INSET
        outline=z.Outline()
        outline.NewOutline()
        for cx,cy,a0 in ((W-RADIUS,RADIUS,-90),(W-RADIUS,H-RADIUS,0),
                         (RADIUS,H-RADIUS,90),(RADIUS,RADIUS,180)):
            for i in range(17):
                a=math.radians(a0+i*90/16)
                outline.Append(xy(cx+arc_radius*math.cos(a),cy+arc_radius*math.sin(a)))
        board.Add(z)


def restore():
    board=k.LoadBoard(str(PLACED))
    data=json.loads(ROUTING.read_text())
    if data["units"]!="nanometres" or data["version"]!=1:
        raise ValueError("Unrecognised frozen route schema")
    nets={n.GetNetname():n for n in board.GetNetsByNetcode().values()}
    for row in data["copper"]:
        layer,name,x,y,*tail=row
        a=k.VECTOR2I(x,y)
        if layer=="via":
            width,drill=tail
            t=k.PCB_VIA(board)
            t.SetViaType(k.VIATYPE_THROUGH); t.SetLayerPair(k.F_Cu,k.B_Cu)
            t.SetPosition(a); t.SetWidth(width); t.SetDrill(drill)
        else:
            ex,ey,width=tail
            t=k.PCB_TRACK(board)
            t.SetLayer(LAYERS[layer]); t.SetStart(a); t.SetEnd(k.VECTOR2I(ex,ey)); t.SetWidth(width)
        t.SetNet(nets[name]); t.SetLocked(True)
        t.SetUuid(k.KIID(uid("frozen-copper/"+json.dumps(row,separators=(",",":")))))
        board.Add(t)
    polygons(board)
    board.BuildConnectivity()
    if not k.ZONE_FILLER(board).Fill(board.Zones()):
        raise RuntimeError("Frozen routing: ground fill failed")
    if extract(board)!=[tuple(row) for row in data["copper"]]:
        raise RuntimeError("Frozen routing: track or via replay mismatch")
    if not k.SaveBoard(str(FINAL),board,True):
        raise OSError(FINAL)
    retain_placement(PLACED,FINAL)


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="capture":
        rows=extract(k.LoadBoard(sys.argv[2]))
        ROUTING.write_text('{"version":1,"units":"nanometres","copper":[\n'+
                           ',\n'.join("  "+json.dumps(row) for row in rows)+'\n]}\n')
        print(f"Captured {len(rows)} tracks and through vias")
    elif len(sys.argv)==1:
        restore()
    else:
        raise SystemExit("usage: frozen_copper.py [capture board.kicad_pcb]")
