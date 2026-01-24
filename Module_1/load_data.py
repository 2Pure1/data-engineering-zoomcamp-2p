import pandas as pd
from sqlalchemy import create_engine, text
import time
import os

def load_data():
    print("🚀 Starting data loading process...")
    
    # Database connection
    engine = create_engine('postgresql://root:root@pgdatabase:5432/ny_taxi')
    
    # Wait for database to be ready
    print("⏳ Waiting for database connection...")
    time.sleep(10)
    
    # Load taxi zones
    print("📥 Loading taxi zones...")
    zones_path = "/ny_taxi_data/taxi_zone_lookup.csv"
    
    if not os.path.exists(zones_path):
        print(f"❌ File not found: {zones_path}")
        # Try alternative path
        zones_path = "ny_taxi_data/taxi_zone_lookup.csv"
    
    try:
        zones_df = pd.read_csv(zones_path)
        zones_df.to_sql('taxi_zones', engine, if_exists='replace', index=False)
        print(f"✅ Loaded {len(zones_df)} taxi zones")
    except Exception as e:
        print(f"❌ Error loading taxi zones: {e}")
        return
    
    # Load green trips
    print("📥 Loading green taxi trips...")
    trips_path = "/ny_taxi_data/green_tripdata_2025-11.parquet"
    
    if not os.path.exists(trips_path):
        print(f"❌ File not found: {trips_path}")
        # Try alternative path
        trips_path = "ny_taxi_data/green_tripdata_2025-11.parquet"
    
    try:
        trips_df = pd.read_parquet(trips_path)
        print(f"📊 Found {len(trips_df)} trips")
        
        # Lowercase column names for Postgres compatibility
        trips_df.columns = [c.lower() for c in trips_df.columns]
        
        # Load in chunks
        chunk_size = 50000
        for i in range(0, len(trips_df), chunk_size):
            chunk = trips_df.iloc[i:i + chunk_size]
            if_exists = 'replace' if i == 0 else 'append'
            chunk.to_sql('green_trips', engine, if_exists=if_exists, index=False, method='multi')
            print(f"   Loaded rows {i+1} to {min(i+chunk_size, len(trips_df))}")
        
        print(f"✅ Loaded {len(trips_df)} green taxi trips")
    except Exception as e:
        print(f"❌ Error loading green trips: {e}")
        return
    
    # Create indexes
    print("🔧 Creating indexes...")
    try:
        with engine.begin() as conn:
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_pickup_time ON green_trips(lpep_pickup_datetime);
                CREATE INDEX IF NOT EXISTS idx_pu_location ON green_trips(pulocationid);
                CREATE INDEX IF NOT EXISTS idx_do_location ON green_trips(dolocationid);
                CREATE INDEX IF NOT EXISTS idx_trip_distance ON green_trips(trip_distance);
            """))
        print("✅ Indexes created")
    except Exception as e:
        print(f"⚠️ Warning creating indexes: {e}")
    
    print("\n🎉 Data loading completed successfully!")

if __name__ == "__main__":
    load_data()