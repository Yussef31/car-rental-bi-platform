# generate_1000_rentals_csv_schema_matched.py
# -------------------------------------------------------------------
# Generate 1000 realistic car rental CSV files
# PERFECTLY MATCHED TO raw.sql SCHEMA
# -------------------------------------------------------------------

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

OUTPUT_DIR = Path("rental_data_csv")
OUTPUT_DIR.mkdir(exist_ok=True)

NUM_RENTALS = 1000
NUM_CUSTOMERS = 500
NUM_CARS = 120
SIMULATION_START_DATE = datetime.now() - timedelta(days=180)
SIMULATION_END_DATE = datetime.now()

random.seed(42)

# ===================================================================
# STATIC DATA
# ===================================================================

BRANCHES = [
    {"id": 1, "name": "Casablanca HQ", "city": "Casablanca", "address": "123 Boulevard Mohammed V", "phone": "+212522123456", "lat": 33.5731, "lon": -7.5898},
    {"id": 2, "name": "Rabat Agdal", "city": "Rabat", "address": "45 Avenue Allal Ben Abdellah, Agdal", "phone": "+212537123457", "lat": 34.0209, "lon": -6.8416},
    {"id": 3, "name": "Marrakech Gueliz", "city": "Marrakech", "address": "78 Boulevard Mohammed Zerktouni", "phone": "+212524123458", "lat": 31.6295, "lon": -7.9811},
    {"id": 4, "name": "Tanger Downtown", "city": "Tanger", "address": "90 Avenue des FAR", "phone": "+212539123459", "lat": 35.7595, "lon": -5.8340},
    {"id": 5, "name": "Agadir Plage", "city": "Agadir", "address": "12 Promenade de la Plage", "phone": "+212528123460", "lat": 30.4278, "lon": -9.5981},
]

CATEGORIES = [
    {"id": 1, "name": "Economy"},
    {"id": 2, "name": "SUV"},
    {"id": 3, "name": "Luxury"},
    {"id": 4, "name": "Van"},
    {"id": 5, "name": "Electric"},
]

CATEGORY_RATES = {1: 50, 2: 90, 3: 150, 4: 120, 5: 80}

CAR_INVENTORY = {
    1: [("Dacia", "Logan"), ("Dacia", "Sandero"), ("Renault", "Clio"), ("Peugeot", "208")],
    2: [("Dacia", "Duster"), ("Renault", "Kadjar"), ("Peugeot", "3008"), ("Toyota", "RAV4")],
    3: [("Mercedes-Benz", "C-Class"), ("BMW", "Series 3"), ("Audi", "A4"), ("Volvo", "S60")],
    4: [("Renault", "Trafic"), ("Peugeot", "Expert"), ("Citroen", "Jumpy"), ("Mercedes-Benz", "Vito")],
    5: [("Renault", "Zoe"), ("Nissan", "Leaf"), ("BMW", "i3"), ("Tesla", "Model 3")]
}

COLORS = ["Blanc", "Noir", "Gris", "Argent", "Bleu", "Rouge"]

MOROCCAN_FIRST_NAMES = [
    "Mohammed", "Ahmed", "Fatima", "Youssef", "Amina", "Hassan", "Khadija",
    "Omar", "Sara", "Khalid", "Nadia", "Rachid", "Samira", "Karim", "Laila",
    "Mehdi", "Zineb", "Said", "Malika", "Amine", "Hafsa", "Hamza", "Salma"
]

MOROCCAN_LAST_NAMES = [
    "Alami", "Benali", "Bennani", "Berrada", "Cherkaoui", "Drissi",
    "El Amrani", "El Fassi", "Haddad", "Idrissi", "Kabbaj", "Mernissi"
]

# ===================================================================
# HELPER FUNCTIONS
# ===================================================================

def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")

def generate_vin():
    """Generate realistic VIN (17 characters)"""
    letters = "ABCDEFGHJKLMNPRSTUVWXYZ"
    digits = "0123456789"
    # Real VIN format: WMI (3) + VDS (6) + VIS (8)
    return ''.join([
        random.choice(letters) for _ in range(3)
    ]) + ''.join([
        random.choice(letters + digits) for _ in range(14)
    ])

def generate_license_plate():
    return f"{random.randint(10000, 99999)}-{random.choice('ABCDEFGHKL')}-{random.randint(10, 99)}"

def generate_phone():
    return f"+212{random.choice(['06', '07'])}{random.randint(10000000, 99999999)}"

def generate_cin():
    return f"CIN{random.choice('ABCEFGHKL')}{random.randint(100000, 999999)}"

# ===================================================================
# 1. GENERATE BRANCHES (matches schema exactly)
# ===================================================================
def generate_branches_csv():
    log("Writing BRANCHES.csv...")
    
    with open(OUTPUT_DIR / "BRANCHES.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "BRANCH_ID", "BRANCH_NAME", "CITY", "PHONE", "ADDRESS", "CREATED_AT"
        ])
        writer.writeheader()
        
        for branch in BRANCHES:
            writer.writerow({
                "BRANCH_ID": branch["id"],
                "BRANCH_NAME": branch["name"],
                "CITY": branch["city"],
                "PHONE": branch["phone"],
                "ADDRESS": branch["address"],
                "CREATED_AT": datetime.now().isoformat()
            })
    
    log(f"✅ Generated {len(BRANCHES)} branches")

# ===================================================================
# 2. GENERATE CAR_CATEGORIES (matches schema exactly)
# ===================================================================
def generate_categories_csv():
    log("Writing CAR_CATEGORIES.csv...")
    
    with open(OUTPUT_DIR / "CAR_CATEGORIES.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["CATEGORY_ID", "CATEGORY_NAME", "CREATED_AT"])
        writer.writeheader()
        
        for cat in CATEGORIES:
            writer.writerow({
                "CATEGORY_ID": cat["id"],
                "CATEGORY_NAME": cat["name"],
                "CREATED_AT": datetime.now().isoformat()
            })
    
    log(f"✅ Generated {len(CATEGORIES)} categories")

# ===================================================================
# 3. GENERATE MANAGERS
# ===================================================================
def generate_managers():
    log("Generating managers...")
    managers = []
    manager_id = 1
    
    for branch in BRANCHES:
        num_managers = random.randint(2, 3)
        for _ in range(num_managers):
            first = random.choice(MOROCCAN_FIRST_NAMES)
            last = random.choice(MOROCCAN_LAST_NAMES)
            managers.append({
                "MANAGER_ID": manager_id,
                "BRANCH_ID": branch["id"],
                "FIRST_NAME": first,
                "LAST_NAME": last,
                "EMAIL": f"{first.lower()}.{last.lower()}{manager_id}@carrental.ma",
                "PHONE": generate_phone(),
                "CREATED_AT": datetime.now().isoformat()
            })
            manager_id += 1
    
    with open(OUTPUT_DIR / "MANAGERS.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=managers[0].keys())
        writer.writeheader()
        writer.writerows(managers)
    
    log(f"✅ Generated {len(managers)} managers")
    return managers

# ===================================================================
# 4. GENERATE CARS & IOT_DEVICES (with VIN)
# ===================================================================
def generate_cars_and_devices():
    log("Generating cars and IoT devices...")
    cars = []
    devices = []
    car_id = 1
    device_id = 1
    
    cars_per_branch = NUM_CARS // len(BRANCHES)
    
    for branch in BRANCHES:
        for _ in range(cars_per_branch):
            category = random.choice(CATEGORIES)
            make, model = random.choice(CAR_INVENTORY[category["id"]])
            
            has_device = random.random() < 0.8
            device_id_value = device_id if has_device else ""  # Empty string for NULL in CSV
            
            cars.append({
                "CAR_ID": car_id,
                "BRANCH_ID": branch["id"],
                "CATEGORY_ID": category["id"],
                "DEVICE_ID": device_id_value,
                "MAKE": make,
                "MODEL": model,
                "YEAR": random.randint(2019, 2025),
                "VIN": generate_vin(),  # Added VIN
                "LICENSE_PLATE": generate_license_plate(),
                "COLOR": random.choice(COLORS),
                "ODOMETER_KM": random.randint(10000, 150000),
                "STATUS": "AVAILABLE",
                "CREATED_AT": datetime.now().isoformat()
            })
            
            if has_device:
                devices.append({
                    "DEVICE_ID": device_id,
                    "DEVICE_SERIAL": f"IOT-{device_id:06d}",
                    "MANUFACTURER": random.choice(["Teltonika", "Queclink", "CalAmp"]),
                    "MODEL": f"GPS-{random.randint(100, 999)}",
                    "STATUS": "ACTIVE",
                    "LAST_PING": datetime.now().isoformat(),
                    "CREATED_AT": datetime.now().isoformat()
                })
                device_id += 1
            
            car_id += 1
    
    # Write CARS
    with open(OUTPUT_DIR / "CARS.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=cars[0].keys())
        writer.writeheader()
        writer.writerows(cars)
    
    # Write IOT_DEVICES
    if devices:
        with open(OUTPUT_DIR / "IOT_DEVICES.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=devices[0].keys())
            writer.writeheader()
            writer.writerows(devices)
    
    log(f"✅ Generated {len(cars)} cars and {len(devices)} IoT devices")
    return cars

# ===================================================================
# 5. GENERATE CUSTOMERS
# ===================================================================
def generate_customers():
    log(f"Generating {NUM_CUSTOMERS} customers...")
    customers = []
    
    for i in range(1, NUM_CUSTOMERS + 1):
        first = random.choice(MOROCCAN_FIRST_NAMES)
        last = random.choice(MOROCCAN_LAST_NAMES)
        customers.append({
            "CUSTOMER_ID": i,
            "FIRST_NAME": first,
            "LAST_NAME": last,
            "EMAIL": f"{first.lower()}.{last.lower()}{i}@example.ma",
            "PHONE": generate_phone(),
            "ID_NUMBER": generate_cin(),
            "CREATED_AT": datetime.now().isoformat()
        })
    
    with open(OUTPUT_DIR / "CUSTOMERS.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=customers[0].keys())
        writer.writeheader()
        writer.writerows(customers)
    
    log(f"✅ Generated {len(customers)} customers")
    return customers

# ===================================================================
# 6. GENERATE RENTALS
# ===================================================================
def generate_rentals(cars, customers, managers):
    log(f"Generating {NUM_RENTALS} rentals...")
    rentals = []
    
    managers_by_branch = {}
    for mgr in managers:
        branch_id = mgr["BRANCH_ID"]
        if branch_id not in managers_by_branch:
            managers_by_branch[branch_id] = []
        managers_by_branch[branch_id].append(mgr["MANAGER_ID"])
    
    car_rentals = {car["CAR_ID"]: [] for car in cars}
    
    rental_id = 1
    attempts = 0
    
    while len(rentals) < NUM_RENTALS and attempts < NUM_RENTALS * 5:
        attempts += 1
        
        car = random.choice(cars)
        car_id = car["CAR_ID"]
        branch_id = car["BRANCH_ID"]
        category_id = car["CATEGORY_ID"]
        
        customer = random.choice(customers)
        manager_id = random.choice(managers_by_branch[branch_id])
        
        start_date = SIMULATION_START_DATE + timedelta(
            days=random.randint(0, (SIMULATION_END_DATE - SIMULATION_START_DATE).days)
        )
        start_date = start_date.replace(hour=random.randint(8, 18), minute=random.choice([0, 30]))
        
        duration_days = random.choices([1,2,3,4,5,7,10,14], weights=[20,25,20,15,10,7,2,1])[0]
        due_date = start_date + timedelta(days=duration_days)
        
        if random.random() < 0.85:
            return_date = due_date + timedelta(hours=random.randint(-2, 2))
        else:
            return_date = due_date + timedelta(hours=random.randint(3, 48))
        
        conflicts = any(start_date < end and return_date > start 
                       for start, end in car_rentals[car_id])
        if conflicts:
            continue
        
        start_odo = car["ODOMETER_KM"] + random.randint(0, 5000)
        end_odo = start_odo + (random.randint(50, 250) * duration_days)
        
        daily_rate = CATEGORY_RATES[category_id]
        total_amount = daily_rate * duration_days
        
        if return_date > due_date:
            late_hours = (return_date - due_date).total_seconds() / 3600
            total_amount += (daily_rate / 24) * late_hours * 1.5
        
        rentals.append({
            "RENTAL_ID": rental_id,
            "CAR_ID": car_id,
            "CUSTOMER_ID": customer["CUSTOMER_ID"],
            "BRANCH_ID": branch_id,
            "MANAGER_ID": manager_id,
            "START_AT": start_date.isoformat(),
            "DUE_AT": due_date.isoformat(),
            "RETURN_AT": return_date.isoformat(),
            "START_ODOMETER": start_odo,
            "END_ODOMETER": end_odo,
            "TOTAL_AMOUNT": round(total_amount, 2),
            "CURRENCY": "MAD",
            "STATUS": "CLOSED",
            "CREATED_AT": (start_date - timedelta(hours=random.randint(1, 48))).isoformat(),
            "_car": car,
            "_start_date": start_date,
            "_return_date": return_date,
            "_branch_id": branch_id
        })
        
        car_rentals[car_id].append((start_date, return_date))
        rental_id += 1
    
    rentals.sort(key=lambda x: x["START_AT"])
    
    with open(OUTPUT_DIR / "RENTALS.csv", "w", newline="", encoding="utf-8") as f:
        fieldnames = ["RENTAL_ID", "CAR_ID", "CUSTOMER_ID", "BRANCH_ID", "MANAGER_ID",
                      "START_AT", "DUE_AT", "RETURN_AT", "START_ODOMETER", "END_ODOMETER",
                      "TOTAL_AMOUNT", "CURRENCY", "STATUS", "CREATED_AT"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for rental in rentals:
            writer.writerow({k: v for k, v in rental.items() if k in fieldnames})
    
    log(f"✅ Generated {len(rentals)} rentals")
    return rentals

# ===================================================================
# 7. GENERATE IOT_DATA
# ===================================================================
def generate_iot_data(rentals):
    log("Generating IoT telemetry data...")
    
    rentals_with_devices = [r for r in rentals if r["_car"]["DEVICE_ID"] != ""]
    log(f"  {len(rentals_with_devices)}/{len(rentals)} rentals have IoT devices")
    
    iot_records = []
    telemetry_id = 1
    
    for rental in rentals_with_devices:
        car = rental["_car"]
        device_id = car["DEVICE_ID"]
        start_date = rental["_start_date"]
        return_date = rental["_return_date"]
        
        branch = next(b for b in BRANCHES if b["id"] == rental["_branch_id"])
        base_lat = branch["lat"]
        base_lon = branch["lon"]
        
        duration_hours = (return_date - start_date).total_seconds() / 3600
        num_readings = max(3, int(duration_hours * 2))
        
        for j in range(num_readings):
            progress = j / max(1, num_readings - 1)
            timestamp = start_date + timedelta(minutes=j * 30)
            
            if j == 0:
                event = "ENGINE_START"
                speed = 0
            elif j == num_readings - 1:
                event = "ENGINE_STOP"
                speed = 0
            else:
                event = random.choices(
                    ["DRIVING", "IDLE", "HARSH_BRAKE", "RAPID_ACCEL"],
                    weights=[75, 15, 5, 5]
                )[0]
                speed = 0 if event == "IDLE" else random.uniform(30, 120)
            
            lat = base_lat + random.uniform(-0.3, 0.3)
            lon = base_lon + random.uniform(-0.3, 0.3)
            fuel = max(5, 100 - (progress * random.uniform(30, 60)))
            odo = int(rental["START_ODOMETER"] + 
                     (rental["END_ODOMETER"] - rental["START_ODOMETER"]) * progress)
            
            iot_records.append({
                "TELEMETRY_ID": telemetry_id,
                "DEVICE_ID": device_id,
                "CAR_ID": car["CAR_ID"],
                "RENTAL_ID": rental["RENTAL_ID"],
                "TIMESTAMP": timestamp.isoformat(),
                "LATITUDE": round(lat, 7),
                "LONGITUDE": round(lon, 7),
                "SPEED_KMH": round(speed, 2),
                "FUEL_LEVEL_PCT": round(fuel, 2),
                "BATTERY_VOLTAGE": round(random.uniform(12.0, 14.5), 2),
                "ENGINE_TEMP_C": round(random.uniform(85, 105) if speed > 0 else random.uniform(20, 40), 2),
                "ODOMETER_KM": odo,
                "EVENT_TYPE": event,
                "CREATED_AT": timestamp.isoformat()
            })
            telemetry_id += 1
    
    with open(OUTPUT_DIR / "IOT_DATA.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=iot_records[0].keys())
        writer.writeheader()
        writer.writerows(iot_records)
    
    log(f"✅ Generated {len(iot_records)} IoT telemetry records")

# ===================================================================
# MAIN
# ===================================================================
def main():
    print("\n" + "=" * 70)
    print("🚗 CSV GENERATOR - MATCHED TO raw.sql SCHEMA")
    print("=" * 70 + "\n")
    
    generate_branches_csv()
    generate_categories_csv()
    managers = generate_managers()
    cars = generate_cars_and_devices()
    customers = generate_customers()
    rentals = generate_rentals(cars, customers, managers)
    generate_iot_data(rentals)
    
    print("\n" + "=" * 70)
    print("✅ SUCCESS! Generated CSV files:")
    print(f"   📁 {OUTPUT_DIR.absolute()}")
    print(f"   • BRANCHES.csv (with ADDRESS)")
    print(f"   • CAR_CATEGORIES.csv")
    print(f"   • MANAGERS.csv")
    print(f"   • CARS.csv (with VIN)")
    print(f"   • IOT_DEVICES.csv")
    print(f"   • CUSTOMERS.csv ({NUM_CUSTOMERS} customers)")
    print(f"   • RENTALS.csv ({len(rentals)} rentals)")
    print(f"   • IOT_DATA.csv")
    print("=" * 70 + "\n")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
