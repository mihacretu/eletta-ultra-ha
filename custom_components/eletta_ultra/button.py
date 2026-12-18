"""Owner-only EU power control with confirmed state transitions."""
from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import secrets
import string
import time

from homeassistant.components import persistent_notification
from homeassistant.components.button import ButtonEntity
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store

from . import cloud
from .brew_pilot import _pilot_model
from .const import DOMAIN, CONF_POOL, GIGYA_POOL_EU, CONF_CLOUD_TELEMETRY, CONF_JWT
from .entity import DaedalusEntity
from .warmup import (WarmupClient, fetch_owned_device, _subscribe, _next_publication,
                     _read_status, _reported, _status_version)

MODES = {"on": ("Standby", "Idle"), "off": ("Idle", "Standby")}


CODES = {"on": 2, "off": 1}


def controller(hass, entry):
    if entry.data.get(CONF_POOL) != GIGYA_POOL_EU or not entry.data.get(CONF_CLOUD_TELEMETRY):
        return None
    coordinator = hass.data[DOMAIN][entry.entry_id]
    if not hasattr(coordinator, "eletta_power"):
        coordinator.eletta_power = Power(coordinator)
    return coordinator.eletta_power


def require(ok, message):
    if not ok:
        raise HomeAssistantError(message)


async def async_setup_entry(hass, entry, async_add_entities):
    ctrl = controller(hass, entry)
    if ctrl:
        async_add_entities([PowerButton(ctrl, mode) for mode in MODES])


class PowerButton(DaedalusEntity, ButtonEntity):
    def __init__(self, ctrl, mode):
        super().__init__(ctrl.c, key="direct_power_" + mode)
        self.ctrl, self.mode = ctrl, mode
        self._attr_name = "Turn on" if mode == "on" else "Turn off"
        self._attr_icon = "mdi:power"

    async def async_press(self):
        await self.ctrl.run(self.mode)


class Power:
    def __init__(self, coordinator):
        self.c = coordinator
        self.lock = asyncio.Lock()
        self.store = Store(coordinator.hass, 1, DOMAIN + ".power." + coordinator.entry.entry_id)

    def notify(self, message):
        persistent_notification.async_create(self.c.hass, message, title="Eletta Ultra",
            notification_id="eletta_" + self.c.entry.entry_id)

    async def run(self, mode):
        require(not self.lock.locked(), "Another power request is in progress.")
        async with self.lock:
            self.stage = "session"
            ws = None
            try:
                async with asyncio.timeout(175):
                    session = self.c._api.http_session
                    jwt = self.c.entry.data[CONF_JWT]
                    self.stage = "EU device directory"
                    device = await fetch_owned_device(session, serial=self.c.serial_number, jwt=jwt)
                    require(_pilot_model(device.get("machineModel")), "Power control requires an ECAM47080.")
                    require(cloud._directory_presence(device) in (None, "ONLINE"), "Machine offline or presence unknown.")
                    thing = device["machineName"]
                    client = WarmupClient(session, thing_name=thing, jwt=jwt)
                    self.stage = "firmware check"
                    caps = _reported((await client.fetch(shadows=("MachineCapabilities",))).get("MachineCapabilities", {}))
                    fw = [caps.get(k) for k in ("FWWiFiVersion", "DLAWSAgentVersion")]
                    require(all(isinstance(v, str) and v for v in fw), "Could not verify firmware information.")
                    identity = hashlib.sha256(json.dumps([thing,fw]).encode()).hexdigest()
                    self.stage = "local storage"
                    saved = await self.store.async_load() or {}
                    if saved.get("identity") != identity:
                        saved = {"identity":identity}
                    require(time.time() - saved.get("last", 0) > 60, "Wait at least 60 seconds between power requests.")
                    self.stage = "MQTT connection"
                    ws, _ = await client._connect(connect_budget=10)
                    await self.exchange(ws, thing, mode, saved)
            except HomeAssistantError:
                raise
            except Exception as error:
                raise HomeAssistantError(f"Power request failed during {self.stage} ({type(error).__name__}). Check the machine before retrying.") from None
            finally:
                if ws is not None:
                    with contextlib.suppress(Exception):
                        await ws.close()

    async def exchange(self, ws, thing, mode, saved):
        reader = cloud.MqttStreamReader(protocol_version=5)
        request, reply = thing+"/commands/request", thing+"/commands/response"
        topics = [cloud.shadow_accepted_topic(thing,"MachineStatus"),
                  cloud.shadow_rejected_topic(thing,"MachineStatus"),reply]
        self.stage = "status and response subscription"
        await _subscribe(ws, reader, topics)
        start, end = MODES[mode]
        self.stage = "initial state check"
        initial = await _read_status(ws, reader, thing, packet_id=2)
        version = _status_version(initial)
        require(version and _reported(initial).get("Status")==start, "Required starting state is " + start)
        if saved.get("pending"):
            require(version > saved.get("version", version) and saved.get("start") != start,
                    "Previous result uncertain. Check the machine and change its state in My Coffee Lounge before retrying.")
        rid = "".join(secrets.choice(string.ascii_letters+string.digits) for _ in range(5))
        body = dict(AppId="MCL", Message="MachineUI", TurnOnOff=CODES[mode], RequestId=rid)
        packet = cloud.mqtt_publish_packet(request, json.dumps(body),
                                           protocol_version=5, packet_id=3, expiry_seconds=5)
        saved.update(pending=True, last=time.time(), version=version, start=start)
        await self.store.async_save(saved)
        self.stage = "command delivery"
        await ws.send_bytes(packet)
        self.stage = "acknowledgement"
        async with asyncio.timeout(15):
            while True:
                topic, response = await _next_publication(ws, reader)
                if topic == reply and response.get("RequestId")==rid and response.get("Message")=="MachineUIResponse":
                    require(response.get("Response")=="OK", "The machine did not accept the request.")
                    break
        self.stage = "final state verification"
        for pid in range(4,24):
            await asyncio.sleep(4)
            current = await _read_status(ws, reader, thing, packet_id=pid)
            if (_status_version(current) or 0)>version and _reported(current).get("Status")==end:
                saved["pending"] = False
                await self.store.async_save(saved)
                self.notify(f"Power request confirmed. Machine state is {end}.")
                await self.c.async_request_refresh()
                return
        raise HomeAssistantError("Final state unconfirmed. Check the machine before retrying.")
