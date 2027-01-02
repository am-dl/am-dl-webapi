import posixpath
import re
from urllib.parse import urlsplit

FILE_RATE = re.compile(r'(?:^|_)gr([0-9]+)(?:_|\.|$)')
GROUP_RATE = re.compile(r'(?:^|-)([0-9]+)(?:-|$)')
NAMES = (('atmos', ('atmos',)), ('ec3', ('ec-3', 'ec3', 'eac3', 'mp4a-a6')), ('ac3', ('ac3', 'ac-3', 'mp4a-a5')),
         ('aac', ('stereo', 'aac', 'mp4a')))


def codec(group, path):
    text = (group + ' ' + path).lower()
    return next((name for name, parts in NAMES if any(part in text for part in parts)), 'unknown')


def bitrate(url, group=''):
    match = FILE_RATE.search(posixpath.basename(urlsplit(url).path)) or GROUP_RATE.search(group)
    return int(match[1]) if match else 0
