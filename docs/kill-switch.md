# Fail-closed routing and kill switch (review-only examples)

These examples target RouterOS 7 with a dedicated routed client VLAN/interface, one existing WireGuard tunnel and an existing FIB routing table. They are not a universal installer and have not been tested on hardware. Do not import blindly or over existing rules. Use local console/Safe Mode, back up configuration and isolate test clients first.

Set `routeros.protected_interface`, `wg_interface` and `routing_table` in your local JSON and run the existing generator. Review `rendered/routeros/examples/`. The example interface name is deliberately fictional.

## Installation review

1. Disable FastTrack for initial testing (including existing fasttracked connections: disconnect test clients and clear their connection tracking entries or wait for expiry; a maintenance reboot is another option). Do not re-enable until both directions of protected flows are excluded. Review hardware offload and other bypass paths.
2. Populate IPv4 address list `NORD-LOCAL` only with explicitly trusted local routed destinations, if needed. Leave empty for strict isolation. Add corresponding destination-specific routing exceptions to `main` before the protected routing rule; do not add broad private ranges blindly. Same-subnet traffic is not routed by these rules.
3. Review the generated kill-switch rules. Place them before all forward accepts (including established/related and FastTrack). `place-before=0` assumes a nonempty rule list; on an empty list omit that argument. The IPv4 rule drops protected ingress forwarded anywhere except the tunnel or explicit local exceptions. The IPv6 rule blocks all routed IPv6 from that ingress, including local routed IPv6. Router input and router-originated output are not covered.
4. Review the policy-routing example: the named table must exist with `fib=yes`; add only missing routes, rules and NAT. Existing routing marks can take precedence over routing rules; remove or reconcile conflicting marks. Ensure endpoint and provider bootstrap traffic from the router uses the ISP, not the protected table. Preserve local management access.
5. DNS: do not let protected clients use a router/local resolver that forwards queries via the ISP. Supply a resolver reachable through the tunnel, and restrict router input DNS (TCP/UDP 53) and any local resolver exceptions as appropriate. Router-originated DNS, DoH and IPv6 are not protected by these forward rules. Audit local proxies and other gateways. Disable IPv6 router advertisements on the protected segment if IPv6 is not supported; review router input services separately.
6. Only enable protected clients and NordVPN schedulers after verification. Do not claim leak protection until tested.

## Verification

From a protected client verify public IPv4, DNS resolver path and IPv6 reachability. Disable the WireGuard interface temporarily in a maintenance window: new and existing external connections must fail, including direct IP, DNS and IPv6 tests. Verify unprotected clients and router management remain functional. Repeat during manual/automatic switching, failed rollback, recovery and reboot. Inspect firewall counters and capture WAN traffic to verify no protected payload escapes; encrypted WireGuard transport itself is expected. Restore the tunnel and confirm recovery. Test every protected ingress separately.

## Rollback

Keep protected clients isolated while removing rules. Disable schedulers, restore known-good routing/firewall/NAT and peer configuration from backup using local access. Do not remove the kill switch while protected clients can fall back to WAN. The examples do not change the live router automatically.
