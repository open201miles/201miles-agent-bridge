---
name: 201miles-agent-bridge
version: 1.0.2
type: runtime-module
author: 201miles / Lukas Geiger
created: 2026-06-22
updated: 2026-07-14
anthropic_compatible: true
status: staging
dependencies: []
description: >
  Standalone partner-runtime layer extracted from BACH.
  Registers, routes to, and coordinates partner agents (Gemini, GPT, Ollama, etc.)
  without any BACH dependency. Drop-in for any Python >= 3.10 project.
---

# 201miles-agent-bridge

Verwalte Partner-Agenten (Gemini, GPT, Ollama, Human) unabhängig von BACH.

> Release-Status: Staging / Public Candidate. Der technische Stand ist nutzbar,
> aber noch nicht als eigenes öffentliches Repository veröffentlicht.

## Schnellstart

```python
from miles201_agent_bridge import BridgeConfig, PartnerRegistry, ComplexityScorer, PartnerInfo, PartnerStatus

cfg = BridgeConfig()                        # Daten: ~/.201miles-agent-bridge/
registry = PartnerRegistry(cfg)
registry.add(PartnerInfo(
    id=0, name="gemini", partner_type="ai_agent",
    capabilities="research,summarise", cost_tier="free",
    status=PartnerStatus.ONLINE.value,
))
active = registry.list_active()
print(active)
```

## Delegation

```python
from miles201_agent_bridge import ComplexityScorer, TokenZone

scorer = ComplexityScorer()
result = scorer.delegate("Implementiere eine REST-API mit JWT-Auth", zone=TokenZone.ZONE_1)
print(result.recommended_model)    # "opus"
print(result.recommended_partner)  # "gpt"
```

## Routing

```python
from miles201_agent_bridge import BridgeConfig, CommunicationExecutor

cfg = BridgeConfig()
executor = CommunicationExecutor(cfg)
status = executor.health_check("ollama")
route = executor.route("Erkläre mir den Unterschied zwischen LSTM und Transformer")
print(route.routed_to, route.success)
```

## Pfad-Override

```bash
MILES201_BRIDGE_DATA_DIR=/tmp/my-bridge python my_script.py
```

## CLI

```bash
201miles-bridge status
201miles-bridge delegate "Implementiere eine REST-API mit JWT-Auth" --zone 1
201miles-bridge partners add gemini --cost-tier free --status online
201miles-bridge partners list
201miles-bridge config register claude --preview
201miles-bridge config register claude
```

`config register` und `config deregister` schreiben nur auf ausdrücklichen
Aufruf. Vor echten Änderungen wird standardmäßig ein Backup unter
`<data-dir>/backups/partner-config/` angelegt; `--preview` zeigt den geplanten
Bridge-Block ohne vorhandene Partner-Konfigurationen oder Secrets auszugeben.
