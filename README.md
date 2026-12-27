# Home Assistant Oncharger EV integration

The integration connects directly to your Oncharger over the local network.

Enter the charger's IP address and the credentials from its `System` tab.

Tested with:
* [32A one-phase Wi-Fi charger](https://oncharger.com.ua/ua/p1422951216-oncharger-gbt-32a.html)
* [32A three-phase Wi-Fi charger](https://oncharger.com.ua/ua/p1044770084-zaryadnaya-stantsiya-dlya.html)

## Boost

**This integration does not support Boost.** Keep Boost disabled in the
charger's web dashboard.

This fork is designed for setups where Home Assistant monitors household load
and a separate charging controller (a third-party component) uses those readings
to adjust **Maximum current**. Enabling Boost would let two controllers change
the same setting.

If you don't have both load monitoring and a separate controller, consider
sticking with the [original Oncharger integration](https://github.com/krasnoukhov/homeassistant-oncharger),
which includes Boost switch.

## Installation

1. [![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=BR0kEN-&repository=homeassistant-oncharger&category=Integration)
2. Search for "Oncharger" on HACS tab in Home Assistant
4. Click on three dots and use the "Download" option
5. Follow the steps
6. Restart Home Assistant
