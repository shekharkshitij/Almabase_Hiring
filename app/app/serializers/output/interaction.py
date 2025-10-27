from rest_framework import serializers
from app.models.interaction import Interaction

class InteractionOutputSerializer(serializers.ModelSerializer):
    initiator = serializers.CharField(source='initiator.full_name', read_only=True)
    receiver = serializers.CharField(source='receiver.full_name', read_only=True)

    class Meta:
        model = Interaction
        fields = ['id', 'initiator', 'receiver', 'interaction_type', 'timestamp', 'metadata']
