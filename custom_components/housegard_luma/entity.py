"""Shared push entity and discovery support."""

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from .const import DOMAIN


@callback
def async_setup_subdevices(
    hass, entry, async_add_entities, factory, *, device_types=(0x02, 0x17, 0x12)
):
    gateway = entry.runtime_data
    # Keep objects by their existing unique IDs so type changes neither duplicate
    # shared entities nor lose entity-registry customizations/history.
    added = {}
    discovered_types = {}

    @callback
    def discover():
        entities = []
        for index, device in gateway.registry.devices.items():
            if discovered_types.get(index) == device.device_type:
                continue
            discovered_types[index] = device.device_type
            existing = added.setdefault(index, {})
            for entity in existing.values():
                entity._discovery_active = False
            if device.device_type not in device_types:
                continue
            for candidate in factory(gateway, index):
                unique_id = candidate._attr_unique_id
                if unique_id not in existing:
                    existing[unique_id] = candidate
                    entities.append(candidate)
                existing[unique_id]._discovery_active = True
        if entities:
            async_add_entities(entities)

    entry.async_on_unload(async_dispatcher_connect(hass, gateway.signal, discover))
    discover()


class LumaEntity(Entity):
    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, gateway, index, key):
        self.gateway = gateway
        self.index = index
        self._discovery_active = True
        identifier = gateway.registry.identifier(index)
        self._attr_unique_id = f"{identifier}_{key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, identifier)})

    @property
    def device(self):
        return self.gateway.registry.devices[self.index]

    @property
    def available(self):
        return self.gateway.available and self._discovery_active

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, self.gateway.signal, self._handle_update
            )
        )

    @callback
    def _handle_update(self):
        self.async_write_ha_state()
