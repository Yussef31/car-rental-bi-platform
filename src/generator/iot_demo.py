# demo_iot_batch.py - FINAL GPS-COHERENT VERSION
# -------------------------------------------------------------------
# Génère des données IoT cohérentes avec GPS synchronisé à la vitesse
# -------------------------------------------------------------------

import random
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text

# =========================
# Configuration
# =========================

engine = create_engine(
    "oracle+oracledb://",
    connect_args={"user": "raw_layer", "password": "Raw#123", "dsn": "localhost:1521/XEPDB1"},
    pool_pre_ping=True,
)

IOT_INTERVAL_SECONDS = 30
BATCH_SIZE = 500
REFUEL_THRESHOLD_KM = 75
REFUEL_MIN_FUEL = 15.0

CATEGORY_SPEED_PROFILES = {
    "ECONOMY": {"city": (20, 60), "highway": (60, 110), "max": 120},
    "SUV": {"city": (25, 65), "highway": (70, 120), "max": 130},
    "LUXURY": {"city": (30, 70), "highway": (80, 150), "max": 180},
    "VAN": {"city": (20, 55), "highway": (60, 100), "max": 110},
    "ELECTRIC": {"city": (25, 65), "highway": (70, 130), "max": 140},
}

CITY_COORDS = {
    "CASABLANCA": (33.5731, -7.5898),
    "RABAT": (34.0209, -6.8416),
    "MARRAKECH": (31.6295, -7.9811),
    "TANGER": (35.7595, -5.8340),
    "AGADIR": (30.4278, -9.5981),
}

# =========================
# Utils
# =========================

def log(msg: str):
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)

def df_norm(df):
    df.columns = [c.upper().strip() for c in df.columns]
    return df

def get_city_coords(city_name):
    for city, coords in CITY_COORDS.items():
        if city.lower() in city_name.lower():
            return coords
    return (33.0, -7.0)

# =========================
# GPS & Driving Simulation - FINAL FIX
# =========================

class GPSRoute:
    def __init__(self, start_lat, start_lon, end_lat, end_lon):
        self.start_lat = start_lat
        self.start_lon = start_lon
        self.end_lat = end_lat
        self.end_lon = end_lon
        self.current_lat = start_lat
        self.current_lon = start_lon
        
        # Calculate bearing (direction) from start to end
        self.bearing = self._calculate_bearing(start_lat, start_lon, end_lat, end_lon)
    
    def _calculate_bearing(self, lat1, lon1, lat2, lon2):
        """Calculate bearing between two points in radians"""
        lat1_rad = np.radians(lat1)
        lat2_rad = np.radians(lat2)
        delta_lon = np.radians(lon2 - lon1)
        
        x = np.sin(delta_lon) * np.cos(lat2_rad)
        y = np.cos(lat1_rad) * np.sin(lat2_rad) - np.sin(lat1_rad) * np.cos(lat2_rad) * np.cos(delta_lon)
        
        bearing = np.arctan2(x, y)
        return bearing
    
    def _move_by_distance(self, lat, lon, distance_km, bearing):
        """Move from a point by distance in a direction"""
        R = 6371.0  # Earth radius in km
        
        lat_rad = np.radians(lat)
        
        # Calculate new latitude
        new_lat_rad = np.arcsin(
            np.sin(lat_rad) * np.cos(distance_km / R) +
            np.cos(lat_rad) * np.sin(distance_km / R) * np.cos(bearing)
        )
        
        # Calculate new longitude
        new_lon_rad = np.radians(lon) + np.arctan2(
            np.sin(bearing) * np.sin(distance_km / R) * np.cos(lat_rad),
            np.cos(distance_km / R) - np.sin(lat_rad) * np.sin(new_lat_rad)
        )
        
        return np.degrees(new_lat_rad), np.degrees(new_lon_rad)
    
    def update_position(self, speed_kmh, time_interval_seconds):
        """
        Update GPS position based on actual speed and time
        Guarantees GPS movement proportional to speed
        Returns: (latitude, longitude)
        """
        if speed_kmh < 0.1:  # Vehicle not moving
            return self.current_lat, self.current_lon
        
        # Calculate distance traveled in this interval (in km)
        distance_km = (speed_kmh * time_interval_seconds) / 3600.0
        
        # Move current position by this distance in the bearing direction
        self.current_lat, self.current_lon = self._move_by_distance(
            self.current_lat, self.current_lon, distance_km, self.bearing
        )
        
        # Return with high precision (8 decimals = 1.1mm precision)
        return round(self.current_lat, 8), round(self.current_lon, 8)


class DrivingSimulator:
    def __init__(self, category_name, start_lat, start_lon, end_lat, end_lon):
        self.category_name = category_name.upper()
        self.speed_profile = CATEGORY_SPEED_PROFILES.get(self.category_name, CATEGORY_SPEED_PROFILES["ECONOMY"])
        self.current_speed = 0.0
        self.route = GPSRoute(start_lat, start_lon, end_lat, end_lon)

    def next_state(self, timestamp, time_interval_seconds):
        """Generate next state with GPS synchronized to speed"""
        hour = timestamp.hour
        if 0 <= hour < 7 or 14 <= hour < 16 or 20 <= hour < 22:
            self.current_speed = 0.0
            event_type = "IDLE"
        else:
            if random.random() < 0.15:
                self.current_speed = random.uniform(5, 20)
            else:
                context = "highway" if random.random() < 0.2 else "city_normal"
                target_speed = random.uniform(*self.speed_profile[context if context != "city_normal" else "city"])
                self.current_speed = max(0, target_speed + np.random.normal(0, 3))
            event_type = "DRIVING"
        
        # GPS moves proportionally to speed
        lat, lon = self.route.update_position(self.current_speed, time_interval_seconds)
        
        return self.current_speed, event_type, lat, lon

# =========================
# Sensors
# =========================

def generate_sensor_data(speed, odometer_delta, last_fuel, event_type, refuel_distance):
    base_rate = 0.18
    speed_factor = 1 + ((speed / 100) ** 2)
    fuel_burn = odometer_delta * base_rate * speed_factor
    fuel_level = max(last_fuel - fuel_burn, 0)
    
    if refuel_distance >= REFUEL_THRESHOLD_KM and fuel_level < REFUEL_MIN_FUEL:
        fuel_level = min(100.0, fuel_level + random.uniform(60, 85))
        event_type = "REFUEL"
        refuel_distance = 0
    
    engine_temp = random.uniform(40, 60) if speed < 0.1 else random.uniform(90, 105)
    if event_type in ["HARSH_BRAKE", "RAPID_ACCEL"]:
        engine_temp += random.uniform(5, 15)
    
    battery = random.uniform(12.2, 12.6) if speed < 0.1 else random.uniform(13.5, 14.5)
    
    return round(fuel_level, 2), round(battery, 2), round(min(engine_temp, 120), 2), event_type, refuel_distance

def compute_acceleration_ms2(prev_speed_kmh: float, curr_speed_kmh: float, dt_seconds: float) -> float:
    if dt_seconds <= 0:
        return 0.0
    dv_ms = (curr_speed_kmh - prev_speed_kmh) / 3.6
    return round(dv_ms / dt_seconds, 3)

def estimate_brake_pressure_bar(acc_ms2: float, speed_kmh: float, event_type: str) -> float:
    if speed_kmh <= 0.1 and abs(acc_ms2) < 0.02:
        return 0.0
    
    decel = max(0.0, -acc_ms2)
    base = 12.0 * decel + 0.05 * max(0.0, speed_kmh)
    bonus = 10.0 if event_type == "HARSH_BRAKE" else (-base if event_type == "IDLE" else 0.0)
    
    noise = np.random.normal(0, 1.0)
    pressure = max(0.0, min(100.0, base + bonus + noise))
    return round(pressure, 2)

def validate_telemetry_record(record, prev_record):
    issues = []
    if prev_record and record['ODOMETER_KM'] < prev_record['ODOMETER_KM']:
        issues.append(f"Odometer decreased")
    if not (0 <= record['FUEL_LEVEL_PCT'] <= 100):
        issues.append(f"Invalid fuel level")
    if record['EVENT_TYPE'] == 'IDLE' and record['SPEED_KMH'] > 1.0:
        issues.append(f"IDLE with speed")
    if not (-90 <= record['LATITUDE'] <= 90) or not (-180 <= record['LONGITUDE'] <= 180):
        issues.append(f"Invalid coordinates")
    return issues

# =========================
# Database Operations
# =========================

def check_table_exists():
    query = "SELECT COUNT(*) AS CNT FROM USER_TABLES WHERE TABLE_NAME = 'IOT_TELEMETRY'"
    with engine.begin() as conn:
        result = pd.read_sql(text(query), conn)
        result = df_norm(result)
        return int(result.iloc[0]['CNT']) > 0

def truncate_iot_table():
    with engine.begin() as conn:
        try:
            conn.execute(text("TRUNCATE TABLE IOT_TELEMETRY"))
            log("🧹 Table IOT_TELEMETRY vidée")
        except Exception as e:
            log(f"⚠️ Truncate failed, trying DELETE: {e}")
            deleted = conn.execute(text("DELETE FROM IOT_TELEMETRY")).rowcount
            log(f"🧽 Deleted {deleted} records")

def get_active_rentals():
    query = """
    SELECT r.RENTAL_ID, r.CAR_ID, r.START_AT, r.DUE_AT, r.START_ODOMETER,
           c.DEVICE_ID, cat.CATEGORY_NAME, b.CITY
    FROM RENTALS r
    JOIN CARS c ON r.CAR_ID = c.CAR_ID
    JOIN CAR_CATEGORIES cat ON c.CATEGORY_ID = cat.CATEGORY_ID
    JOIN BRANCHES b ON r.BRANCH_ID = b.BRANCH_ID
    WHERE r.STATUS = 'ACTIVE' AND c.DEVICE_ID IS NOT NULL
    ORDER BY r.RENTAL_ID
    """
    with engine.begin() as conn:
        df = pd.read_sql(text(query), conn)
        if df.empty:
            return df
        df = df_norm(df)
        if "DEVICE_ID" in df.columns:
            df = df[df["DEVICE_ID"].notna()]
        return df

def insert_batch_to_db(records_batch):
    if not records_batch:
        return
    
    with engine.begin() as conn:
        raw_conn = conn.connection
        cursor = raw_conn.cursor()
        
        data = [
            (r['DEVICE_ID'], r['CAR_ID'], r['RENTAL_ID'], r['TIMESTAMP'],
             r['LATITUDE'], r['LONGITUDE'], r['SPEED_KMH'], r['ACCELERATION_MS2'],
             r['BRAKE_PRESSURE_BAR'], r['FUEL_LEVEL_PCT'], r['BATTERY_VOLTAGE'],
             r['ENGINE_TEMP_C'], r['ODOMETER_KM'], r['EVENT_TYPE'], r['CREATED_AT'])
            for r in records_batch
        ]
        
        sql = """
        INSERT INTO IOT_TELEMETRY (
            DEVICE_ID, CAR_ID, RENTAL_ID, TIMESTAMP, LATITUDE, LONGITUDE, SPEED_KMH, 
            ACCELERATION_MS2, BRAKE_PRESSURE_BAR, FUEL_LEVEL_PCT, BATTERY_VOLTAGE,
            ENGINE_TEMP_C, ODOMETER_KM, EVENT_TYPE, CREATED_AT
        ) VALUES (:1, :2, :3, :4, :5, :6, :7, :8, :9, :10, :11, :12, :13, :14, :15)
        """
        cursor.executemany(sql, data)
        cursor.close()

# =========================
# IoT Generation
# =========================

def generate_iot_batch(rental_id, car_id, device_id, category_name,
                       start_time, end_time, start_odo, branch_lat, branch_lon):
    rental_seed = rental_id * 1000 + car_id
    random.seed(rental_seed)
    np.random.seed(rental_seed)
    
    duration_seconds = max(0, (end_time - start_time).total_seconds())
    num_readings = max(2, int(duration_seconds / IOT_INTERVAL_SECONDS))
    
    destination_offset_lat = random.uniform(-0.3, 0.3)
    destination_offset_lon = random.uniform(-0.3, 0.3)
    end_lat = branch_lat + destination_offset_lat
    end_lon = branch_lon + destination_offset_lon

    simulator = DrivingSimulator(category_name, branch_lat, branch_lon, end_lat, end_lon)
    records = []
    created_at = datetime.now()

    last_fuel = round(random.uniform(30, 50), 2)
    refuel_distance = 0
    prev_speed = 0.0
    prev_odo = float(start_odo)

    records.append({
        "DEVICE_ID": device_id, "CAR_ID": car_id, "RENTAL_ID": rental_id,
        "TIMESTAMP": start_time, "LATITUDE": branch_lat, "LONGITUDE": branch_lon,
        "SPEED_KMH": 0.0, "ACCELERATION_MS2": 0.0, "BRAKE_PRESSURE_BAR": 0.0,
        "FUEL_LEVEL_PCT": last_fuel, "BATTERY_VOLTAGE": 12.6,
        "ENGINE_TEMP_C": round(random.uniform(20, 35), 2),
        "ODOMETER_KM": prev_odo, "EVENT_TYPE": "ENGINE_START", "CREATED_AT": created_at
    })

    for i in range(1, num_readings - 1):
        timestamp = start_time + timedelta(seconds=i * IOT_INTERVAL_SECONDS)
        curr_speed, event_type, lat, lon = simulator.next_state(timestamp, IOT_INTERVAL_SECONDS)
        
        if curr_speed > 0.1:
            odometer_delta = (curr_speed * IOT_INTERVAL_SECONDS / 3600)
            odometer = prev_odo + odometer_delta
        else:
            odometer_delta = 0
            odometer = prev_odo
        
        refuel_distance += odometer_delta
        fuel, battery, temp, event_type, refuel_distance = generate_sensor_data(
            curr_speed, odometer_delta, last_fuel, event_type, refuel_distance
        )
        
        acceleration_ms2 = compute_acceleration_ms2(prev_speed, curr_speed, IOT_INTERVAL_SECONDS)
        brake_pressure_bar = estimate_brake_pressure_bar(acceleration_ms2, curr_speed, event_type)

        new_record = {
            "DEVICE_ID": device_id, "CAR_ID": car_id, "RENTAL_ID": rental_id,
            "TIMESTAMP": timestamp, "LATITUDE": lat, "LONGITUDE": lon,
            "SPEED_KMH": round(curr_speed, 2), "ACCELERATION_MS2": acceleration_ms2,
            "BRAKE_PRESSURE_BAR": brake_pressure_bar, "FUEL_LEVEL_PCT": fuel,
            "BATTERY_VOLTAGE": battery, "ENGINE_TEMP_C": temp,
            "ODOMETER_KM": round(odometer, 2), "EVENT_TYPE": event_type, "CREATED_AT": created_at
        }
        
        records.append(new_record)
        prev_speed = curr_speed
        prev_odo = odometer
        last_fuel = fuel

    acceleration_ms2_stop = compute_acceleration_ms2(prev_speed, 0.0, IOT_INTERVAL_SECONDS)
    brake_pressure_bar_stop = max(0.0, round(estimate_brake_pressure_bar(acceleration_ms2_stop, 0.0, "IDLE"), 2))

    records.append({
        "DEVICE_ID": device_id, "CAR_ID": car_id, "RENTAL_ID": rental_id,
        "TIMESTAMP": end_time, "LATITUDE": branch_lat, "LONGITUDE": branch_lon,
        "SPEED_KMH": 0.0, "ACCELERATION_MS2": acceleration_ms2_stop,
        "BRAKE_PRESSURE_BAR": brake_pressure_bar_stop, "FUEL_LEVEL_PCT": last_fuel,
        "BATTERY_VOLTAGE": 12.4, "ENGINE_TEMP_C": round(random.uniform(60, 80), 2),
        "ODOMETER_KM": round(prev_odo, 2), "EVENT_TYPE": "ENGINE_STOP", "CREATED_AT": created_at
    })

    return records

# =========================
# CSV Export
# =========================

def export_to_csv(all_records, rentals_df):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    try:
        if all_records:
            df_telemetry = pd.DataFrame(all_records)
            csv_file = f"iot_telemetry_data_{timestamp}.csv"
            df_telemetry.to_csv(csv_file, index=False)
            log(f"📁 Exported: {csv_file}")
        
        summary_data = []
        for rental_id in df_telemetry['RENTAL_ID'].unique():
            rental_records = df_telemetry[df_telemetry['RENTAL_ID'] == rental_id]
            summary_data.append({
                'RENTAL_ID': rental_id, 'TOTAL_RECORDS': len(rental_records),
                'START_TIME': rental_records['TIMESTAMP'].min(),
                'END_TIME': rental_records['TIMESTAMP'].max(),
                'DISTANCE_KM': rental_records['ODOMETER_KM'].max() - rental_records['ODOMETER_KM'].min(),
                'AVG_SPEED': rental_records['SPEED_KMH'].mean(),
                'MAX_SPEED': rental_records['SPEED_KMH'].max(),
                'REFUEL_COUNT': len(rental_records[rental_records['EVENT_TYPE'] == 'REFUEL'])
            })
        
        df_summary = pd.DataFrame(summary_data)
        csv_file = f"iot_telemetry_summary_{timestamp}.csv"
        df_summary.to_csv(csv_file, index=False)
        log(f"📁 Exported: {csv_file}")
        
        return True
    except Exception as e:
        log(f"❌ Error exporting CSV: {e}")
        return False

# =========================
# Main
# =========================

def main():
    print("\n" + "=" * 70)
    print("🚀 BATCH IoT GENERATION - FINAL GPS-COHERENT VERSION")
    print("=" * 70)

    if not check_table_exists():
        log("❌ Table IOT_TELEMETRY n'existe pas!")
        return

    log("✅ Table IOT_TELEMETRY trouvée")
    truncate_iot_table()

    log("📊 Fetching ACTIVE rentals...")
    rentals = get_active_rentals()

    if rentals.empty:
        log("❌ No ACTIVE rentals found")
        return

    log(f"✅ Found {len(rentals)} active rental(s)\n")

    total_records = 0
    all_records = []

    for idx, rental in rentals.iterrows():
        try:
            rental_id = int(rental["RENTAL_ID"])
            car_id = int(rental["CAR_ID"])
            device_id = int(rental["DEVICE_ID"]) if pd.notna(rental["DEVICE_ID"]) else None
            
            if device_id is None:
                continue

            category = str(rental["CATEGORY_NAME"])
            start_time = rental["START_AT"]
            end_time = rental["DUE_AT"]
            start_odo = int(rental["START_ODOMETER"])
            city = str(rental["CITY"])
            lat, lon = get_city_coords(city)

            duration_hours = (end_time - start_time).total_seconds() / 3600
            log(f"🚗 Rental #{rental_id} | {category} | {duration_hours:.1f}h | {city}")

            records = generate_iot_batch(rental_id, car_id, device_id, category,
                                         start_time, end_time, start_odo, lat, lon)

            all_records.extend(records)
            total_records += len(records)
            log(f"   ✅ Generated {len(records)} records | Total: {total_records}")

            if len(all_records) >= BATCH_SIZE:
                log(f"   💾 Inserting batch of {len(all_records)} records...")
                insert_batch_to_db(all_records)
                all_records = []

        except Exception as e:
            log(f"❌ Error: {e}")
            continue

    if all_records:
        log(f"💾 Inserting final batch of {len(all_records)} records...")
        insert_batch_to_db(all_records)

    print("\n" + "=" * 70)
    log("🎉 COMPLETED!")
    print(f"📊 Total Records: {total_records}")
    print("=" * 70 + "\n")

    with engine.begin() as conn:
        count = pd.read_sql(text("SELECT COUNT(*) AS CNT FROM IOT_TELEMETRY"), conn)
        count = df_norm(count)
        log(f"✅ Verification: {int(count.iloc[0]['CNT'])} records in database")
        
        log("\n📥 Fetching data for CSV export...")
        all_data = pd.read_sql(text("SELECT * FROM IOT_TELEMETRY ORDER BY RENTAL_ID, TIMESTAMP"), conn)
        all_data = df_norm(all_data)
        
        log("📁 Exporting to CSV files...")
        export_to_csv(all_data.to_dict('records'), rentals)
    
    print("\n📁 CSV files created in current directory")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("⏹️ Interrupted")
    except Exception as e:
        log(f"❌ Error: {e}")
        raise
