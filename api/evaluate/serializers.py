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
    model = serializers.ChoiceField(
        choices=["gemini-2.5-flash", "gpt-4o-mini", "gpt-5"],
        default="gemini-2.5-flash",
        required=False,
        help_text="LLM model to use for evaluation",
    )
    is_feedback = serializers.BooleanField(
        default=True,
        required=False,
        help_text="True for scores + feedback, False for scores only",
    )
