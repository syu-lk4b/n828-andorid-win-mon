from pathlib import Path
p=Path('outputs/phone-panel/index.html');s=p.read_text(encoding='utf-8').replace("function applyLight(off){if(busy){pendingLight=true;return;}","function applyLight(off){clearTimeout(applyTimer);if(busy){pendingLight=off?'off':'set';return;}")
s=s.replace("if(pendingLight){pendingLight=false;queueApply()}","if(pendingLight){var next=pendingLight;pendingLight=false;applyLight(next==='off')}")
p.write_text(s,encoding='utf-8');Path('work/final-ui.js').write_text(s.split('<script>')[1].split('</script>')[0],encoding='utf-8')
p=Path('outputs/phone-panel/server.py');s=p.read_text(encoding='utf-8').replace("if path=='/api/rgb':return self.send(200,rgb({'action':'rescan'}))", "if path=='/api/rgb':return self.send(200,rgb({'action':'status'}))")
p.write_text(s,encoding='utf-8')
