"""A made-up project that photographs plants. It is only read, never run."""
import json
from pathlib import Path

import cv2
import serial
import yaml
from PIL import Image

from plantcam import upload

try:
    import ujson
except ImportError:
    ujson = json
