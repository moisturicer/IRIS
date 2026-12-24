from rest_framework import serializers

from . import services
from .models import Notification, TaskKind

# Where a notice that carries no Record opens (IR-765), as the frontend's
# routes (`frontend/src/lib/access.ts`). A Call's notices name no Record, so
# without this they had nowhere to go. Decided here, once, so a screen never
# infers a destination from a type's name or the viewer's role.
CALL_REQUESTS_PAGE = "/rdco/call-requests"
BOARD = "/opportunities"
#: Discover, where the other team's summary card is. Its own page would be a 404 to them.
DISCOVER = "/"
MY_CALLS = "/opportunities/mine"
TARGET_BY_TYPE = {
    services.CALL_CONFIRMED: BOARD,
    # Still the poster's, with RDCO's reason, to change and send again.
    services.CALL_REJECTED:  MY_CALLS,
    # Deleted: the board, where a new one can be posted.
    services.CALL_REMOVED:        BOARD,
    services.CALL_REQUEST_LAPSED: BOARD,
    services.PROPOSAL_MATCH: DISCOVER,
}


class NotificationSerializer(serializers.ModelSerializer):
    notif_type_name = serializers.CharField(source="notif_type.name", read_only=True)
    record_title    = serializers.CharField(source="record.title", read_only=True, default=None)
    sender_name     = serializers.CharField(source="sender.get_full_name", read_only=True, default=None)
    is_read         = serializers.BooleanField(read_only=True, default=False)
    # The page to open instead of the Record; null to open the Record.
    target          = serializers.SerializerMethodField()

    class Meta:
        model  = Notification
        fields = [
            "id", "notif_type", "notif_type_name", "message",
            "record", "record_title", "sender", "sender_name",
            "recipient", "broadcast_to_role", "created_at", "is_read",
            "resolved_at", "resolved_label", "target",
        ]

    def get_target(self, obj):
        if obj.task_kind == TaskKind.CALL_REQUEST:
            # Once RDCO has decided, or the request lapsed, it has left the queue.
            return None if obj.resolved_at else CALL_REQUESTS_PAGE
        return TARGET_BY_TYPE.get(obj.notif_type.name if obj.notif_type_id else "")
