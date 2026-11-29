from pathlib import Path
p=Path('outputs/phone-panel/index.html');s=p.read_text(encoding='utf-8')
s=s.replace("setTheme(savedTheme!=='dark');poll();", "if(/[?&]theme=light(?:&|$)/.test(location.search))savedTheme='light';setTheme(savedTheme!=='dark');poll();")
s=s.replace('body.day #monitor .gauge{border-color:#c7d9e3;background:#f2f8fc}', 'body.day #monitor .gauge{border-color:#c7d9e3;background:transparent}')
p.write_text(s,encoding='utf-8')
Path('work/portrait.js').write_text(s.split('<script>')[1].split('</script>')[0],encoding='utf-8')
