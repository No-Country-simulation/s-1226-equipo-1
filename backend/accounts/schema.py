from drf_spectacular.contrib.rest_framework_simplejwt import (
    TokenObtainPairSerializerExtension,
)


class EmailTokenObtainPairSerializerExtension(TokenObtainPairSerializerExtension):
    """Declares the access and refresh tokens returned by the email login.

    drf-spectacular's built-in extension matches only SimpleJWT's base
    serializer class, not the EmailTokenObtainPairSerializer subclass
    configured in SIMPLE_JWT["TOKEN_OBTAIN_SERIALIZER"].
    """

    target_class = "accounts.serializers.EmailTokenObtainPairSerializer"

    def get_name(self, auto_schema, direction):
        """Name the schemas after the product action, not the SimpleJWT class."""
        return "Login" if direction == "request" else "LoginResponse"

    def map_serializer(self, auto_schema, direction):
        """Declare the role returned alongside the tokens on login."""
        schema = super().map_serializer(auto_schema, direction)
        if direction == "response":
            schema["properties"]["role"] = {"$ref": "#/components/schemas/RoleEnum"}
            schema["required"].append("role")
        return schema
