"""
views.py - API views for Hostel Management System
"""

from rest_framework import viewsets, permissions, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Count, Sum, Q
from django.utils import timezone
from datetime import datetime, timedelta
import logging

from .models import (
    User, Hostel, Room, Resident, RentalAgreement,
    Payment, MaintenanceTicket, AuditLog
)
from .serializers import (
    UserSerializer, HostelSerializer, RoomSerializer,
    ResidentSerializer, RentalAgreementSerializer,
    PaymentSerializer, MaintenanceTicketSerializer,
    DashboardSerializer
)
from .permissions import (
    IsAdminUser, IsManagerUser, IsFrontDeskUser,
    IsMaintenanceUser, HasPermissionForAction
)

logger = logging.getLogger(__name__)


class UserViewSet(viewsets.ModelViewSet):
    """ViewSet for User management"""
    
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminUser]
    
    def get_queryset(self):
        """Filter users based on role permissions"""
        user = self.request.user
        if user.role == User.Role.ADMIN:
            return User.objects.all()
        elif user.role == User.Role.MANAGER:
            return User.objects.filter(role__in=[User.Role.FRONT_DESK, User.Role.MAINTENANCE])
        return User.objects.none()


class HostelViewSet(viewsets.ModelViewSet):
    """ViewSet for Hostel management"""
    
    queryset = Hostel.objects.filter(is_active=True)
    serializer_class = HostelSerializer
    permission_classes = [permissions.IsAuthenticated, IsManagerUser]
    
    def perform_create(self, serializer):
        """Set created_by user"""
        serializer.save()


class RoomViewSet(viewsets.ModelViewSet):
    """ViewSet for Room management"""
    
    queryset = Room.objects.filter(is_active=True)
    serializer_class = RoomSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['room_type', 'status', 'floor', 'hostel']
    search_fields = ['room_number']
    ordering_fields = ['room_number', 'monthly_rate', 'floor']
    
    @action(detail=False, methods=['get'])
    def available(self, request):
        """Get all available rooms"""
        available_rooms = self.get_queryset().filter(
            status=Room.RoomStatus.AVAILABLE,
            current_occupancy__lt=models.F('capacity')
        )
        serializer = self.get_serializer(available_rooms, many=True)
        return Response(serializer.data)


class ResidentViewSet(viewsets.ModelViewSet):
    """ViewSet for Resident management"""
    
    queryset = Resident.objects.filter(is_active=True)
    serializer_class = ResidentSerializer
    permission_classes = [permissions.IsAuthenticated, HasPermissionForAction]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['university', 'year_of_study', 'gender']
    search_fields = ['first_name', 'last_name', 'student_id', 'phone_number', 'email']
    ordering_fields = ['last_name', 'created_at']
    
    def perform_create(self, serializer):
        """Set created_by user"""
        serializer.save(created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def check_in(self, request, pk=None):
        """Check-in a resident to a room"""
        resident = self.get_object()
        
        # Validate request data
        room_id = request.data.get('room_id')
        start_date = request.data.get('start_date')
        end_date = request.data.get('end_date')
        payment_plan = request.data.get('payment_plan', RentalAgreement.PaymentPlan.SEMESTER)
        
        if not all([room_id, start_date, end_date]):
            return Response(
                {'error': 'room_id, start_date, and end_date are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            room = Room.objects.get(id=room_id, is_active=True)
            
            # Check if room is available
            if not room.is_available():
                return Response(
                    {'error': 'Room is not available'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Create rental agreement
            agreement = RentalAgreement.objects.create(
                resident=resident,
                room=room,
                start_date=start_date,
                end_date=end_date,
                monthly_rate=room.monthly_rate,
                payment_plan=payment_plan,
                terms_and_conditions="Standard hostel terms and conditions",
                created_by=request.user
            )
            
            # Update room status
            room.status = Room.RoomStatus.OCCUPIED
            room.current_occupancy += 1
            room.save()
            
            # Update hostel occupancy
            hostel = room.hostel
            hostel.occupied_rooms += 1
            hostel.save()
            
            # Create initial payment record
            Payment.objects.create(
                agreement=agreement,
                amount=room.monthly_rate,
                payment_method=Payment.PaymentMethod.BANK_TRANSFER,
                payment_date=timezone.now().date(),
                due_date=start_date,
                period_start=start_date,
                period_end=end_date,
                recorded_by=request.user
            )
            
            serializer = RentalAgreementSerializer(agreement)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except Room.DoesNotExist:
            return Response(
                {'error': 'Room not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error during check-in: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class RentalAgreementViewSet(viewsets.ModelViewSet):
    """ViewSet for Rental Agreement management"""
    
    queryset = RentalAgreement.objects.all()
    serializer_class = RentalAgreementSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['status', 'payment_plan']
    ordering_fields = ['created_at', 'start_date', 'end_date']
    
    @action(detail=True, methods=['post'])
    def terminate(self, request, pk=None):
        """Terminate a rental agreement"""
        agreement = self.get_object()
        
        reason = request.data.get('reason', '')
        termination_date = request.data.get('termination_date', timezone.now().date())
        
        # Update agreement status
        agreement.status = RentalAgreement.AgreementStatus.TERMINATED
        agreement.updated_at = timezone.now()
        agreement.save()
        
        # Update room status
        room = agreement.room
        room.status = Room.RoomStatus.AVAILABLE
        room.current_occupancy = max(0, room.current_occupancy - 1)
        room.save()
        
        # Update hostel occupancy
        hostel = room.hostel
        hostel.occupied_rooms = max(0, hostel.occupied_rooms - 1)
        hostel.save()
        
        # Log the termination
        AuditLog.objects.create(
            user=request.user,
            action=AuditLog.ActionType.UPDATE,
            model_name='RentalAgreement',
            object_id=agreement.id,
            description=f"Agreement terminated: {reason}",
            metadata={'termination_date': str(termination_date)}
        )
        
        return Response({'message': 'Agreement terminated successfully'})


class PaymentViewSet(viewsets.ModelViewSet):
    """ViewSet for Payment management"""
    
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated, IsFrontDeskUser]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['status', 'payment_method']
    ordering_fields = ['payment_date', 'created_at']
    
    @action(detail=True, methods=['post'])
    def generate_receipt(self, request, pk=None):
        """Generate receipt for a payment"""
        payment = self.get_object()
        
        if payment.receipt_generated:
            return Response(
                {'error': 'Receipt already generated'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Generate receipt number
        receipt_number = f"REC-{payment.id.hex[:8].upper()}-{datetime.now().strftime('%Y%m%d')}"
        
        payment.receipt_number = receipt_number
        payment.receipt_generated = True
        payment.receipt_generated_at = timezone.now()
        payment.save()
        
        # Create receipt PDF (placeholder - implement actual PDF generation)
        receipt_data = {
            'receipt_number': receipt_number,
            'amount': str(payment.amount),
            'resident_name': payment.agreement.resident.full_name(),
            'room_number': payment.agreement.room.room_number,
            'payment_date': payment.payment_date,
            'generated_at': timezone.now()
        }
        
        return Response({
            'message': 'Receipt generated successfully',
            'receipt_number': receipt_number,
            'receipt_data': receipt_data
        })


class MaintenanceTicketViewSet(viewsets.ModelViewSet):
    """ViewSet for Maintenance Ticket management"""
    
    queryset = MaintenanceTicket.objects.all()
    serializer_class = MaintenanceTicketSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'priority', 'category', 'assigned_to']
    search_fields = ['ticket_number', 'title', 'description']
    ordering_fields = ['priority', 'created_at', 'updated_at']
    
    def get_queryset(self):
        """Filter tickets based on user role"""
        user = self.request.user
        
        if user.role == User.Role.MAINTENANCE:
            return MaintenanceTicket.objects.filter(assigned_to=user)
        elif user.role == User.Role.FRONT_DESK:
            return MaintenanceTicket.objects.all()
        elif user.role in [User.Role.ADMIN, User.Role.MANAGER]:
            return MaintenanceTicket.objects.all()
        
        return MaintenanceTicket.objects.none()
    
    @action(detail=True, methods=['post'])
    def assign(self, request, pk=None):
        """Assign ticket to maintenance staff"""
        ticket = self.get_object()
        maintenance_user_id = request.data.get('assigned_to')
        
        if not maintenance_user_id:
            return Response(
                {'error': 'assigned_to user ID is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            maintenance_user = User.objects.get(id=maintenance_user_id, role=User.Role.MAINTENANCE)
            
            ticket.assigned_to = maintenance_user
            ticket.assigned_at = timezone.now()
            ticket.status = MaintenanceTicket.Status.ASSIGNED
            ticket.save()
            
            serializer = self.get_serializer(ticket)
            return Response(serializer.data)
            
        except User.DoesNotExist:
            return Response(
                {'error': 'Maintenance user not found'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        """Resolve a maintenance ticket"""
        ticket = self.get_object()
        resolution = request.data.get('resolution', '')
        
        if not resolution:
            return Response(
                {'error': 'Resolution description is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        ticket.resolution = resolution
        ticket.resolved_at = timezone.now()
        ticket.resolved_by = request.user
        ticket.status = MaintenanceTicket.Status.RESOLVED
        ticket.save()
        
        serializer = self.get_serializer(ticket)
        return Response(serializer.data)


class DashboardView(APIView):
    """API View for Dashboard statistics"""
    
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Get dashboard statistics"""
        
        # Calculate date ranges
        today = timezone.now().date()
        month_start = today.replace(day=1)
        week_ago = today - timedelta(days=7)
        
        # Basic statistics
        total_residents = Resident.objects.filter(is_active=True).count()
        occupied_rooms = Room.objects.filter(status=Room.RoomStatus.OCCUPIED).count()
        available_rooms = Room.objects.filter(status=Room.RoomStatus.AVAILABLE).count()
        total_rooms = occupied_rooms + available_rooms
        
        # Revenue statistics
        monthly_revenue = Payment.objects.filter(
            payment_date__gte=month_start,
            status=Payment.PaymentStatus.COMPLETED
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        pending_payments = Payment.objects.filter(
            status=Payment.PaymentStatus.PENDING,
            due_date__lte=today
        ).count()
        
        # Maintenance statistics
        open_tickets = MaintenanceTicket.objects.filter(
            status__in=[MaintenanceTicket.Status.OPEN, MaintenanceTicket.Status.ASSIGNED]
        ).count()
        
        # Occupancy rate
        occupancy_rate = (occupied_rooms / total_rooms * 100) if total_rooms > 0 else 0
        
        # Recent data
        recent_residents = Resident.objects.filter(
            created_at__gte=week_ago
        ).order_by('-created_at')[:5]
        
        recent_payments = Payment.objects.filter(
            created_at__gte=week_ago
        ).order_by('-created_at')[:5]
        
        recent_tickets = MaintenanceTicket.objects.filter(
            created_at__gte=week_ago
        ).order_by('-created_at')[:5]
        
        data = {
            'total_residents': total_residents,
            'occupied_rooms': occupied_rooms,
            'available_rooms': available_rooms,
            'total_revenue': monthly_revenue,
            'pending_payments': pending_payments,
            'open_tickets': open_tickets,
            'occupancy_rate': round(occupancy_rate, 2),
            'recent_residents': ResidentSerializer(recent_residents, many=True).data,
            'recent_payments': PaymentSerializer(recent_payments, many=True).data,
            'recent_tickets': MaintenanceTicketSerializer(recent_tickets, many=True).data
        }
        
        serializer = DashboardSerializer(data)
        return Response(serializer.data)