import pandas as pd
import requests
import json
import polyline
import time
import schedule
import os
from datetime import datetime, timedelta

API_KEY = os.getenv("GOOGLE_MAPS_API_KEY") 
DB_FILE = 'stratos_db.csv'
HISTORY_FILE = 'stratos_history.csv'

def initialize_history():
    if not os.path.exists(HISTORY_FILE):
        df_hist = pd.DataFrame(columns=[
            'Timestamp', 'Route ID', 'Origin', 'Destination', 'Distance', 
            'Normal Duration', 'Real-time Duration', 'Delay', 'Status', 
            'Jam Location', 'Queue Length', 'Next Update', 'Maps Link' # Tambahan
        ])
        df_hist.to_csv(HISTORY_FILE, index=False)

def reverse_geocode(lat, lng):
    url = f"https://maps.googleapis.com/maps/api/geocode/json?latlng={lat},{lng}&key={API_KEY}"
    try:
        res = requests.get(url).json()
        if res.get('results'):
            return res['results'][0]['formatted_address']
    except Exception as e:
        print(f"Geocode error: {e}")
    return 'Unknown Location'

def extract_traffic_jam_info(route):
    travel_advisory = route.get('travelAdvisory', {})
    intervals = travel_advisory.get('speedReadingIntervals', [])
    
    if not intervals:
        return {'location': None, 'length': None}

    jams = [i for i in intervals if i.get('speed') != 'NORMAL']
    if not jams:
        return {'location': None, 'length': None}

    worst_jam = sorted(jams, key=lambda x: (x.get('endPolylinePointIndex', 0) - x.get('startPolylinePointIndex', 0)), reverse=True)[0]

    encoded_polyline = route['polyline']['encodedPolyline']
    points = polyline.decode(encoded_polyline)
    
    start_idx = worst_jam.get('startPolylinePointIndex', 0)
    end_idx = worst_jam.get('endPolylinePointIndex', 0)
    mid_idx = (start_idx + end_idx) // 2

    if mid_idx < len(points):
        lat, lng = points[mid_idx]
        location_name = reverse_geocode(lat, lng)
    else:
        location_name = "Unknown Location"

    approx_length = (end_idx - start_idx) * 30
    return {'location': location_name, 'length': approx_length}

def get_route_data(origin, destination):
    url = 'https://routes.googleapis.com/directions/v2:computeRoutes'
    
    payload = {
        "origin": {"address": origin},
        "destination": {"address": destination},
        "travelMode": "DRIVE",
        "routingPreference": "TRAFFIC_AWARE",
        "extraComputations": ["TRAFFIC_ON_POLYLINE"],
        "routeModifiers": {
            "avoidTolls": True,  # INI KUNCINYA: Memaksa rute non-tol (Arteri)
            "avoidHighways": False 
        },
        "languageCode": "en-US"
    }
    headers = {
        'X-Goog-Api-Key': API_KEY,
        'Content-Type': 'application/json',
        'X-Goog-FieldMask': 'routes.duration,routes.staticDuration,routes.distanceMeters,routes.polyline.encodedPolyline,routes.travelAdvisory.speedReadingIntervals'
    }
    
    res = requests.post(url, headers=headers, json=payload)
    data = res.json()
    
    if 'routes' not in data or not data['routes']:
        error_msg = data.get('error', {}).get('message', 'Tidak ada rute ditemukan atau API menolak.')
        raise Exception(f"API Error: {error_msg}")
        
    route = data['routes'][0]
    durasi_realtime = int(route['duration'].replace('s', '')) / 60
    durasi_normal = int(route['staticDuration'].replace('s', '')) / 60
    jarak_km = route['distanceMeters'] / 1000
    jam_info = extract_traffic_jam_info(route)
    
    return {
        'distance': f"{jarak_km:.2f} km",
        'normal_duration': round(durasi_normal),
        'realtime_duration': round(durasi_realtime),
        'delay': max(0, round(durasi_realtime - durasi_normal)),
        'location': jam_info['location'] or '-',
        'length': f"{jam_info['length']} meters" if jam_info['length'] else '-'
    }

def calculate_next_update(status):
    now = datetime.now()
    if status == 'CRITICAL':
        return now + timedelta(minutes=15)
    elif status == 'INTENSE':
        return now + timedelta(minutes=30)
    else:
        return now + timedelta(hours=1)

def run_stratos_engine():
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Running STRATOS Engine...")
    initialize_history()
    
    if not os.path.exists(DB_FILE):
        return

    df_db = pd.read_csv(DB_FILE)
    df_hist = pd.read_csv(HISTORY_FILE)
    
    cols_to_update = ['Distance', 'Normal Duration', 'Real-time Duration', 'Delay', 'Status', 'Jam Location', 'Queue Length', 'Last Checked', 'Next Update', 'Maps Link']
    for col in cols_to_update:
        if col not in df_db.columns:
            df_db[col] = None
        df_db[col] = df_db[col].astype('object')

    now = datetime.now()
    updated = False

    for index, row in df_db.iterrows():
        if str(row.get('Monitoring')).strip() != 'ON':
            continue
            
        next_upd_val = str(row.get('Next Update')).strip()
        if pd.notna(row.get('Next Update')) and next_upd_val not in ['', 'None', 'nan']:
            try:
                next_update = datetime.strptime(next_upd_val, '%Y-%m-%d %H:%M:%S')
                if now < next_update:
                    continue
            except ValueError:
                pass 

        try:
            data = get_route_data(row['Origin'], row['Destination'])
            
            status = 'NORMAL'
            if data['delay'] > 30:
                status = 'INTENSE'
            elif data['delay'] > 15:
                status = 'CRITICAL'
                
            next_update_time = calculate_next_update(status)
            
            # Ambil Maps Link yang sudah ada atau generate default jika kosong
            current_maps_link = str(row.get('Maps Link', '-'))
            
            df_db.at[index, 'Distance'] = data['distance']
            df_db.at[index, 'Normal Duration'] = f"{data['normal_duration']} mins"
            df_db.at[index, 'Real-time Duration'] = f"{data['realtime_duration']} mins"
            df_db.at[index, 'Delay'] = f"{data['delay']} mins"
            df_db.at[index, 'Status'] = status
            df_db.at[index, 'Jam Location'] = data['location']
            df_db.at[index, 'Queue Length'] = data['length']
            df_db.at[index, 'Last Checked'] = now.strftime('%Y-%m-%d %H:%M:%S')
            df_db.at[index, 'Next Update'] = next_update_time.strftime('%Y-%m-%d %H:%M:%S')
            
            new_hist = {
                'Timestamp': now.strftime('%Y-%m-%d %H:%M:%S'),
                'Route ID': row['Route ID'],
                'Origin': row['Origin'],
                'Destination': row['Destination'],
                'Distance': data['distance'],
                'Normal Duration': f"{data['normal_duration']} mins",
                'Real-time Duration': f"{data['realtime_duration']} mins",
                'Delay': f"{data['delay']} mins",
                'Status': status,
                'Jam Location': data['location'],
                'Queue Length': data['length'],
                'Next Update': next_update_time.strftime('%Y-%m-%d %H:%M:%S'),
                'Maps Link': current_maps_link  # Simpan ke histori
            }
            df_hist = pd.concat([df_hist, pd.DataFrame([new_hist])], ignore_index=True)
            updated = True
            
            print(f"✅ Updated {row['Route ID']}: {status} (Delay: {data['delay']} mins)")
            
        except Exception as e:
            print(f"❌ Failed processing row {index}: {e}")

    if updated:
        df_db.to_csv(DB_FILE, index=False)
        df_hist.to_csv(HISTORY_FILE, index=False)

schedule.every(5).minutes.do(run_stratos_engine)

if __name__ == "__main__":
    run_stratos_engine()
    while True:
        schedule.run_pending()
        time.sleep(1)