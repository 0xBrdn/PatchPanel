from dataclasses import dataclass
from ipaddress import IPv4Network

from patchpanel.network.acl import AclAction, ExtendedRule
from patchpanel.network.iptables import Chain, FilterRule, IpTables, Verdict


@dataclass(frozen=True)
class UfwRule:
    target: Verdict
    chain: Chain = Chain.INPUT
    source: IPv4Network = IPv4Network("0.0.0.0/0")
    port: int | None = None
    protocol: str | None = None

    def filters(self) -> tuple[FilterRule, ...]:
        protocols = ("tcp", "udp") if self.port is not None and self.protocol is None else (self.protocol,)
        return tuple(FilterRule(ExtendedRule(action=AclAction.PERMIT, source=self.source,
                                             protocol={None: None, "tcp": 6, "udp": 17}[protocol],
                                             destination_port=self.port), self.target) for protocol in protocols)


class Ufw:
    def __init__(self, table: IpTables) -> None:
        self.table = table
        self.enabled = False
        self.rules: list[UfwRule] = []

    def add(self, rule: UfwRule) -> bool:
        if rule in self.rules:
            return False
        filters = rule.filters()
        self.rules.append(rule)
        if self.enabled:
            self.table.rules[rule.chain].extend(filters)
        return True

    def enable(self) -> None:
        if self.enabled:
            return
        established = FilterRule(ExtendedRule(action=AclAction.PERMIT), Verdict.ACCEPT,
                                 frozenset({"ESTABLISHED", "RELATED"}))
        for chain in (Chain.INPUT, Chain.FORWARD):
            self.table.rules[chain].append(established)
            self.table.policies[chain] = Verdict.DROP
        for rule in self.rules:
            self.table.rules[rule.chain].extend(rule.filters())
        self.enabled = True
