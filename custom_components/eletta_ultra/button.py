"""Eletta Ultra EU. Learn only verified, owner-scoped MachineUI transitions."""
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


def candidate(body):
    if set(body) != {"AppId", "Message", "RequestId", "TurnOnOff"}:
        return False
    return (body["AppId"] == "MCL" and body["Message"] == "MachineUI"
            and isinstance(body["RequestId"], str) and 0 < len(body["RequestId"]) <= 64
            and type(body["TurnOnOff"]) is int and 0 <= body["TurnOnOff"] <= 255)


def require(ok, message):
    if not ok:
        raise HomeAssistantError(message)


async def async_setup_entry(hass, entry, async_add_entities):
    if entry.data.get(CONF_POOL) != GIGYA_POOL_EU or not entry.data.get(CONF_CLOUD_TELEMETRY):
        return
    controller = Power(hass.data[DOMAIN][entry.entry_id])
    async_add_entities([PowerButton(controller, mode, learn)
                        for mode in MODES for learn in (True, False)])


class PowerButton(DaedalusEntity, ButtonEntity):
    def __init__(self, ctrl, mode, learn):
        super().__init__(ctrl.c, key=("learn_" if learn else "power_") + mode)
        self.ctrl, self.mode, self.learn = ctrl, mode, learn
        self._attr_name = ("Învață " if learn else "") + ("Pornire" if mode == "on" else "Oprire")
        self._attr_icon = "mdi:school" if learn else "mdi:power"
        self._attr_entity_registry_enabled_default = learn

    async def async_press(self):
        require(not self.ctrl.lock.locked(), "O verificare este deja în curs.")
        if self.learn:
            self.hass.async_create_task(self.ctrl.observe(self.mode))
        else:
            await self.ctrl.run(self.mode, False)


class Power:
    def __init__(self, coordinator):
        self.c = coordinator
        self.lock = asyncio.Lock()
        self.store = Store(coordinator.hass, 1, DOMAIN + ".power." + coordinator.entry.entry_id)

    def notify(self, message):
        persistent_notification.async_create(self.c.hass, message, title="Eletta Ultra",
            notification_id="eletta_" + self.c.entry.entry_id)

    async def observe(self, mode):
        try:
            await self.run(mode, True)
        except HomeAssistantError as error:
            self.notify(str(error))

    async def run(self, mode, learn):
        require(not self.lock.locked(), "Verificare în curs.")
        async with self.lock:
            self.stage = "sesiune"
            ws = None
            try:
                async with asyncio.timeout(175):
                    session = self.c._api.http_session
                    jwt = self.c.entry.data[CONF_JWT]
                    self.stage = "director EU"
                    device = await fetch_owned_device(session, serial=self.c.serial_number, jwt=jwt)
                    require(_pilot_model(device.get("machineModel")), "Control disponibil doar pentru ECAM47080.")
                    thing = device["machineName"]
                    client = WarmupClient(session, thing_name=thing, jwt=jwt)
                    self.stage = "capabilități firmware"
                    caps = _reported((await client.fetch(shadows=("MachineCapabilities",))).get("MachineCapabilities", {}))
                    fw = [caps.get(k) for k in ("FWWiFiVersion", "DLAWSAgentVersion")]
                    require(all(isinstance(v, str) and v for v in fw), "Firmware neconfirmat.")
                    identity = hashlib.sha256(json.dumps([thing,fw]).encode()).hexdigest()
                    self.stage = "citire memorie locală"
                    saved = await self.store.async_load() or {}
                    if saved.get("identity") != identity:
                        saved = {"identity":identity}
                    if not learn:
                        require(type(saved.get(mode)) is int, "Învață mai întâi comanda pentru acest firmware.")
                        require(not saved.get("pending"), "Rezultat anterior incert. Verifică aparatul și repetă învățarea.")
                        require(time.time() - saved.get("last",0) > 60, "Așteaptă un minut între comenzi.")
                    self.stage = "conexiune MQTT"
                    ws, _ = await client._connect(connect_budget=10)
                    await self.exchange(ws, thing, mode, learn, saved)
            except HomeAssistantError:
                raise
            except Exception as error:
                raise HomeAssistantError(f"Etapa: {self.stage}. Eroare: {type(error).__name__}. Nu repeta automat.") from None
            finally:
                if ws is not None:
                    with contextlib.suppress(Exception):
                        await ws.close()

    async def exchange(self, ws, thing, mode, learn, saved):
        reader = cloud.MqttStreamReader(protocol_version=5)
        request, reply = thing+"/commands/request", thing+"/commands/response"
        topics = [cloud.shadow_accepted_topic(thing,"MachineStatus"),
                  cloud.shadow_rejected_topic(thing,"MachineStatus"),reply]
        self.stage = "abonare stare și răspuns"
        await _subscribe(ws, reader, topics)
        if learn:
            self.stage = "abonare la comenzile aplicației"
            await _subscribe(ws, reader, [request])
        start, end = MODES[mode]
        self.stage = "citire stare inițială"
        initial = await _read_status(ws, reader, thing, packet_id=2)
        version = _status_version(initial)
        require(version and _reported(initial).get("Status")==start, "Starea inițială necesară este " + start)
        if learn:
            self.notify("Acum ai 40 s. Folosește My Coffee Lounge pe date mobile pentru " +
                        ("pornire." if mode=="on" else "oprire."))
            self.stage = "observare comandă"
            async with asyncio.timeout(40):
                while True:
                    topic, body = await _next_publication(ws, reader)
                    if topic == request and candidate(body):
                        code, rid = body["TurnOnOff"], body["RequestId"]
                        break
            require(code != saved.get("off" if mode=="on" else "on"), "Cod ambiguu. Control blocat.")
        else:
            code = saved[mode]
            rid = "".join(secrets.choice(string.ascii_letters+string.digits) for _ in range(5))
            body = dict(AppId="MCL", Message="MachineUI", TurnOnOff=code, RequestId=rid)
            require(candidate(body), "Cod invalid.")
            saved.update(pending=True, last=time.time())
            await self.store.async_save(saved)
            self.stage = "trimitere comandă"
            await ws.send_bytes(cloud.mqtt_publish_packet(request, json.dumps(body),
                                protocol_version=5,packet_id=3,expiry_seconds=5))
        self.stage = "confirmare răspuns"
        async with asyncio.timeout(15):
            while True:
                topic, response = await _next_publication(ws, reader)
                if topic == reply and response.get("RequestId")==rid and response.get("Message")=="MachineUIResponse":
                    require(response.get("Response")=="OK", "Comanda nu a fost confirmată.")
                    break
        self.stage = "verificare stare finală"
        for pid in range(4,24):
            await asyncio.sleep(4)
            current = await _read_status(ws, reader, thing, packet_id=pid)
            if (_status_version(current) or 0)>version and _reported(current).get("Status")==end:
                saved[mode] = code
                saved["pending"] = False
                await self.store.async_save(saved)
                self.notify(("Comandă învățată. " if learn else "Comandă confirmată. ")+"Stare raportată: "+end)
                await self.c.async_request_refresh()
                return
        raise HomeAssistantError("Starea finală nu a fost confirmată. Verifică aparatul.")
