"""
Synthetic delta data generators.

Each module in this package contains a generator for a specific table or
domain area, such as patients, clinicians, locations, service requests,
service reports and service results.

Generator classes are imported directly from their individual modules during
Phase 1 to avoid unnecessary import-time side effects.
"""

__all__ = []