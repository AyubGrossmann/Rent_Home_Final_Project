from rest_framework_simplejwt.views import TokenBlacklistView


class LogoutView(TokenBlacklistView):
    """Завершает сеанс, добавляя refresh-токен в чёрный список."""
