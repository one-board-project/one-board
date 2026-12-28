from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .serializers import PrivateUserSerializer
from .tokens import revoke_token


@api_view(["GET"])
def me(request):
    return Response(PrivateUserSerializer(request.user).data)


@api_view(["POST"])
def logout(request):
    revoke_token(request.user)
    return Response(status=status.HTTP_204_NO_CONTENT)
