from rest_framework import serializers


class EvaluateIdeaSerializer(serializers.Serializer):
    id = serializers.CharField(
        help_text="Unique student/idea identifier (e.g. SIM-2025-1234)",
    )
    problem = serializers.CharField(
        help_text="Problem statement the student is addressing",
    )
    solution = serializers.CharField(
        help_text="Student's proposed solution",
    )
