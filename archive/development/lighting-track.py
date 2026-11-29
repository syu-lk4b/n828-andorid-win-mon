from pathlib import Path
p=Path('outputs/phone-panel/index.html')
s=p.read_text(encoding='utf-8')
s=s.replace('height:20px;margin:0;background:transparent;cursor:pointer','height:20px;margin:0;background-color:transparent;background-image:linear-gradient(90deg,#23506c,#367a9b);background-repeat:no-repeat;background-position:center;background-size:100% 3px;cursor:pointer')
p.write_text(s,encoding='utf-8')
