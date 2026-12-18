"""K06f1 pure fail-closed decision for an in-flight local claim.

The caller must derive all evidence from a trusted isolated host. This module
does not perform compensation, extend deadlines, approve or unlock a batch.
"""
from .batch_ledger import _context_valid

RESTORE_UNCHANGED = "verify_unchanged"
COMPENSATE_EXACT_TARGET = "compensate_exact_target"
LOCK_UNKNOWN = "lock_unknown"
RECOVERY_POLICY = "verify pre-state or compensate exact verified target; otherwise lock"


def choose_recovery(before, target, actual, *, claim_open, within_deadline,
                    inventory_before_equal, inventory_target_equal):
    """Never infer safety from partial or mismatched evidence."""
    flags = (claim_open, within_deadline, inventory_before_equal, inventory_target_equal)
    if any(type(flag) is not bool for flag in flags):
        return LOCK_UNKNOWN
    if not claim_open or not within_deadline:
        return LOCK_UNKNOWN
    if not all(_context_valid(ctx) for ctx in (before, target, actual)):
        return LOCK_UNKNOWN
    if (before.scene_id != target.scene_id or before.collection_id != target.collection_id
            or target.revision != before.revision+1
            or before.state_hash == target.state_hash):
        return LOCK_UNKNOWN
    if actual == before and inventory_before_equal:
        return RESTORE_UNCHANGED
    if actual == target and inventory_target_equal:
        return COMPENSATE_EXACT_TARGET
    return LOCK_UNKNOWN
