# Home Assistant OnCharger EV integration

The integration connects directly to your OnCharger over the local network.

Enter the charger's IP address and the credentials from its `System` tab.

Tested with:
* [32A one-phase Wi-Fi charger](https://oncharger.com.ua/ua/p1422951216-oncharger-gbt-32a.html)
* [32A three-phase Wi-Fi charger](https://oncharger.com.ua/ua/p1044770084-zaryadnaya-stantsiya-dlya.html)

## Dashboard card: EV Garage

[EV Garage](https://github.com/BR0kEN-/ha-ev-garage) works on top of this integration and
puts the charger on your dashboard:

[![The EV Garage card while charging, waiting for the scheduled start, and with a hot charger](https://raw.githubusercontent.com/BR0kEN-/ha-ev-garage/main/docs/images/overview.webp)](https://github.com/BR0kEN-/ha-ev-garage)

* See the charge live and how much of the battery is filled.
* Plug the car in and let it start at night.
* Look back at every session, with totals for each month.
* Keep several cars, each with its own photo and history.

[Install EV Garage](https://github.com/BR0kEN-/ha-ev-garage#installation)

## How this fork differs from the original

| Feature | [Original v1.6.5](https://github.com/krasnoukhov/homeassistant-oncharger/tree/a245749) | This fork |
| --- | --- | --- |
| Minimum Home Assistant version (HACS) | 2023.10.0 | 2026.10.0 |
| Monitoring and control | Local network or OnCharger cloud | Local network only |
| Automatic current adjustment | Built-in Boost adjusts current based on phase load | Use a separate controller to set **Maximum current**. Keep [Boost](#boost) disabled. |
| Charger settings | Maximum charging current | Maximum current, Dynamic Load, Eco mode, and minimum and maximum voltage limits |
| Safety checks | No switches in Home Assistant | Six switches for RCD, grounding, power contactor, station and battery temperatures, and EV connector checks |
| Safety errors | No counters in Home Assistant | Four diagnostic counters for RCD, grounding, stuck power contactor, and voltage errors |
| Charger firmware | Shows the installed version | Shows the installed version and optionally [checks for updates](#firmware-checks) via the cloud |

Both integrations support the same charging measurements and lock controls.
The fork exposes additional settings and counters when the charger reports them.

Each error counter shows how many times the fault occurred. For alerts, trigger
an automation when the count increases.

## Firmware checks

Open the `OnCharger` integration in **Settings → Devices & services** and choose
**Configure**. Enter the charger’s **Service** password to enable firmware checks.
Leave the field empty and submit to disable checks. Local controls work either way.

Home Assistant sends the charger ID, installed version and Service password to
`my.oncharger.com` at startup and every six hours. Use `homeassistant.update_entity`
to check again manually. The entity's `reported_version` attribute shows the
version returned by the service. Home Assistant flags an update only when the
service reports `status: true` and a newer version. Use the charger dashboard to
install firmware.

## Boost

**This integration does not support Boost.** Keep Boost disabled in the
charger's web dashboard.

This fork is designed for setups where Home Assistant monitors household load
and a separate charging controller (a third-party component) uses those readings
to adjust **Maximum current**. Enabling Boost would let two controllers change
the same setting.

If you don't have both load monitoring and a separate controller, consider
sticking with the [original OnCharger integration](https://github.com/krasnoukhov/homeassistant-oncharger),
which includes a Boost switch.

## Installation

1. [![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=BR0kEN-&repository=homeassistant-oncharger&category=Integration)
2. Search for `OnCharger` on HACS tab in Home Assistant
4. Click on three dots and use the "Download" option
5. Follow the steps
6. Restart Home Assistant
