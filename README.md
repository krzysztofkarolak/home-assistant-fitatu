# Fitatu for Home Assistant

<img src="custom_components/fitatu/brand/icon.png" alt="Fitatu" width="80">

[![GitHub Release][releases-shield]][releases]
[![License][license-shield]](LICENSE)
[![hacs][hacsbadge]][hacs]
[![Validate][validate-shield]][validate]

Unofficial Home Assistant integration for [Fitatu](https://www.fitatu.com), the calorie counter. It shows today's calories and your last meal, based on [fitatu-api](https://github.com/Jezue/fitatu_library).

> [!WARNING]
> This project is not affiliated with or endorsed by Fitatu. It uses an unofficial API that may stop working at any time. Use at your own risk.

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=krzysztofkarolak&repository=home-assistant-fitatu&category=integration)
[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fitatu)

## Entities

| Entity | Description |
| -- | -- |
| `sensor.fitatu_calories_consumed` | Calories eaten today |
| `sensor.fitatu_calories_remaining` | Calories left for today. Attributes: `target`, `burned` |
| `sensor.fitatu_last_meal` | Last meal with food in it. Attributes: `time`, `energy`, `items` |

Data is refreshed every 15 minutes. The last meal is picked by the meal time set in Fitatu.

## Installation

### HACS

1. Open HACS, add `https://github.com/krzysztofkarolak/home-assistant-fitatu` as a custom repository (type **Integration**)
2. Download **Fitatu**
3. Restart Home Assistant
4. [Add the integration](https://my.home-assistant.io/redirect/config_flow_start/?domain=fitatu): Settings → Devices & services → **Fitatu**

### Manual

1. Copy `custom_components/fitatu` into `<config>/custom_components/fitatu`
2. Restart Home Assistant
3. Add **Fitatu** from Settings > Devices & services

### Options

| Option | Description |
| -- | -- |
| Count only items marked as eaten | Off by default. Planned items are ignored |
| Add calories burned in workouts to the daily limit | Off by default. Turn it on if Fitatu adds workouts to your limit |

***

[hacs]: https://github.com/hacs/integration
[hacsbadge]: https://img.shields.io/badge/HACS-Custom-41BDF5.svg?style=for-the-badge

[validate]: https://github.com/krzysztofkarolak/home-assistant-fitatu/actions/workflows/validate.yml
[validate-shield]: https://github.com/krzysztofkarolak/home-assistant-fitatu/actions/workflows/validate.yml/badge.svg

[releases]: https://github.com/krzysztofkarolak/home-assistant-fitatu/releases
[releases-shield]: https://img.shields.io/github/release/krzysztofkarolak/home-assistant-fitatu.svg?style=for-the-badge

[license-shield]: https://img.shields.io/github/license/krzysztofkarolak/home-assistant-fitatu.svg?style=for-the-badge
