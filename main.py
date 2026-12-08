"""Hand in the keyframe sheet of video.mp4.

The film itself is made by make_video.py in this repository, which
draws every frame and synthesises every sound from code. This entry
program only copies keyframes.jpg (the sheet of 8 stills taken from
video.mp4 with the commands in the bounty rules) to the output path
the judge reads, and prints that path.
"""

import os
import shutil

out = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"),
                   "entry.png")
shutil.copyfile(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "keyframes.jpg"), out)
print(out)
