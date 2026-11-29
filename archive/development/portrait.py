from pathlib import Path
p=Path('outputs/phone-panel/index.html');s=p.read_text(encoding='utf-8')
Path('work/before-portrait.html').write_text(s,encoding='utf-8')
css='''
/* Portrait layout: broad touch targets and vertically ordered telemetry. */
@media(max-width:620px){
body{font-size:14px}header{padding:9px 10px;display:block;min-height:58px}header h1{display:block;font-size:10px;letter-spacing:3px;margin:0 0 7px;color:#648da9}header nav{float:none;display:block;text-align:left;white-space:nowrap}header nav button{min-height:38px;padding:7px 12px;font-size:13px;margin-right:4px}header nav button:last-child{float:right;margin-right:0;min-width:38px}main{padding:12px 10px 18px}
#monitor .title{min-height:26px;margin-bottom:8px}#monitor h2{font-size:17px;letter-spacing:1px}#monitor .status{font-size:10px;padding:4px 6px}
#monitor .cards>.card{display:block;position:relative;width:100%;height:110px;margin:0 0 8px;padding:11px 12px;text-align:left}#monitor .sensor-head{font-size:10px;letter-spacing:1px;margin-right:105px}#monitor .sensor-head b{font-size:14px}#monitor .sensor-head span{display:inline;float:none;margin-left:9px;font-size:7px;letter-spacing:1px}
#monitor .gauge{position:absolute;right:10px;top:9px;width:90px;height:90px;margin:0;border-radius:50%}#monitor .gauge>i{left:43px;top:2px;-webkit-transform-origin:1px 42px;transform-origin:1px 42px}#monitor .gauge-core{top:26px}#monitor .value{font-size:30px;letter-spacing:-1px}#monitor .value em{font-size:10px}#monitor .gauge-caption{font-size:8px;margin-top:5px}#monitor .hardware{font-size:10px;letter-spacing:.5px;margin-top:12px;margin-right:100px;white-space:nowrap}#monitor .sensor small{font-size:9px;min-height:12px;margin:3px 100px 0 0;line-height:1.3}#monitor .bar{height:2px;margin:7px 104px 0 0}#monitor .spark{height:12px;margin:3px 104px 0 0}
#monitor .details{margin-top:0}#monitor .details>.card{width:49%;margin:0 2% 7px 0;padding:9px;height:62px}#monitor .details>.card:nth-child(2n){margin-right:0}#monitor .details small{font-size:10px}#monitor .details strong{font-size:18px;margin-top:7px}#monitor .detail-code{font-size:6px;top:11px;right:6px}#monitor footer{font-size:9px;margin-top:3px;padding-top:7px}#monitor footer #sample{display:block;margin-top:3px}
#lighting .title{min-height:40px;margin-bottom:10px}#lighting h2{font-size:18px}#lighting .title small{font-size:10px}#lighting .title>button{min-height:36px;padding:6px 9px;font-size:11px}
#lighting .lights>.card,#lighting .lights>.card+.card{display:block;width:100%;margin:0 0 12px;padding:13px}#lighting .label{font-size:12px}#lighting .label span{font-size:8px}#lighting .light-preview{padding:10px;font-size:11px;margin:10px 0 7px}#lighting .light-preview strong{font-size:12px}#lighting .modes>button{height:53px;min-height:53px;padding:9px 2px 6px}#lighting .modes b{font-size:14px}#lighting .modes em{font-size:7px;margin-top:5px}#lighting .modes .mode-index{font-size:7px}#lighting .notice{font-size:10px;padding:8px;margin-top:8px;line-height:1.5}
#lighting label{font-size:12px;margin:12px 0 6px}#lighting label output{font-size:12px}#lighting select{font-size:13px;min-height:40px;padding:7px 8px}#lighting input#color{font-size:15px;height:40px;min-height:40px;padding:8px 10px}#lighting .swatches{margin:9px 0}#lighting .swatches button{height:38px;min-height:38px}#lighting .slider-wrap,#lighting .slider-wrap input[type=range]{height:38px}#lighting .slider-rail{top:18px;height:3px}#lighting input[type=range]::-webkit-slider-thumb{width:22px;height:22px;margin-top:-9px;border-width:2px;border-radius:4px}#lighting .row{margin-top:12px}#lighting .row button{min-height:44px;font-size:13px;padding:9px 4px}#lighting #msg{font-size:11px;margin-top:9px;line-height:1.5}#lighting footer{font-size:10px;line-height:1.6;margin-top:0}
}
@media(max-width:340px){#monitor .hardware{font-size:9px;letter-spacing:0}#monitor .sensor-head span{display:none}#monitor .details strong{font-size:16px}#monitor .detail-code{display:none}header nav button{padding:7px 9px}}
'''
s=s.replace('</style>',css+'</style>')
s=s.replace("location.hash=n===1?'lighting':'monitor';", "location.hash=n===1?'view-lighting':'view-monitor';window.scrollTo(0,0);")
start=s.index('var touchX=null;')
end=s.index("var gaugeKeys=",start)
s=s[:start]+'''var touchX=null,touchY=null;document.addEventListener('touchstart',function(e){touchX=null;touchY=null;var node=e.target;while(node&&node!==document){if(/INPUT|BUTTON|SELECT|LABEL/.test(node.tagName))return;node=node.parentNode}touchX=e.touches[0].clientX;touchY=e.touches[0].clientY},false);document.addEventListener('touchend',function(e){if(touchX===null)return;var dx=e.changedTouches[0].clientX-touchX,dy=e.changedTouches[0].clientY-touchY;touchX=null;touchY=null;if(Math.abs(dx)>90&&Math.abs(dx)>Math.abs(dy)*1.5)page(dx<0?1:0)},false);'''+s[end:]
s=s.replace("if(location.hash==='#lighting')page(1);", "if(location.hash==='#lighting'||location.hash==='#view-lighting')page(1);")
p.write_text(s,encoding='utf-8')
Path('work/portrait.js').write_text(s.split('<script>')[1].split('</script>')[0],encoding='utf-8')
print('Portrait layout updated')
