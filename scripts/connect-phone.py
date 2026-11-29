from pathlib import Path
import json,os,sys
root=Path(__file__).resolve().parent.parent
config=json.loads((root/'.local/config.json').read_text(encoding='utf-8-sig'))
os.environ['PANEL_ADB']=config['AdbPath']
sys.path.insert(0,str(root/'app'))
from server import connect_phone
state=json.loads((root/'.local/state/connection.json').read_text(encoding='utf-8-sig'))
print(connect_phone(state['url']))
