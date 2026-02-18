from rest_framework import serializers
from .models import Recommendation


class RecommendationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Recommendation
        fields = (
            'id', 'analysis', 'nutrition', 'physical_activity',
            'prevention', 'when_to_see_doctor', 'created_at',
        )
        read_only_fields = ('id', 'created_at')
