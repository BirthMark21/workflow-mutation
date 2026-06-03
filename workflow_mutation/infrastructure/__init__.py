"""Infrastructure layer — concrete adapters implementing application ports.

Sub-packages:
- persistence/  — repository implementations (sqlite/, yaml/, memory/)
- messaging/    — event bus implementations
- gateways/     — external-service adapters (approval, exporter)
- system/       — clock + id generator
- observability/ — logger, metrics, tracer
- security/     — plugin signing
"""
