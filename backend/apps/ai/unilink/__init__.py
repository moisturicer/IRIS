"""UniLink: connects what one Proposal needs with what another offers (IR-1452).

Off unless `AI_UNILINK_ENABLED`. ADR-081 and ADR-082 are Proposed.
"""

from .switch import UniLinkOffSwitch, require_enabled

__all__ = ["UniLinkOffSwitch", "require_enabled"]
