from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.utils import timezone
from datetime import datetime, timedelta
from .models import User, Doctor, Appointment, DoctorAvailability
from .forms import PatientRegistrationForm, AppointmentForm, ReceptionistAppointmentForm

def home(request):
    return render(request, 'hospital/home.html')

def register(request):
    if request.method == 'POST':
        form = PatientRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful! Welcome to NovaCare Hospital.')
            return redirect('dashboard')
    else:
        form = PatientRegistrationForm()
    return render(request, 'hospital/register.html', {'form': form})

def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password')
    return render(request, 'hospital/login.html')

@login_required
def dashboard(request):
    user = request.user
    context = {'user': user}
    
    if user.role == 'patient':
        appointments = Appointment.objects.filter(patient=user).order_by('-appointment_date')
        context['appointments'] = appointments
        return render(request, 'hospital/patient_dashboard.html', context)
    
    elif user.role == 'doctor':
        doctor = Doctor.objects.get(user=user)
        today = timezone.now().date()
        appointments = Appointment.objects.filter(doctor=doctor, appointment_date__gte=today, status='scheduled')
        context['appointments'] = appointments
        context['doctor'] = doctor
        return render(request, 'hospital/doctor_dashboard.html', context)
    
    elif user.role == 'receptionist':
        today = timezone.now().date()
        appointments = Appointment.objects.filter(appointment_date=today).order_by('appointment_time')
        context['appointments'] = appointments
        return render(request, 'hospital/receptionist_dashboard.html', context)
    
    elif user.role == 'nurse':
        today = timezone.now().date()
        appointments = Appointment.objects.filter(
        appointment_date__gte=today).order_by('appointment_date', 'appointment_time')
        context['appointments'] = appointments
        return render(request, 'hospital/nurse_dashboard.html', context)
    

@login_required
def book_appointment(request):
    if request.method == 'POST':
        form = AppointmentForm(request.POST)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.patient = request.user
            appointment.created_by = request.user
            
            existing = Appointment.objects.filter(
                doctor=appointment.doctor,
                appointment_date=appointment.appointment_date,
                appointment_time=appointment.appointment_time,
                status='scheduled'
            ).exists()
            
            if existing:
                messages.error(request, 'This time slot is already booked. Please choose another time.')
            else:
                appointment.save()
                messages.success(request, 'Appointment booked successfully!')
                return redirect('dashboard')
    else:
        form = AppointmentForm()
    
    doctors = Doctor.objects.all()
    return render(request, 'hospital/book_appointment.html', {'form': form, 'doctors': doctors})

@login_required
def cancel_appointment(request, appointment_id):
    appointment = get_object_or_404(Appointment, id=appointment_id)
    
    if request.user == appointment.patient or request.user.role in ['receptionist', 'doctor']:
        appointment.status = 'cancelled'
        appointment.save()
        messages.success(request, 'Appointment cancelled successfully.')
    else:
        messages.error(request, 'You do not have permission to cancel this appointment.')
    
    return redirect('dashboard')

@login_required
def reschedule_appointment(request, appointment_id):
    appointment = get_object_or_404(Appointment, id=appointment_id)
    
    if request.user != appointment.patient:
        messages.error(request, 'You can only reschedule your own appointments.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = AppointmentForm(request.POST, instance=appointment)
        if form.is_valid():
            form.save()
            messages.success(request, 'Appointment rescheduled successfully!')
            return redirect('dashboard')
    else:
        form = AppointmentForm(instance=appointment)
    
    return render(request, 'hospital/reschedule_appointment.html', {'form': form, 'appointment': appointment})

@login_required
def doctor_availability(request):
    doctors = Doctor.objects.all()
    selected_doctor = None
    availabilities = []
    
    if request.GET.get('doctor_id'):
        selected_doctor = get_object_or_404(Doctor, pk=request.GET.get('doctor_id'))
        availabilities = DoctorAvailability.objects.filter(
            doctor=selected_doctor,
            date__gte=timezone.now().date(),
            is_available=True
        ).order_by('date', 'start_time')
    
    return render(request, 'hospital/doctor_availability.html', {
        'doctors': doctors,
        'selected_doctor': selected_doctor,
        'availabilities': availabilities
    })

@login_required
def receptionist_book_appointment(request):
    if request.user.role != 'receptionist':
        messages.error(request, 'Access denied. Receptionist access only.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = ReceptionistAppointmentForm(request.POST)
        if form.is_valid():
            patient_username = form.cleaned_data['patient_username']
            try:
                patient = User.objects.get(username=patient_username, role='patient')
                appointment = form.save(commit=False)
                appointment.patient = patient
                appointment.created_by = request.user
                appointment.save()
                messages.success(request, f'Appointment booked for {patient.get_full_name()}')
                return redirect('dashboard')
            except User.DoesNotExist:
                messages.error(request, 'Patient not found. Please check the username.')
    else:
        form = ReceptionistAppointmentForm()
    
    doctors = Doctor.objects.all()
    return render(request, 'hospital/receptionist_book.html', {'form': form, 'doctors': doctors})

@login_required
def user_logout(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('home')

