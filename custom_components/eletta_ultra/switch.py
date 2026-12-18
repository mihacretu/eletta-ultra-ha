"""Non-optimistic switch driven by reported cloud status."""
from homeassistant.components.switch import SwitchEntity

from .button import controller
from .entity import DaedalusEntity


async def async_setup_entry(hass, entry, async_add_entities):
    ctrl = controller(hass, entry)
    if ctrl:
        async_add_entities([ElettaPowerSwitch(ctrl)])


class ElettaPowerSwitch(DaedalusEntity, SwitchEntity):
    _attr_name = "Alimentare espressor"
    _attr_icon = "mdi:coffee-maker"

    def __init__(self, ctrl):
        super().__init__(ctrl.c, key="power_switch")
        self.ctrl = ctrl

    @property
    def is_on(self):
        cloud = (self.coordinator.data or {}).get("cloud") or {}
        if cloud.get("status_error"):
            return None
        status = (cloud.get("status_flat") or {}).get("Status")
        return {"Idle": True, "Standby": False, "Busy": True, "Initialization": True}.get(status)

    @property
    def available(self):
        return super().available and self.is_on is not None

    async def async_turn_on(self, **kwargs):
        await self.ctrl.run("on")

    async def async_turn_off(self, **kwargs):
        await self.ctrl.run("off")
