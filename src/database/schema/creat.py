from sqlalchemy import create_engine, text
from datetime import datetime

# SQLAlchemy engine configuration
engine = create_engine(
    "oracle+oracledb://",
    connect_args={
        "user": "raw_layer",
        "password": "Raw#123",
        "dsn": "localhost:1521/XEPDB1",
    },
    pool_pre_ping=True,
)

# SQL statements
SQL_STATEMENTS = [
    """DROP TABLE IOT_TELEMETRY CASCADE CONSTRAINTS""",
    
    """
    CREATE TABLE IOT_TELEMETRY (
        TELEMETRY_ID       NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        DEVICE_ID          NUMBER NOT NULL,
        CAR_ID             NUMBER NOT NULL,
        RENTAL_ID          NUMBER NOT NULL,
        TIMESTAMP          TIMESTAMP NOT NULL,
        LATITUDE           NUMBER(10, 7),
        LONGITUDE          NUMBER(10, 7),
        SPEED_KMH          NUMBER(6, 2),
        ACCELERATION_MS2   NUMBER(6, 3),
        BRAKE_PRESSURE_BAR NUMBER(5, 2),
        FUEL_LEVEL_PCT     NUMBER(5, 2),
        BATTERY_VOLTAGE    NUMBER(4, 2),
        ENGINE_TEMP_C      NUMBER(5, 2),
        ODOMETER_KM        NUMBER(10, 0),
        EVENT_TYPE         VARCHAR2(50),
        CREATED_AT         TIMESTAMP DEFAULT SYSTIMESTAMP,
        
        CONSTRAINT fk_iot_device FOREIGN KEY (DEVICE_ID) 
            REFERENCES IOT_DEVICES(DEVICE_ID) ON DELETE CASCADE,
        CONSTRAINT fk_iot_car FOREIGN KEY (CAR_ID) 
            REFERENCES CARS(CAR_ID) ON DELETE CASCADE,
        CONSTRAINT fk_iot_rental FOREIGN KEY (RENTAL_ID) 
            REFERENCES RENTALS(RENTAL_ID) ON DELETE CASCADE
    )
    """,
    
    "CREATE INDEX idx_iot_rental ON IOT_TELEMETRY(RENTAL_ID)",
    "CREATE INDEX idx_iot_timestamp ON IOT_TELEMETRY(TIMESTAMP)",
    "CREATE INDEX idx_iot_device ON IOT_TELEMETRY(DEVICE_ID)",
    "CREATE INDEX idx_iot_event_type ON IOT_TELEMETRY(EVENT_TYPE)",
    
    "COMMENT ON TABLE IOT_TELEMETRY IS 'Données télémétriques IoT des véhicules en temps réel'",
    "COMMENT ON COLUMN IOT_TELEMETRY.TELEMETRY_ID IS 'Identifiant unique de la mesure'",
    "COMMENT ON COLUMN IOT_TELEMETRY.EVENT_TYPE IS 'Type: ENGINE_START, DRIVING, HARSH_BRAKE, RAPID_ACCEL, IDLE, ENGINE_STOP'",
    "COMMENT ON COLUMN IOT_TELEMETRY.ACCELERATION_MS2 IS 'Accélération longitudinale en m/s² (négatif = freinage)'",
    "COMMENT ON COLUMN IOT_TELEMETRY.BRAKE_PRESSURE_BAR IS 'Pression de freinage en bars (0-100)'"
]

def create_iot_telemetry_table():
    """Create IOT_TELEMETRY table with indexes and comments using SQLAlchemy"""
    
    try:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Connecting to Oracle database...")
        
        # Test connection
        with engine.connect() as connection:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Connected successfully!")
            
            # Execute each SQL statement
            for idx, sql in enumerate(SQL_STATEMENTS, 1):
                try:
                    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Executing statement {idx}/{len(SQL_STATEMENTS)}...")
                    
                    # Execute using text() wrapper
                    connection.execute(text(sql))
                    
                    # Show what was executed
                    statement_type = sql.strip().split()[0].upper()
                    if statement_type == "DROP":
                        print("  ✓ Table dropped successfully")
                    elif statement_type == "CREATE" and "TABLE" in sql:
                        print("  ✓ Table created successfully")
                    elif statement_type == "CREATE" and "INDEX" in sql:
                        index_name = sql.split()[2]
                        print(f"  ✓ Index {index_name} created")
                    elif statement_type == "COMMENT":
                        print("  ✓ Comment added")
                        
                except Exception as e:
                    error_msg = str(e)
                    # Ignore "table or view does not exist" error when dropping
                    if "ORA-00942" in error_msg and "DROP" in sql:
                        print("  ⓘ Table doesn't exist, skipping drop")
                    else:
                        raise
            
            # Commit the transaction
            connection.commit()
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] ✓ All changes committed successfully!")
            print(f"[{datetime.now().strftime('%H:%M:%S')}] IOT_TELEMETRY table is ready for use.")
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        raise
    
    finally:
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Connection closed")

if __name__ == "__main__":
    print("=" * 60)
    print("IOT_TELEMETRY Table Creation Script (SQLAlchemy)")
    print("=" * 60)
    create_iot_telemetry_table()
