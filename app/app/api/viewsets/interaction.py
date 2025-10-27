from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from django.db.models import Count
from django.core.paginator import Paginator
from django.db import transaction
from app.models.interaction import Interaction
from app.models.user import User
from app.serializers.input.interaction import CreateInteractionInputSerializer
from app.serializers.output.interaction import InteractionOutputSerializer

class CreateInteraction(APIView):
    permission_classes = (IsAuthenticated,)
    authentication_classes = (JWTAuthentication,)

    def post(self, request):
        serializer = CreateInteractionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        receiver_id = serializer.validated_data['receiver_id']
        interaction_type = serializer.validated_data['interaction_type']
        metadata = serializer.validated_data.get('metadata', {})

        try:
            receiver = User.objects.get(id=receiver_id)
        except User.DoesNotExist:
            return Response({'error': 'Receiver not found'}, status=404)

        with transaction.atomic():
            interaction = Interaction.objects.create(
                initiator=request.user,
                receiver=receiver,
                interaction_type=interaction_type,
                metadata=metadata
            )

        return Response(InteractionOutputSerializer(interaction).data, status=201)


class RecentInteractions(APIView):
    permission_classes = (IsAuthenticated,)
    authentication_classes = (JWTAuthentication,)

    def get(self, request):
        interaction_type = request.query_params.get('type')
        qs = Interaction.objects.filter(initiator=request.user)
        if interaction_type:
            qs = qs.filter(interaction_type=interaction_type)

        paginator = Paginator(qs, 10)
        page_number = request.query_params.get('page', 1)
        page_obj = paginator.get_page(page_number)

        return Response({
            "results": InteractionOutputSerializer(page_obj, many=True).data,
            "page": page_number,
            "total_pages": paginator.num_pages
        })


class TopContacts(APIView):
    permission_classes = (IsAuthenticated,)
    authentication_classes = (JWTAuthentication,)

    def get(self, request):
        n = int(request.query_params.get('n', 5))
        data = (Interaction.objects
                .filter(initiator=request.user)
                .values('receiver__first_name', 'receiver__last_name')
                .annotate(count=Count('id'))
                .order_by('-count')[:n])
        return Response(data)


class SpamReports(APIView):
    permission_classes = (IsAuthenticated,)
    authentication_classes = (JWTAuthentication,)

    def get(self, request):
        qs = Interaction.objects.filter(interaction_type='SPAM_REPORT')
        start = request.query_params.get('start')
        end = request.query_params.get('end')
        if start and end:
            qs = qs.filter(timestamp__range=[start, end])

        report = qs.values('receiver__phone_number').annotate(spam_count=Count('id')).order_by('-spam_count')
        return Response(report)
