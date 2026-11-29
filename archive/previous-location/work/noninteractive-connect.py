from pathlib import Path
p=Path('outputs/phone-panel/connect-phone.py');s=p.read_text(encoding='utf-8');s=s.replace("input('Press Enter to close...')", "import sys\nif sys.stdin.isatty():\n    input('Press Enter to close...')");p.write_text(s,encoding='utf-8')
