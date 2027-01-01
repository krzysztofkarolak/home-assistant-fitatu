from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfEnergy
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import FitatuConfigEntry
from .const import DOMAIN
from .coordinator import FitatuCoordinator, FitatuData


@dataclass(frozen=True, kw_only=True)
class FitatuSensorDescription(SensorEntityDescription):
    value_fn: Callable[[FitatuData], Any]
    attributes_fn: Callable[[FitatuData], dict[str, Any] | None] = lambda data: None


def _last_meal_attributes(data: FitatuData) -> dict[str, Any] | None:
    if data.last_meal is None:
        return None
    return {key: data.last_meal[key] for key in ("time", "energy", "items")}


SENSORS = (
    FitatuSensorDescription(
        key="calories_consumed",
        translation_key="calories_consumed",
        native_unit_of_measurement=UnitOfEnergy.KILO_CALORIE,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=0,
        value_fn=lambda data: data.consumed,
    ),
    FitatuSensorDescription(
        key="calories_remaining",
        translation_key="calories_remaining",
        native_unit_of_measurement=UnitOfEnergy.KILO_CALORIE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.remaining,
        attributes_fn=lambda data: {"target": data.target, "burned": data.burned},
    ),
    FitatuSensorDescription(
        key="last_meal",
        translation_key="last_meal",
        value_fn=lambda data: data.last_meal["name"] if data.last_meal else None,
        attributes_fn=_last_meal_attributes,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FitatuConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities(
        FitatuSensor(entry.runtime_data, description) for description in SENSORS
    )


class FitatuSensor(CoordinatorEntity[FitatuCoordinator], SensorEntity):
    entity_description: FitatuSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self, coordinator: FitatuCoordinator, description: FitatuSensorDescription
    ) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self.entity_description = description
        self._attr_unique_id = f"{entry.unique_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id)},
            name="Fitatu",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        return self.entity_description.attributes_fn(self.coordinator.data)
