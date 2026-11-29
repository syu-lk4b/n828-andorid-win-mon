from pathlib import Path
p=Path('outputs/phone-panel/server.py');s=p.read_text(encoding='utf-8');s=s.replace("if BIND=='127.0.0.1':", "if urlsplit(url).hostname=='127.0.0.1':")
p.write_text(s,encoding='utf-8')
