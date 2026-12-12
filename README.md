# MikroTik NordVPN Manager for Home Assistant

Community preview (0.1.0-alpha). Independent, unofficial project based on a working single-tunnel home installation. Contributions and forks are welcome. RouterOS 7 is required; Home Assistant and MikroTik Extended provide optional control and telemetry. No affiliation with the vendors. NordLynx provisioning via WireGuard and the provider API may change without notice.

## About this project

This is a personal, home-made project developed by a home automation and networking enthusiast to manage a NordVPN connection on a MikroTik router through Home Assistant.

It was originally created for my own home network and is shared freely in the hope that it may help others with similar requirements. It is not a professional, certified or commercially supported product, and is not affiliated with NordVPN, MikroTik or Home Assistant.

Contributions, suggestions, corrections, forks and improvements are welcome.

## Important disclaimer

This project is experimental and provided as-is, without any guarantee of functionality, reliability, security or suitability for a particular purpose.

Although the original implementation has been used in my own home network, this generalized version has not been fully tested on different hardware, network configurations or software versions.

- The kill switch examples are provided for educational and configuration reference purposes.
- Fail-closed behavior and protection against traffic leaks are not guaranteed.
- Firewall, routing, NAT, FastTrack, DNS and IPv6 configurations must be reviewed and adapted independently.
- Users must verify VPN connectivity, recovery, rollback and leak protection in their own environment.
- Always create backups and test changes in a controlled environment before using them in production.

Do not rely on this project as your sole privacy or security protection mechanism.

Use it at your own risk, subject to the terms of the MIT license and applicable law.

## Features

- Router-side automatic server selection, manual country/server selection, health checks, recovery, persistent state and rollback.
- Home Assistant server catalog and control, Mushroom dashboard with card-mod, WireGuard interface traffic meters (day/week/month/year).
- Local configuration generator; no credentials required to generate files.

## Quick start (existing tunnel required)

1. Back up your router and HA configuration. Use local console access and a lab router if possible. Do not import over existing `nord-*` scripts or schedulers.
2. Provision your own NordLynx WireGuard client, one peer, routing table, NAT and fail-closed routing/firewall. This preview does not install firewall rules or provision keys. See `docs/setup.md` and the [review-only kill switch examples](docs/kill-switch.md).
3. Copy `config.example.json` to `config.local.json`; set the router origin, interface, tunnel IPv4, routing table, AUTO country ID/code/name, timings and HA entity mappings. Use cumulative GB sensors for traffic mappings.
4. Run `python3 tools/render_ha.py config.local.json rendered`. Review generated files; the generator does not contact or change any device.
5. Import `rendered/routeros/scripts.rsc` on a test router. Verify persistent state reconciliation and run manual tests before importing `schedulers.rsc`. All schedulers are initially disabled; enable only after validation.
6. In HA, enable packages, copy generated packages and catalog script into your configuration, merge example secrets into your own secrets file and fill credentials locally. Install Mushroom and card-mod via Marketplace (or HACS on older HA versions), then import the dashboard YAML in the raw configuration editor. Validate HA configuration before restarting. MikroTik Extended must expose the mapped environment/interface sensors and peer attributes; configure its refresh service and a router reachability binary sensor.

## Choose your AUTO country

No country is selected by default. Before rendering, run `python3 homeassistant/scripts/nordvpn_catalog.py countries` to retrieve the provider country catalog (one network request, subject to provider terms). Copy the chosen item's `id`, `code` and `name` into `routeros.country_id`, `routeros.country_code` and `routeros.country_name` in your local configuration. The generator requires all three values; it does not independently verify them against the provider. The country name must match the server-name prefix. AUTO uses this country; MANUAL can select another country. The default WireGuard interface is `wg-vpn`, configurable via `routeros.wg_interface`. Map the actual RX/TX entities in `entity_map` if their names differ.

## Status and limitations

Original scripts are preserved as much as possible. The generator parameterizes key settings, but runtime testing of the generated RouterOS and HA configuration is still needed. Source comments and script descriptions are in English. Entity identifiers and diagnostic messages use English; machine-readable response strings are preserved across components. An optional weekly persistent notification report is included; omit nordvpn_report.yaml to disable it. No automatic firewall installation is provided. Static security review is not an independent audit. Existing traffic counters must be supplied by the administrator. The AUTO country name must match the prefix used by the provider's server names. Do not treat this preview as a security guarantee. Never publish generated configuration, credentials or router backups.

## Tests

`python3 -m unittest discover -s tests -v` runs offline catalog and generator tests. Runtime recovery, fail-closed behavior, rollback, concurrent operations and restart reconciliation require real-device testing.

## License and validation scope

MIT (see LICENSE). This license covers original project code; third-party components retain their own licenses. The original deployment has been used on real hardware, but this generalized release has only been tested offline. No live RouterOS import, HA dashboard rendering, VPN failover or leak test has been performed on this release. Contributions are welcome; review the setup guide before enabling schedulers. See SECURITY.md and THIRD-PARTY-NOTICES.md.

## Provider API usage

The active-server metadata refresh defaults to 1800 seconds (30 minutes), configurable via `active_server_refresh_seconds` (900–86400). Country and recommendation catalogs have 24-hour polling intervals. Manual refreshes and router operations can add requests. No provider rate limit or permission for automated access is asserted. Users must comply with applicable provider terms and obtain any required permission. Endpoints may change or become unavailable. No proprietary provider software or credentials are distributed.

## Author & credits

Created by [busattoale](https://github.com/busattoale). Thanks to the maintainers of the third-party projects listed in THIRD-PARTY-NOTICES.md. Contributions and forks are welcome.
