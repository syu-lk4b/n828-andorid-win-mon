from pathlib import Path
import re
p=Path('outputs/phone-panel/index.html');s=p.read_text(encoding='utf-8')
s=re.sub(r'(<input id="(?:brightness|speed)"[^>]*>)',r'<div class="slider-wrap"><i class="slider-rail"></i>\1</div>',s)
s=s.replace('</style>','\n#lighting .slider-wrap{position:relative;height:20px}#lighting .slider-rail{position:absolute;left:0;right:0;top:9px;height:2px;background:#315b76;display:block}#lighting .slider-wrap input[type=range]{position:relative;background:transparent;border:0;box-shadow:none;z-index:1}\n</style>')
p.write_text(s,encoding='utf-8')
