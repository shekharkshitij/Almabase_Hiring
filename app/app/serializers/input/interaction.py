from rest_framework import serializers

class CreateInteractionInputSerializer(serializers.Serializer):
    receiver_id = serializers.UUIDField(required=True)
    interaction_type = serializers.ChoiceField(choices=['CALL', 'MESSAGE', 'SPAM_REPORT'])
    metadata = serializers.JSONField(required=False)
