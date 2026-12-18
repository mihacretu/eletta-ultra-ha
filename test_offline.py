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
async def test(mode,case):
    global _read_status,_next_publication
    start,end=MODES[mode]
    first={'busy':'Busy','wrong':end,'missing':None,'init':'Initialization'}.get(case,start)
    _read_status=AsyncMock(side_effect=[dict(Status=first,version=1)]+
                           [dict(Status=end,version=1 if case=='stale' else 2)]*20)
    ws=NS(send_bytes=AsyncMock())
    saved={'pending':True,'version':1,'start':start} if case=='pending' else {}
    ctrl=NS(store=NS(async_save=AsyncMock()),notify=Mock(),c=NS(async_request_refresh=AsyncMock()))
    async def get(*args):
        if case=='timeout': raise TimeoutError
        body=ws.send_bytes.call_args.args[0]
        assert body['TurnOnOff']==(2 if mode=='on' else 1)
        assert body['Message']=='MachineUI' and body['AppId']=='MCL'
        return 'x/commands/response',dict(Message='MachineUIResponse',RequestId=body['RequestId'],Response='ERR' if case=='reject' else 'OK')
    _next_publication=get
    blocked=case in ('busy','wrong','missing','init','pending')
    with patch('asyncio.sleep',new=AsyncMock()):
        try:
            await Power.exchange(ctrl,ws,'x',mode,saved)
            assert case=='ok' and not saved['pending']
        except (ValueError,TimeoutError):
            assert case!='ok'
            if not blocked: assert saved['pending']
    assert ws.send_bytes.await_count==int(not blocked)
    assert 'x/commands/request' not in _subscribe.call_args.args[2]
for mode in MODES:
    for case in ('ok','busy','wrong','missing','init','pending','reject','stale','timeout'):
        asyncio.run(test(mode,case))
print('18 power scenarios OK')
