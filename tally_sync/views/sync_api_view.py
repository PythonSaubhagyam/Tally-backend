from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from tally_sync.tasks import sync_tally_data, run_tally_sync_task
from tally_sync.tally_client import TallyClient


class TallyStatusAPIView(APIView):
    """APIView to check whether Tally Prime software is online or offline"""

    def get(self, request, *args, **kwargs):
        client = TallyClient()
        is_online = client.is_tally_online()
        return Response({
            'status': True,
            'is_online': is_online,
            'server_url': client.server_url,
            'message': 'Tally software is online and connected.' if is_online else 'Tally software is closed or unreachable.'
        }, status=status.HTTP_200_OK)


class TriggerSyncAPIView(APIView):
    """APIView to manually trigger Tally to PostgreSQL synchronization"""

    def post(self, request, *args, **kwargs):
        full_sync = request.data.get('full_sync', False)
        run_async = request.data.get('async', False)

        client = TallyClient()
        is_online = client.is_tally_online()

        if not is_online:
            return Response({
                'status': False,
                'is_online': False,
                'message': 'Tally software is currently closed or offline. Please start Tally Prime and retry sync.'
            }, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        if run_async:
            task = run_tally_sync_task.delay(full_sync=full_sync)
            return Response({
                'status': True,
                'is_online': True,
                'message': 'Tally synchronization task queued in background.',
                'task_id': task.id
            }, status=status.HTTP_202_ACCEPTED)
        else:
            try:
                msg = sync_tally_data(full_sync=full_sync)
                return Response({'status': True, 'is_online': True, 'message': msg}, status=status.HTTP_200_OK)
            except Exception as e:
                return Response({'status': False, 'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

