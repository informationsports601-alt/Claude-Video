#!/usr/bin/env python3
"""Render the procedural animation at 4K (2160x3840); slow on CPU."""
import sys
import reel
if len(sys.argv)!=4:
    raise SystemExit("Usage: python render4k.py START_FRAME END_FRAME OUTPUT.mp4")
reel.render(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3],2160,3840)
