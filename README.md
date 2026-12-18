# Housegard Luma for Home Assistant

![Housegard](custom_components/housegard_luma/brand/logo.svg)

Monitor Housegard Luma smoke and heat alarms through your GW650 gateway.
This community integration uses the official Tuya cloud connection already
configured in Home Assistant.

| Device | What you can see or do |
| --- | --- |
| GW650 gateway | View device counts, refresh the device list and run network or sound tests |
| Smoke and heat alarms | Monitor alarms and tampering, check connectivity and battery, or locate a detector |
| RC350 remote | Check connectivity, battery, signal and last report |
| Luma Siren (beta only) | View Online, Battery, raw RSSI and Last seen. Hardware confirmation is pending. |

**Locate and Sound Test can make alarms sound.** The beta adds no siren
controls and cannot tell you whether a siren is sounding.

## Other brands and models

If you use another brand, look for **Wireless Interlink Gateway** in Tuya. The tested GW650
reports model `WS2GW-R` and product ID `s3x3xmgbeohtvm40`.

| Brand and model | Compatibility |
| --- | --- |
| **LINKD Wireless Interlink Gateway (WS2GW-R)** | Smoke detectors (`0x17`) [partially verified on hardware](https://github.com/bkflatekvaal/ha-housegard-luma-tuya/issues/1#issuecomment-6056376954). Discovery confirmed. Home Assistant shows Smoke and Tamper as clear, Online as connected, and values for Battery, RSSI and Last seen. Alarm transitions and Locate operation remain unverified. CO detectors are unsupported. |
| **Heiman WS2GW-R** | Shares the GW650’s model number in Tuya. Compatibility with Heiman firmware is unverified. |
| **Gardia Smart HUB 868 MHz** | Works with Tuya / Smart Life. Compatibility with this integration is unverified. |

See [compatibility details](docs/technical.md#other-brands--oem-variants)
for the evidence behind each model.

## Install with Marketplace

First, check that your GW650 appears in the official **Tuya** integration.

1. In Home Assistant **2026.11 or newer**, open **Settings → Marketplace**
   as an administrator.
2. Select **Add from link** and connect GitHub if prompted.
3. Paste `https://github.com/bkflatekvaal/ha-housegard-luma-tuya` into
   **GitHub link** and select **Add**. If asked for a type, choose **Integration**.
4. Open **Housegard Luma**, select **Install** and confirm the version.
   Restart Home Assistant if prompted.

Already installed through HACS? [Marketplace](https://www.home-assistant.io/integrations/marketplace/)
carries your installation over automatically.

<details>
<summary>Manual installation (Home Assistant 2026.9.4 or newer)</summary>

Download the [latest stable release](https://github.com/bkflatekvaal/ha-housegard-luma-tuya/releases/latest)
and extract the source archive. Copy the `custom_components/housegard_luma`
folder into your Home Assistant configuration directory so the manifest is at
`custom_components/housegard_luma/manifest.json`. Restart Home Assistant.

</details>

## Set up your gateway

If setup does not open automatically, go to **Settings → Devices & services →
Add integration** and select **Housegard Luma**. Choose your GW650.
Keep Tuya configured. No extra Tuya credentials or local keys are needed.

## Help and documentation

- [Troubleshooting and privacy](docs/troubleshooting.md)
- [Device support, protocol details and limitations](docs/technical.md)
- [Development and validation](docs/development.md)
- [Release notes](CHANGELOG.md) · [Report an issue](https://github.com/bkflatekvaal/ha-housegard-luma-tuya/issues)
