# Routing Design

The firewall/L3 gateway has each VLAN interface and supplies the default route to the upstream router. Static routes are sufficient for this small lab; OSPF/BGP are advanced learning topics, not deployed protocols. NAT is only an upstream Internet boundary function; port forwarding is denied unless separately reviewed. Avoid asymmetric routing by keeping each return path through the same firewall.

Allowed paths are limited to documented firewall rules: Management→Servers, Corporate→DMZ HTTPS, AI→approved Database/model services, Backup→Servers, VPN→authorized services and monitoring→approved targets. Guest→all internal, DMZ→internal initiation, Corporate→Database and unrestricted inter-VLAN traffic are denied.
