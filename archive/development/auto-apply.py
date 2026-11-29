from pathlib import Path
p=Path('outputs/phone-panel/index.html');s=p.read_text(encoding='utf-8')
s=s.replace("busy=false;", "busy=false,pendingLight=false,applyTimer=null;",1)
s=s.replace("b.className='active'};el('modes').appendChild(b)","b.className='active';queueApply()};el('modes').appendChild(b)")
s=s.replace("function applyLight(off){if(busy)return;", "function queueApply(){clearTimeout(applyTimer);applyTimer=setTimeout(function(){applyLight(false)},350)}\nfunction pickColor(hex){el('color').value=hex;if(mode==='Rainbow'||mode==='ColorCycle'){mode='Static';var bs=el('modes').children;for(var j=0;j<bs.length;j++)bs[j].className=j===0?'active':''}queueApply()}\nfunction applyLight(off){if(busy){pendingLight=true;return;}")
s=s.replace("busy=false;el('apply').disabled=false})", "busy=false;el('apply').disabled=false;if(pendingLight){pendingLight=false;queueApply()}})")
import re
s=re.sub(r'onclick="el\(\'color\'\).value=\'(#[a-f0-9]+)\'"',r'onclick="pickColor(\'\1\')"',s)
# Avoid literal escaping in HTML attributes.
s=s.replace("pickColor(\\'", "pickColor('").replace("\\')\"", "')\"")
s=s.replace('maxlength="7" aria-label=', 'maxlength="7" onchange="queueApply()" aria-label=')
s=s.replace("+'%'\"", "+'%';queueApply()\"")
s=s.replace("+' / 5'\"", "+' / 5';queueApply()\"")
s=s.replace('颜色、亮度与灯效','点选即生效 · 拖动自动调整')
s=s.replace('</style>','.title{position:relative;min-height:40px}.title>div{display:inline-block}.title>button{position:absolute;right:0;top:0}.title>.status{float:right}@media(min-width:621px) and (max-height:600px){.title>button{min-height:30px;padding:4px 10px;font-size:12px}.title{min-height:32px}.lights .card{padding:8px}.lights label{margin:2px 0}.lights input[type=range]{height:18px}.lights input#color{height:24px;min-height:24px}.lights .row button{min-height:28px}.lights #msg{min-height:0;font-size:10px}#lighting footer{display:none}}</style>')
p.write_text(s,encoding='utf-8');Path('work/final-ui.js').write_text(s.split('<script>')[1].split('</script>')[0],encoding='utf-8')
