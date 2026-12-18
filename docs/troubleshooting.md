# Housegard Luma troubleshooting

[Installation](../README.md) · [Technical reference](technical.md)

## Common problems

- **No gateway offered:** confirm the gateway is available in the official Tuya
  integration and uses product ID `s3x3xmgbeohtvm40`. Already configured gateways
  are excluded from the selection list.
- **After manually reloading Tuya or reauthenticating:** reload Housegard Luma
  afterward so it binds to the replacement Tuya manager. Normal MQ reconnects
  within the existing manager are followed automatically.
- **Missing devices:** press Refresh devices and allow up to 15 seconds for the
  response. Requests have a 30-second cooldown. Partial inventory responses
  retain previously discovered devices.
- **Unknown or unavailable values:** the protocol has not supplied a verified
  value, or the Tuya gateway/transport is unavailable. Inventory does not refresh
  Last seen; that timestamp requires an individual subdevice report.

Report problems through [GitHub issues](https://github.com/bkflatekvaal/ha-housegard-luma-tuya/issues)
with the integration and Home Assistant versions, device class, steps to
reproduce, and sanitized diagnostics where relevant.

## Diagnostics and privacy

Downloaded diagnostics include redacted subdevice state, gateway model,
inventory counts/freshness, framing information, and operation classifications.
They exclude gateway IDs, device names, raw Base64/hex payloads, decoded text,
and opaque inventory headers, which can contain personal identifiers. The
integration does not export Tuya account data, local keys, tokens, IP addresses,
MACs, factory serials, UUIDs, or location. Bounded raw captures remain internal
for runtime processing; ordinary diagnostics exports do not include them.

Review diagnostics before sharing them publicly. Do not upload Home Assistant
backups or `.storage` files to public issue reports or community support threads.
