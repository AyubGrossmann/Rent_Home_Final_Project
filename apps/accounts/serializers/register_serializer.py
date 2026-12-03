from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

User = get_user_model()

class GroupListField(serializers.ListField):

    def to_representation(self, data):
        if hasattr(data, "all"):
            data = [group.name for group in data.all()]

        return super().to_representation(data)

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    # Пользователь может выбрать одну или сразу две группы.
    groups = GroupListField(
        child=serializers.ChoiceField(choices=["Tenant", "Landlord"]),
        required=False,
        allow_empty=False,
    )

    class Meta:
        model = User
        fields = ["id", "username", "email", "password", "groups"]
        read_only_fields = ["id"]
        extra_kwargs = {"username": {"required": False}}

    def validate_email(self, value):
        return value.lower()

    def create(self, validated_data):
        selected_groups = validated_data.pop("groups", ["Tenant"])
        email = validated_data["email"]

        # Поле username унаследовано от AbstractUser, поэтому заполняем его,
        # если клиент передал только email.
        if not validated_data.get("username"):
            base_username = email.split("@")[0][:150]
            username = base_username
            number = 1
            while User.objects.filter(username=username).exists():
                suffix = str(number)
                username = f"{base_username[:150 - len(suffix)]}{suffix}"
                number += 1
            validated_data["username"] = username

        user = User.objects.create_user(**validated_data)
        groups = Group.objects.filter(name__in=selected_groups)
        user.groups.set(groups)
        return user
