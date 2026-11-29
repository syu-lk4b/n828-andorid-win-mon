from pathlib import Path
p=Path('outputs/phone-panel/index.html');s=p.read_text(encoding='utf-8');s=s.replace('<input type="color" id="color" value="#ff3030">','<input type="text" id="color" value="#00b4ff" maxlength="7" aria-label="灯光十六进制颜色"><div class="swatches">'+''.join('<button aria-label="'+name+'" style="background:'+color+'" onclick="el(\'color\').value=\''+color+'\'"></button>' for name,color in [('红色','#ff3030'),('青蓝色','#00b4ff'),('紫色','#a070ff'),('绿色','#50ff80'),('暖黄','#ffb030'),('白色','#ffffff')])+'</div>')
s=s.replace('input[type=color]','input#color')
s=s.replace('</style>','.swatches{margin:4px 0;white-space:nowrap}.swatches button{display:inline-block;width:14%;margin-right:2%;height:24px;min-height:24px;border:0;border-radius:6px;padding:0}input#color{width:100%;font:inherit;padding:4px 10px;background:#101714;color:#f0f6ed;border-radius:8px}</style>')
s=s.replace('使用本机 iGC 厂家控制库','颜色、亮度与灯效').replace('常驻控制服务负责持续输出灯效。请保持服务运行，避免与 iGC 同时控制灯光；发送命令后请观察机箱确认。','请保持后台服务运行；切勿与原 iGC 同时控制灯光。')
p.write_text(s,encoding='utf-8')
