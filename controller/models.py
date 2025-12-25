from controller.database import db
from datetime import datetime

# ---------------------- USER MODEL ---------------------- #
class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), nullable=False, unique=True)
    password = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    address = db.Column(db.String(200))
    pincode = db.Column(db.Integer)
    role = db.Column(db.String(10), default='user')

    bookings = db.relationship('Reservation', backref='user_account')


# ---------------------- PARKING LOT MODEL ---------------------- #
class ParkingLot(db.Model):
    __tablename__ = 'parking_lots'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    address = db.Column(db.String(200))
    pincode = db.Column(db.Integer)
    rate_per_hour = db.Column(db.Float)
    capacity = db.Column(db.Integer)

    spots = db.relationship('ParkingSpot', backref='lot', cascade='all, delete-orphan')

    def available_spots_count(self):
        return sum(1 for spot in self.spots if spot.status == 'A')

    def occupied_spots_count(self):
        return sum(1 for spot in self.spots if spot.status == 'O')

    def first_available_spot(self):
        return next((spot for spot in self.spots if spot.status == 'A'), None)


# ---------------------- PARKING SPOT MODEL ---------------------- #
class ParkingSpot(db.Model):
    __tablename__ = 'parking_spots'

    id = db.Column(db.Integer, primary_key=True)
    lot_id = db.Column(db.Integer, db.ForeignKey('parking_lots.id'))
    status = db.Column(db.String(1), default='A')  # A = Available, O = Occupied

    reservation = db.relationship('Reservation', backref='spot', uselist=False)


# ---------------------- RESERVATION MODEL ---------------------- #
class Reservation(db.Model):
    __tablename__ = 'reservations'

    id = db.Column(db.Integer, primary_key=True)
    spot_id = db.Column(db.Integer, db.ForeignKey('parking_spots.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))

    vehicle_number = db.Column(db.String(20), nullable=False)
    start_time = db.Column(db.DateTime)
    end_time = db.Column(db.DateTime)
    total_cost = db.Column(db.Float)
    status = db.Column(db.String(20), default='Booked')

    def calculate_total(self):
        if not self.start_time or not self.spot or not self.spot.lot:
            return 0.0
        rate = self.spot.lot.rate_per_hour
        end = self.end_time or datetime.now()
        duration_hrs = (end - self.start_time).total_seconds() / 3600
        return round(rate * duration_hrs, 2)

    def location_info(self):
        lot = self.spot.lot if self.spot else None
        return f"{lot.address}, {lot.pincode}" if lot else "Unavailable"

    def spot_status(self):
        return self.spot.status if self.spot else "N/A"

    def display_start_time(self):
        return self.start_time.strftime("%Y-%m-%d %H:%M") if self.start_time else "N/A"

    def display_end_time(self):
        return self.end_time.strftime("%Y-%m-%d %H:%M") if self.end_time else "N/A"

    def duration_in_hours(self):
        if not self.start_time:
            return 0
        end_time = self.end_time or datetime.now()
        return int((end_time - self.start_time).total_seconds() // 3600)
