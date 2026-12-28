import json
import sys
import pcbnew
from pathlib import Path
b = pcbnew.LoadBoard(sys.argv[1])
out = {}
for f in b.GetFootprints():
    bb = f.GetCourtyard(pcbnew.F_CrtYd if f.GetLayer() == pcbnew.F_Cu else pcbnew.B_CrtYd).BBox() if hasattr(f, 'GetCourtyard') else f.GetBoundingBox(False)
    out[f.GetReference()] = [pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()), f.GetValue(), f.GetFPIDAsString(), b.GetLayerName(f.GetLayer()), f.GetOrientationDegrees()]
Path(sys.argv[2]).write_text(json.dumps(out), encoding='utf-8')
