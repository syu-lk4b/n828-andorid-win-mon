from pathlib import Path
b=Path('outputs/phone-panel/startup.log').read_bytes();i=b.find(b'P\x00C\x00=');print(b[:i].decode(errors='replace'));print(b[i:].decode('utf-16-le',errors='replace'))
