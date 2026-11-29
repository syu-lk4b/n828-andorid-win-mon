from pathlib import Path
p=Path('outputs/phone-panel/index.html');s=p.read_text(encoding='utf-8')
for k in ('cpu','gpu','ram'):s=s.replace('<canvas id="'+k+'Chart"></canvas>','<div class="spark" id="'+k+'Chart"></div>')
a=s.index('function graph(');b=s.index('function poll()',a)
s=s[:a]+'''function graph(key,value){el(key).textContent=val(value);el(key+'Bar').style.width=(value||0)+'%';hist[key].push(value);if(hist[key].length>60)hist[key].shift();var c=el(key+'Chart');while(c.firstChild)c.removeChild(c.firstChild);for(var i=0;i<hist[key].length;i++){var v=hist[key][i];if(v===null)continue;var bar=document.createElement('i');bar.style.left=(i*100/60)+'%';bar.style.height=Math.max(2,v)+'%';c.appendChild(bar)}}
''' + s[b:]
css='''.spark{position:relative;height:32px;margin-top:8px;overflow:hidden}.spark i{display:block;position:absolute;bottom:0;width:1.3%;background:#c4f36c;border-radius:2px}@media(min-width:621px) and (max-height:600px){header{padding:6px 14px}header h1{font-size:14px}nav button{min-height:32px;padding:5px 12px}main{padding:8px 14px}.title{margin-bottom:8px}.title h2{font-size:20px;margin-bottom:2px}.title small{font-size:10px}.card{padding:10px}.cards .label{font-size:11px;letter-spacing:0}.cards .value{font-size:36px;margin:4px 0;line-height:1.1}.cards small{display:block;font-size:10px;min-height:24px}.cards .bar{height:3px;margin:5px 0}.spark{height:18px;margin-top:4px}.details{margin-top:6px}.details .card{padding:8px}.details small{font-size:11px}.details strong{font-size:18px;margin-top:4px}.lights label{font-size:11px;margin:4px 0}.lights select{min-height:30px;padding:4px;font-size:12px}.lights input[type=color]{height:28px;min-height:28px}.lights input[type=range]{height:22px}.modes button{min-height:34px;padding:5px}.lights .row button{min-height:32px;padding:4px;font-size:12px}#msg{font-size:11px;min-height:20px;margin-top:4px}.notice{font-size:11px;padding:7px;margin-top:8px}footer{font-size:9px;margin-top:6px;line-height:1.5}}
'''
s=s.replace('</style>',css+'</style>')
p.write_text(s,encoding='utf-8')
Path('work/final-ui.js').write_text(s.split('<script>')[1].split('</script>')[0],encoding='utf-8')
