from pathlib import Path
p=Path('outputs/phone-panel/index.html');s=p.read_text(encoding='utf-8')
s=s.replace("function page(n){el('monitor')", "function page(n){location.hash=n===1?'lighting':'monitor';el('monitor')")
s=s.replace("}}poll();", "}}if(location.hash==='#lighting')page(1);poll();")
p.write_text(s,encoding='utf-8')
Path('work/lighting-redesign.js').write_text(s.split('<script>')[1].split('</script>')[0],encoding='utf-8')
