from pathlib import Path
from server import connect_phone
print(connect_phone((Path(__file__).parent/'current-url.txt').read_text().strip()))
import sys
if sys.stdin.isatty():
    input('Press Enter to close...')
