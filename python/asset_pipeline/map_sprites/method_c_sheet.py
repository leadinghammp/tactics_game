"""Method C, step 2: crop the generated frames into cells, lock the palette through Kiln, write the sheet."""
import json

import numpy as np
from PIL import Image

import common as cm
import finish
import kil

keys = cm.frame_list()
cells, sizes = zip(*(cm.to_cell(Image.open(cm.OUT / "C" / "raw" / f"{cm.key(*f)}.png")) for f in keys))
locked = kil.lock(np.stack(cells))
took = json.loads((cm.OUT / "C" / "time.json").read_text())["seconds"]
finish.write("C", {cm.key(*f): locked[n] for n, f in enumerate(keys)},
             dict(build_seconds=round(took), frames_over_32px=sum(max(s) > 32 for s in sizes),
                  frames_outside_22_30=sum(not 22 <= max(s) <= 30 for s in sizes)))
finish.compare()
