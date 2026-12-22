"""Entity representing a Sky Device."""
import os

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo

from .const import CONST_STATEFILE, DOMAIN
from .utils import async_get_device_info


class SkyQEntity:
    """Representation of a SkyQ Device."""

    def __init__(self, hass, remote, config):
        """Initialise the SkyQEntity."""
        self._hass = hass
        self._remote = remote
        self._config = config
        self._unique_id = config.unique_id
        self._statefile = os.path.join(hass.config.config_dir, CONST_STATEFILE)

    @property
    def skyq_device_info(self) -> DeviceInfo | None:
        """Entity device information."""
        device_info = None
        if self._config.device_info:
            device_info = DeviceInfo(
                identifiers={(DOMAIN, self._config.device_info.serialNumber)},
                name=self._config.name,
                manufacturer=self._config.device_info.manufacturer,
                model=(
                    f"{self._config.device_info.hardwareModel} "
                    f"({self._config.device_info.hardwareName})"
                ),
                hw_version=f"{self._config.device_info.versionNumber}",
                sw_version=f"{self._config.device_info.modelNumber}",
                configuration_url=f"http://{self._config.host}:9006/as/system/information",
            )
            if self._config.gateway_device_info:
                gateway_identifier = (
                    DOMAIN,
                    self._config.gateway_device_info.serialNumber,
                )
                if gateway_identifier not in device_info["identifiers"]:
                    self._set_via_device(device_info, gateway_identifier)
        return device_info

    def _set_via_device(self, device_info, gateway_identifier):
        """Link to a registered gateway without using deprecated registry APIs."""
        registry = dr.async_get(self._hass)
        gateways = [
            device
            for device in registry.async_get_devices(identifiers={gateway_identifier})
            if (entry := self._hass.config_entries.async_get_entry(device.config_entry_id))
            and entry.domain == DOMAIN
        ]
        # The main box has its own config entry. Do not guess if it is missing
        # or if more than one SkyQ config entry registers the same identifier.
        if len(gateways) == 1:
            device_info["via_device_id"] = gateways[0].id

    async def _async_get_device_info(self, hass):
        """Query the device for device info."""
        (
            self._config.device_info,
            self._config.gateway_device_info,
            self._unique_id,
        ) = await async_get_device_info(hass, self._remote, self._unique_id)
