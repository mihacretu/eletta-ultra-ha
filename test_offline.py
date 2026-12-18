import ast,asyncio,json,secrets,string,time
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock,Mock,patch
from pathlib import Path
for p in Path('.').rglob('*.py'): compile(p.read_text(),str(p),'exec')
for p in Path('.').rglob('*.json'): json.loads(p.read_text())
p=Path('custom_components/eletta_ultra/button.py')
m=ast.parse(p.read_text())
m.body=[n for n in m.body if isinstance(n,(ast.Assign,ast.FunctionDef)) or getattr(n,'name','')=='Power']
exec(compile(m,'button','exec'))
HomeAssistantError=ValueError
cloud=Mock()
cloud.mqtt_publish_packet=lambda t,b,**kw:json.loads(b)
_reported=lambda doc:doc
_status_version=lambda doc:doc['version']
_subscribe=AsyncMock()
async def test(mode,learn,bad=False,rejected=False):
 global _read_status,_next_publication
 start,end=MODES[mode]
 _read_status=AsyncMock(side_effect=[dict(Status='Busy' if bad else start,version=1),dict(Status=end,version=2)])
 ws=NS(send_bytes=AsyncMock())
 code=11 if mode=='on' else 12
 saved={} if learn else {mode:code}
 ctrl=NS(store=NS(async_save=AsyncMock()),notify=Mock(),c=NS(async_request_refresh=AsyncMock()))
 rid='ABCDE'
 async def get(*args):
  nonlocal rid
  if learn and rid:
   rid=None
   return 'x/commands/request',dict(Message="MachineUI",AppId="MCL",RequestId='ABCDE',TurnOnOff=code)
  return 'x/commands/response',dict(Message='MachineUIResponse',RequestId='ABCDE' if learn else ws.send_bytes.call_args.args[0]['RequestId'],Response='ERR' if rejected else 'OK')
 _next_publication=get
 with patch('asyncio.sleep',new=AsyncMock()):
  try:
   await Power.exchange(ctrl,ws,'x',mode,learn,saved)
   assert not bad and not rejected and saved[mode]==code and not saved['pending']
  except ValueError:
   assert bad or rejected
   if rejected and not learn: assert saved['pending']
 assert ws.send_bytes.await_count==(0 if learn or bad else 1)
for mode in MODES:
 for learn in [True,False]:
  for args in [(False,False),(True,False),(False,True)]: asyncio.run(test(mode,learn,*args))
print('12 scenarios OK')
