# Housegard Luma technical reference

[Installation](../README.md) · [Troubleshooting](troubleshooting.md) · [Development](development.md)

## Gateway and protocol

Housegard markets the gateway as
[GW650](https://housegard.se/Product/Files/Global/604030%20Manual%20Housegard%20LUMA%20GW650%20Global_1.pdf).
Tuya Device Details identifies the tested gateway's underlying Tuya/OEM model as
`WS2GW-R`, product name `Wireless Interlink Gateway`, category `mal`, and
product ID `s3x3xmgbeohtvm40`. Subdevices are carried in proprietary raw
`sub_admin` records, rather than ordinary independent Tuya device records.

## Features

The current implementation includes these behaviors:

- Automatic discovery and persistent gateway-local subdevice identity
- Smoke, heat, and tamper binary sensors
- Online connectivity state based on verified inventory and supported online
  events
- Battery, raw RSSI, and last-seen sensors
- Inventory counts for total, online, and offline devices
- Per-alarm Locate action
- Gateway actions for Refresh devices, Network Test, and Sound Test
- RC350 discovery, inventory battery/RSSI, connectivity, and last-seen entities
- Incoming Test/Locate/Hush diagnostic classification by operation vocabulary,
  including the newer Locate `Device SN` variant
- State restoration for previously known alarm states, with explicit verified
  clear events required before a persisted active alarm can be reset

Gateway metadata is reported as Housegard / Luma GW650 without changing the
user's friendly gateway name. Smoke and Heat alarms use
generic Luma class names because the protocol does not reliably expose an exact
commercial model. The remote retains its independently identified `Luma RC350`
name when discovered.

| Device | Entities and actions |
| --- | --- |
| Gateway | Devices, Online devices, Offline devices; Refresh devices, Network Test, Sound Test |
| Smoke alarm | Smoke, Tamper, Online, Battery, RSSI, Last seen; Locate |
| Heat alarm | Heat, Tamper, Online, Battery, RSSI, Last seen; Locate |
| Luma Siren (experimental) | Online, Battery, raw RSSI, Last seen |
| RC350 remote | Online, inventory Battery/RSSI, Last seen; incoming action diagnostics |

Refresh devices requests paired-device inventory, not fresh detector telemetry.
Locate and Sound Test can make alarms sound; commands are sent only when their
buttons are pressed. Sending a command does not confirm its physical execution.
Alarm states are updated from individual detector reports, not command echoes
or remote button logs.

## Experimental Luma Siren support

The GW650 report in [issue #2](https://github.com/bkflatekvaal/ha-housegard-luma-tuya/issues/2)
identifies type `0x15`. This beta accepts that type in the existing individual
and inventory formats. Hardware confirmation is pending. Missing indexes alone
do not identify sirens.

- **Online** uses fresh inventory. Cached or restored data alone leaves it unknown.
- **Battery** (%) and **RSSI** (raw, unit unknown) use the common telemetry
  offsets provisionally. Compare them with the Tuya app where possible.
- **Last seen** records the last live individual report. Inventory alone leaves
  it unavailable.

There are no siren controls, Locate button, sounding, alarm or tamper sensors
for this type. Use the hardware's own indicators for alarm status.

## Other brands / OEM variants

Other products appear to use related Sub-GHz alarm platforms. Compatibility
evidence and implementation status vary by brand:

- **Heiman — strongly related hardware:** Heiman publishes the
  [WS2GW-R gateway](https://www.heimantech.com/product/gateway-ws2gw-series).
  Its [official HA integration](https://github.com/heimanhome/heiman_home)
  uses Heiman Cloud, HTTPS APIs and MQTT; no matching Luma raw protocol was found.
- **Gardia — strongly related / possible OEM (inference):** the
  [Smart HUB 868 MHz](https://www.gardia.no/product/gardia-smart-hub-868-mhz/)
  connects smoke/heat alarms and advertises Tuya/Smart Life app compatibility.
  No WS2GW-R model, product ID or matching raw protocol was established.
- **LINKD Wireless Interlink Gateway (WS2GW-R) — partially verified on hardware.**
  [HA Core issue #163024](https://github.com/home-assistant/core/issues/163024)
  includes diagnostics matching the product ID, category, product name and
  `sub_admin` DP. [Integration issue #1](https://github.com/bkflatekvaal/ha-housegard-luma-tuya/issues/1)
  supplies matching individual-report and inventory framing.
  Since v0.1.2, LINKD smoke detectors (`0x17`) use the same field mappings
  and Locate command as type `0x02`. CO detectors are unsupported.

  The [reporter confirmed discovery and shared a screenshot](https://github.com/bkflatekvaal/ha-housegard-luma-tuya/issues/1#issuecomment-6056376954)
  after updating. For one detector, Home Assistant displayed **Smoke** and
  **Tamper** as Clear, **Online** as Connected, **Battery** at 100%,
  **RSSI** at 100 (raw) and **Last seen** as “2 hours ago”. The **Locate**
  button was available.

  The report leaves several checks open. Smoke and tamper activation and
  recovery, offline and online transitions, and the physical response to
  Locate remain unverified. The screenshot also cannot confirm inventory
  refresh results, agreement with Tuya battery readings or subsequent
  Last seen updates.

See the original [OEM investigation](oem-platform-investigation-2026-10-05.md) for evidence
and limits. If your gateway appears related, open an issue with its commercial
model, Tuya-reported model, product name/category and redacted diagnostics.
Sanitized inventory/protocol captures may help when appropriate; raw captures
can contain names and serials. Never publish local keys, credentials, tokens,
physical Tuya device/account IDs, MACs, UUIDs, factory serials, IPs or location.

## Protocol limitations

This project is still a community integration and there are important limitations:

- RC350 outbound group Test/Locate/Hush actions still require verified outbound
  Tuya Publish payloads and target semantics. Reviewed physical-button captures
  contain incoming operation logs and `03 07` individual status reports, rather
  than verified outbound commands. Repeated Hush and Locate status reports can
  be identical except for a varying byte at the RSSI position; they do not
  establish an action opcode to replay. Gateway Sound Test and per-alarm Locate
  already have independently verified outbound commands.
  Sound Test (`07 07 FF 02`) may be functionally related to RC350 Test, but
  equivalence has not been protocol-verified.
- Incoming diagnostic classification recognizes known operation vocabulary.
  Names and `SN`/`No` suffixes are treated as opaque input and do not establish
  remote identity, addressing, or a command payload.
- Network Test completion and final-byte semantics are not fully resolved; the
  count sensors are based on inventory data rather than aggregate result frames.
  Observations `07 07 FF 03 0C 01 00` (12 online / 1 offline) and
  `07 07 FF 03 0D 00 00` (13 online / 0 offline) strongly support the count
  interpretation, without proving completion semantics.
- Inventory counts retain devices across partial updates. Offline devices counts
  records that are not known to be online, including unknown connectivity.
- RC350 logs provide diagnostic classification, not Home Assistant device
  triggers or outbound controls.
- RSSI is exposed as a raw protocol value, not a calibrated dBm value.
- Unknown or unsupported states remain unknown rather than being inferred.
- The code is built around the current Tuya runtime and may need adjustments for
  future HA/Tuya SDK changes.

## Online/Offline behavior and live verification

Live tests with Housegard detectors confirmed both transitions.

- Online -> Offline without manual Refresh devices.
- Offline -> Online without manual Refresh devices.

Home Assistant follows the connectivity state supplied by Luma/Tuya. Offline
recognition can take a significant amount of time; once Luma/Tuya marks a
detector Offline, Home Assistant follows automatically. Reconnection also
updates automatically. This latency belongs to Luma/Tuya; the integration does
not infer Offline from Last seen age or add a custom heartbeat/timeout.

After restart, restored and cached connectivity remains unknown until fresh
inventory or a supported Online event supplies current evidence. Individual
reports do not establish Online by themselves. Offline counts include retained
inventory records whose connectivity is unknown; there is no separate Unknown
devices entity. RSSI and Last seen remain ordinary diagnostic sensors with
normal Home Assistant updates and history.

## V1 verification status

These results cover the tested Housegard detectors, gateway and RC350.
Siren verification is pending. See [Other brands](#other-brands--oem-variants)
for the partial LINKD results.

Discovery, inventory across sub_admin and continuation DPs, Refresh devices,
Store/restoration, and multiple gateway isolation are complete. Battery, raw
RSSI, Last seen, Online/Offline, and Tamper/Recovery are implemented and verified.
Smoke and Heat Triggered/Restored behavior distinguishes physical/self tests
from real alarms, including the verified real Heat Triggered -> Alarm Restored
sequence. This does not add a separate Test event entity or device trigger.

Per-alarm Locate is live verified for Smoke and Heat and dynamically targets the
inventory index. Gateway Network Test and Sound Test are implemented and live
verified, including successful Sound Test from Home Assistant. Refresh devices
and gateway device counts are also live verified. The verified Network Test
and Sound Test commands remain `07 07 FF 03 3C` and `07 07 FF 02`,
respectively. Setup/reload sends one inventory query (`02 07`) after restoration
and platform setup; it never automatically sends Locate, Network Test, or Sound
Test. Explicit Refresh presses request inventory subject to the existing
in-flight guard and cooldown.

Physical incoming RC350 Test, Locate, and Hush/Silence actions are verified.
They provide diagnostic classification; outbound RC350-equivalent group
controls and robust Operation-log-only routing across remotes/re-pairing are
future work.
