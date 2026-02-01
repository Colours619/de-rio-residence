"""
serializers.py - API serializers for Hostel Management System
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    User, Hostel, Room, Resident, RentalAgreement, 
    Payment, MaintenanceTicket, AuditLog
)

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model"""
    
    class Meta:
        model = User
        fields = [
            'id', 'email', 'username', 'first_name', 'last_name',
            'role', 'phone_number', 'is_active', 'date_joined'
        ]
        read_only_fields = ['date_joined']
        extra_kwargs = {
            'password': {'write_only': True}
        }


class HostelSerializer(serializers.ModelSerializer):
    """Serializer for Hostel model"""
    
    available_rooms = serializers.SerializerMethodField()
    
    class Meta:
        model = Hostel
        fields = [
            'id', 'name', 'hostel_type', 'address', 'city',
            'phone', 'email', 'total_rooms', 'occupied_rooms',
            'available_rooms', 'is_active', 'created_at'
        ]
        read_only_fields = ['created_at', 'updated_at']
    
    def get_available_rooms(self, obj):
        return obj.available_rooms()


class RoomSerializer(serializers.ModelSerializer):
    """Serializer for Room model"""
    
    is_available = serializers.BooleanField(read_only=True)
    hostel_name = serializers.CharField(source='hostel.name', read_only=True)
    
    class Meta:
        model = Room
        fields = [
            'id', 'room_number', 'hostel', 'hostel_name', 'room_type',
            'floor', 'capacity', 'current_occupancy', 'status',
            'monthly_rate', 'amenities', 'is_available', 'is_active'
        ]


class ResidentSerializer(serializers.ModelSerializer):
    """Serializer for Resident model with PII protection"""
    
    full_name = serializers.SerializerMethodField()
    current_room = serializers.SerializerMethodField()
    age = serializers.SerializerMethodField()
    
    class Meta:
        model = Resident
        fields = [
            'id', 'first_name', 'last_name', 'full_name', 'date_of_birth',
            'age', 'gender', 'phone_number', 'email', 'national_id',
            'university', 'student_id', 'course', 'year_of_study',
            'emergency_contact_name', 'emergency_contact_phone',
            'emergency_contact_relation', 'current_room', 'is_active'
        ]
        extra_kwargs = {
            'national_id': {'write_only': True},
            'emergency_contact_phone': {'write_only': True}
        }
    
    def get_full_name(self, obj):
        return obj.full_name()
    
    def get_current_room(self, obj):
        # Get current active agreement's room
        agreement = obj.agreements.filter(status='ACTIVE').first()
        if agreement:
            return {
                'room_number': agreement.room.room_number,
                'room_type': agreement.room.get_room_type_display()
            }
        return None
    
    def get_age(self, obj):
        from datetime import date
        today = date.today()
        return today.year - obj.date_of_birth.year - (
            (today.month, today.day) < (obj.date_of_birth.month, obj.date_of_birth.day)
        )


class RentalAgreementSerializer(serializers.ModelSerializer):
    """Serializer for Rental Agreement"""
    
    resident_name = serializers.CharField(source='resident.full_name', read_only=True)
    room_number = serializers.CharField(source='room.room_number', read_only=True)
    total_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    duration_days = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = RentalAgreement
        fields = [
            'id', 'agreement_number', 'resident', 'resident_name',
            'room', 'room_number', 'start_date', 'end_date',
            'monthly_rate', 'security_deposit', 'payment_plan',
            'status', 'duration_days', 'total_amount', 'created_at'
        ]


class PaymentSerializer(serializers.ModelSerializer):
    """Serializer for Payment records"""
    
    resident_name = serializers.CharField(source='agreement.resident.full_name', read_only=True)
    room_number = serializers.CharField(source='agreement.room.room_number', read_only=True)
    formatted_amount = serializers.SerializerMethodField()
    
    class Meta:
        model = Payment
        fields = [
            'id', 'payment_reference', 'agreement', 'resident_name',
            'room_number', 'amount', 'formatted_amount', 'payment_method',
            'payment_date', 'due_date', 'period_start', 'period_end',
            'status', 'receipt_number', 'receipt_generated', 'created_at'
        ]
    
    def get_formatted_amount(self, obj):
        return f"GHS {obj.amount:,.2f}"


class MaintenanceTicketSerializer(serializers.ModelSerializer):
    """Serializer for Maintenance Tickets"""
    
    resident_name = serializers.CharField(source='resident.full_name', read_only=True)
    room_number = serializers.CharField(source='room.room_number', read_only=True)
    assigned_to_name = serializers.CharField(source='assigned_to.get_full_name', read_only=True)
    days_open = serializers.IntegerField(read_only=True)
    priority_color = serializers.SerializerMethodField()
    
    class Meta:
        model = MaintenanceTicket
        fields = [
            'id', 'ticket_number', 'resident', 'resident_name',
            'room', 'room_number', 'category', 'priority', 'priority_color',
            'title', 'description', 'status', 'assigned_to', 'assigned_to_name',
            'assigned_at', 'resolution', 'resolved_at', 'days_open',
            'created_at', 'updated_at'
        ]
    
    def get_priority_color(self, obj):
        priority_colors = {
            'LOW': 'blue',
            'MEDIUM': 'yellow',
            'HIGH': 'orange',
            'CRITICAL': 'red'
        }
        return priority_colors.get(obj.priority, 'gray')


class DashboardSerializer(serializers.Serializer):
    """Serializer for Dashboard statistics"""
    
    total_residents = serializers.IntegerField()
    occupied_rooms = serializers.IntegerField()
    available_rooms = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=12, decimal_places=2)
    pending_payments = serializers.IntegerField()
    open_tickets = serializers.IntegerField()
    occupancy_rate = serializers.FloatField()
    
    recent_residents = ResidentSerializer(many=True)
    recent_payments = PaymentSerializer(many=True)
    recent_tickets = MaintenanceTicketSerializer(many=True)