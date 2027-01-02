import logging
import os
import sys

YELLOW, RESET = '\x1b[33m', '\x1b[0m'


class LineFormatter(logging.Formatter):
    def __init__(self, color):
        super().__init__('%(asctime)s %(message)s', '%Y/%m/%d %H:%M:%S')
        self.start, self.end = (YELLOW, RESET) if color else ('', '')

    def formatMessage(self, record):
        if record.levelno != logging.WARNING:
            return super().formatMessage(record)
        return f'{record.asctime} {self.start}Warning: {record.message}{self.end}'


def configure():
    color = sys.stderr.isatty() and not os.environ.get('NO_COLOR')
    if color and os.name == 'nt':
        os.system('')  # older Windows consoles print the color codes as text without this
    handler = logging.StreamHandler()
    handler.setFormatter(LineFormatter(color))
    logging.basicConfig(level=logging.INFO, handlers=[handler])
    for name in ('httpx2', 'httpcore2', 'hpack'):
        logging.getLogger(name).setLevel(logging.ERROR)
