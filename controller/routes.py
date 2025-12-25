# controller/routes.py

from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from controller.models import *

from datetime import datetime
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

main_bp = Blueprint('main', __name__)

# ---------------------- HOME / DASHBOARD ---------------------- #
@main_bp.route('/')
def home():
    current_user_email = session.get('email')
    lots = ParkingLot.query.all()
    user = User.query.filter_by(email=current_user_email).first() if current_user_email else None
    past_reservations = Reservation.query.filter_by(user_id=user.id).order_by(Reservation.start_time.desc()) if user else None

    context = {
        'title': 'Dashboard',
        'message': 'Welcome to Smart Parking Portal',
        'name': user.name if user else None,
        'lots': lots,
        'reservations': past_reservations,
        'all_reservations': Reservation.query.all(),
        'current_time': datetime.now().strftime("%Y-%m-%d %H:%M")
    }
    return render_template('home.html', context=context)

# ---------------------- USER LIST (ADMIN ONLY) ---------------------- #
@main_bp.route('/members')
def view_users():
    if session.get('role') != 'admin':
        flash('Access denied.', 'danger')
        return redirect(url_for('main.home'))

    users = User.query.filter_by(role='user').all()
    return render_template('users.html', context={'title': 'User List', 'users': users})

# ---------------------- CREATE LOT ---------------------- #
@main_bp.route('/create_lot', methods=['GET', 'POST'])
def add_parking_lot():
    if session.get('role') != 'admin':
        flash('Permission denied.', 'danger')
        return redirect(url_for('main.home'))

    if request.method == 'POST':
        lot_name = request.form.get('lotname')
        address = request.form.get('address')
        pincode = request.form.get('pincode')
        rate = float(request.form.get('price'))
        capacity = int(request.form.get('maxspots'))

        new_lot = ParkingLot(name=lot_name, address=address, pincode=pincode, rate_per_hour=rate, capacity=capacity)
        db.session.add(new_lot)
        db.session.commit()

        for _ in range(capacity):
            db.session.add(ParkingSpot(lot_id=new_lot.id, status='A'))
        db.session.commit()

        flash('Parking lot successfully created.', 'success')
        return redirect(url_for('main.home'))

    return render_template('add_parking_lot.html', title='Create New Lot')

# ---------------------- VIEW LOTS (ADMIN ONLY) ---------------------- #
@main_bp.route('/lots')
def list_parking_lots():
    if session.get('role') != 'admin':
        flash('Access restricted.', 'danger')
        return redirect(url_for('main.home'))

    all_lots = ParkingLot.query.all()
    return render_template('parking_lot.html', context={'title': 'All Lots', 'lots': all_lots})

# ---------------------- MODIFY LOT ---------------------- #
@main_bp.route('/modify_lot/<int:lot_id>', methods=['GET', 'POST'])
def update_parking_lot(lot_id):
    if session.get('role') != 'admin':
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('main.home'))

    lot = ParkingLot.query.get_or_404(lot_id)

    if request.method == 'POST':
        lot.name = request.form['lotname']
        lot.address = request.form['address']
        lot.pincode = request.form['pincode']
        lot.rate_per_hour = float(request.form['price'])

        new_capacity = int(request.form['maxspots'])
        capacity_diff = new_capacity - lot.capacity

        if capacity_diff < 0:
            for spot in lot.spots[new_capacity:]:
                if spot.status == 'A':
                    db.session.delete(spot)
        elif capacity_diff > 0:
            for _ in range(capacity_diff):
                db.session.add(ParkingSpot(lot_id=lot.id, status='A'))

        lot.capacity = new_capacity
        db.session.commit()
        flash('Parking lot details updated.', 'success')
        return redirect(url_for('main.home'))

    return render_template('home.html', lot=lot)

# ---------------------- DELETE LOT ---------------------- #
@main_bp.route('/remove_lot/<int:lot_id>', methods=['POST'])
def delete_parking_lot(lot_id):
    if session.get('role') != 'admin':
        flash('Not allowed.', 'danger')
        return redirect(url_for('main.home'))

    lot = ParkingLot.query.get_or_404(lot_id)

    if lot.occupied_spots_count() == 0:
        db.session.delete(lot)
        db.session.commit()
        flash('Parking lot deleted successfully.', 'success')
    else:
        flash('Cannot delete a lot with active reservations.', 'danger')

    return redirect(url_for('main.home'))

# ---------------------- RELEASE PARKING SPOT ---------------------- #
@main_bp.route('/release_spot/<int:reservation_id>', methods=['POST'])
def free_up_spot(reservation_id):
    reservation = Reservation.query.get_or_404(reservation_id)
    new_status = request.form.get('status')

    if new_status == 'A':
        reservation.spot.status = 'A'
        reservation.end_time = datetime.now()
        reservation.total_cost = reservation.calculate_total()
        reservation.status = 'Parked Out'
        flash('Spot successfully released.', 'success')
    else:
        reservation.spot.status = 'O'
        reservation.total_cost = None
        reservation.status = 'Occupied'
        flash('Spot marked as occupied.', 'success')

    db.session.commit()
    return redirect(url_for('main.home'))

# ---------------------- USER STATISTICS ---------------------- #
@main_bp.route('/user/stats')
def generate_user_stats():
    current_user_email = session.get('email')
    user = User.query.filter_by(email=current_user_email).first()

    if not user:
        flash('User not found.', 'danger')
        return redirect(url_for('main.home'))

    reservations = Reservation.query.filter_by(user_id=user.id).all()
    costs = [res.calculate_total() for res in reservations]

    plt.figure()
    plt.hist(costs, bins=10, color='skyblue', alpha=0.8)
    plt.title('Your Reservation Cost Distribution')
    plt.xlabel('Cost')
    plt.ylabel('Frequency')
    plt.grid(axis='y', linestyle='--', alpha=0.6)

    image_file = f'static/histogram_user_{user.id}.png'
    plt.savefig(image_file)
    plt.close()

    context = {
        'title': 'Usage Summary',
        'user': user,
        'reservations': reservations,
        'histogram_image': image_file
    }
    return render_template('user_summary.html', context=context)
@main_bp.route('/book_spot/<int:lot_id>', methods=['POST'])
def book_spot(lot_id):
    if request.method != 'POST':
        flash('Invalid request type.', 'danger')
        return redirect(url_for('main.home'))

    spot_id = request.form.get('spot_id')
    vehicle_number = request.form.get('vehicle_number')
    user_email = session.get('email')

    if not user_email:
        flash('Please log in to reserve a parking spot.', 'warning')
        return redirect(url_for('main.home'))

    user = User.query.filter_by(email=user_email).first()
    if not user:
        flash('Unable to locate user account.', 'danger')
        return redirect(url_for('main.home'))

    spot = ParkingSpot.query.get(spot_id)
    if not spot:
        flash('Selected parking spot does not exist.', 'danger')
        return redirect(url_for('main.home'))

    if spot.status == 'B':
        flash('Sorry, this parking spot is already reserved.', 'info')
        return redirect(url_for('main.home'))

    # Update spot status and create reservation record
    spot.status = 'B'
    reservation = Reservation(
        spot_id=spot.id,
        user_id=user.id,
        vehicle_number=vehicle_number,
        start_time=datetime.now()
    )

    db.session.add(reservation)
    db.session.commit()

    flash('Your parking spot has been successfully reserved!', 'success')
    return redirect(url_for('main.home'))
@main_bp.route('/modify_status/<int:reservation_id>', methods=['POST'])
def modify_status(reservation_id):
    Status = request.form.get('status')
    reservation = Reservation.query.get_or_404(reservation_id)

    if Status == 'A':
        reservation.status = "Parked Out"
    else:
        reservation.status = "Occupied"

    reservation.spot.status = Status
    db.session.commit()  # <-- Use safe commit

    return redirect(url_for('main.home'))
