import pandas as pd
from itertools import combinations

ALL_STOPS = [748, 3968, 3970, 3972, 747]

DWELL_TIME = 4  
OD_DATA = [
    {'FromStopPointNo': 748, 'ToStopPointNo': 747, 'ODTrips': 14000},
    {'FromStopPointNo': 748, 'ToStopPointNo': 3968, 'ODTrips': 1800},
    {'FromStopPointNo': 748, 'ToStopPointNo': 3970, 'ODTrips': 4000},
    {'FromStopPointNo': 748, 'ToStopPointNo': 3972, 'ODTrips': 3000},
    {'FromStopPointNo': 3968, 'ToStopPointNo': 747, 'ODTrips': 5000},
    {'FromStopPointNo': 3970, 'ToStopPointNo': 747, 'ODTrips': 6500},
    {'FromStopPointNo': 3972, 'ToStopPointNo': 747, 'ODTrips': 1000},
    {'FromStopPointNo': 3970, 'ToStopPointNo': 3972, 'ODTrips': 700},
    {'FromStopPointNo': 3968, 'ToStopPointNo': 3972, 'ODTrips': 1500},
    {'FromStopPointNo': 3968, 'ToStopPointNo': 3970, 'ODTrips': 900}
]

def parse_time(time_str):
    """Parse time string like '2min 12s' or '28s' into minutes"""
    if 'min' in time_str:
        parts = time_str.split('min')
        minutes = int(parts[0].strip())
        seconds = int(parts[1].replace('s', '').strip()) if 's' in parts[1] else 0
        return minutes + seconds / 60
    else:
        return int(time_str.replace('s', '').strip()) / 60

def read_timetable_from_excel(filename):
    """Read timetable data from Excel file"""
    try:
        df = pd.read_excel(filename)
        timetable_data = []
        
        for _, row in df.iterrows():
            timetable_data.append({
                'FromStop': row['FromStop'],
                'ToStop': row['ToStop'],
                'Time': row['Time'],
                'PostLengthKm': row['PostLengthKm']
            })
        
        print(f"✅ Successfully read {len(timetable_data)} segments from {filename}")
        return timetable_data
    except Exception as e:
        print(f"❌ Error reading {filename}: {e}")
        return []

def build_travel_matrices(timetable_748_to_747):
    """Build travel time and distance matrices for 747→748 direction only"""
    travel_matrix = {}
    distance_matrix = {}
    
    # Initialize matrices with infinity
    for stop1 in ALL_STOPS:
        for stop2 in ALL_STOPS:
            travel_matrix[(stop1, stop2)] = float('inf')
            distance_matrix[(stop1, stop2)] = float('inf')
    
    # Add direct segments from timetable
    for segment in timetable_748_to_747:
        key = (segment['FromStop'], segment['ToStop'])
        travel_matrix[key] = parse_time(segment['Time'])
        distance_matrix[key] = segment['PostLengthKm']
    
    # Floyd-Warshall algorithm to find shortest paths between all stops
    for k in ALL_STOPS:
        for i in ALL_STOPS:
            for j in ALL_STOPS:
                if travel_matrix[(i, j)] > travel_matrix[(i, k)] + travel_matrix[(k, j)]:
                    travel_matrix[(i, j)] = travel_matrix[(i, k)] + travel_matrix[(k, j)]
                    distance_matrix[(i, j)] = distance_matrix.get((i, k), 0) + distance_matrix.get((k, j), 0)
    
    return travel_matrix, distance_matrix

def calculate_passenger_km_for_route(route_stops, distance_matrix):
    """Calculate passenger kilometers following the correct logic"""
    if len(route_stops) < 2 or route_stops[0] != 748 or route_stops[-1] != 747:
        return 0, []
    
    total_passenger_km = 0
    subroute_passenger_km = []
    
    # For each segment in the route
    for seg_idx in range(len(route_stops) - 1):
        from_stop = route_stops[seg_idx]
        to_stop = route_stops[seg_idx + 1]
        
        segment_distance = distance_matrix.get((from_stop, to_stop), 0)
        
        # Calculate passengers on board for this specific segment
        passengers_on_segment = 0
        
        for od in OD_DATA:
            od_from = od['FromStopPointNo']
            od_to = od['ToStopPointNo']
            od_trips = od['ODTrips']
            
            # Check if this OD pair uses current segment
            try:
                from_index = route_stops.index(od_from)
                to_index = route_stops.index(od_to)
                
                # Passenger is on board if current segment is between their origin and destination
                if from_index <= seg_idx and to_index > seg_idx:
                    passengers_on_segment += od_trips
            except ValueError:
                # Either origin or destination not in route
                continue
        
        segment_passenger_km = passengers_on_segment * segment_distance
        
        subroute_passenger_km.append({
            'segment': f"{from_stop}→{to_stop}",
            'passengers_on_board': passengers_on_segment,
            'segment_distance': segment_distance,
            'passenger_km': segment_passenger_km
        })
        total_passenger_km += segment_passenger_km
    
    return total_passenger_km, subroute_passenger_km

def calculate_travel_times_and_distance_for_route(route_stops, travel_matrix, distance_matrix):
    """Calculate travel times and distance for a specific route"""
    if len(route_stops) < 2 or route_stops[0] != 748 or route_stops[-1] != 747:
        return float('inf'), float('inf')
    
    run_time = 0
    total_distance = 0
    
    for i in range(len(route_stops) - 1):
        from_stop = route_stops[i]
        to_stop = route_stops[i + 1]
        travel_time = travel_matrix.get((from_stop, to_stop), float('inf'))
        segment_distance = distance_matrix.get((from_stop, to_stop), float('inf'))
        
        if travel_time == float('inf'):
            return float('inf'), float('inf')
        
        run_time += travel_time
        total_distance += segment_distance
    
    return run_time, total_distance

def generate_all_routes():
    """Generate all possible route combinations starting at 747 and ending at 748"""
    all_routes = []
    intermediate_stops = [3968, 3970, 3972]
    
    for num_stops in range(0, len(intermediate_stops) + 1):
        for stop_combination in combinations(intermediate_stops, num_stops):
            route = [748] + list(stop_combination) + [747]
            all_routes.append(route)
    
    return all_routes

def main():
    # Only need the 747→748 timetable file
    timetable_748_to_747_file = r"C:\Users\m.raffat\Documents\Mahawer\El-Rahma Line\timetable_748_to_747.xlsx"
    output_file = r"C:\Users\m.raffat\Documents\Mahawer\EL-Rahma Per Direction\Cycle_Time_Analysis_748_Start_747_End.xlsx"
    
    print("📖 Reading timetable data from Excel file...")
    timetable_748_to_747_file = read_timetable_from_excel(timetable_748_to_747_file)
    
    if not timetable_748_to_747_file:
        print("❌ Failed to read timetable data. Please check the Excel file.")
        return
    
    print("🔄 Building travel time and distance matrices...")
    travel_matrix, distance_matrix = build_travel_matrices(timetable_748_to_747_file)
    
    print("📊 Generating routes...")
    all_routes = generate_all_routes()
    
    print("⏱️ Calculating travel times, distances, and passenger kilometers...")
    
    data = []
    for route in all_routes:
        run_time, total_distance = calculate_travel_times_and_distance_for_route(route, travel_matrix, distance_matrix)
        
        if run_time != float('inf'):
            total_passenger_km, subroute_passenger_km = calculate_passenger_km_for_route(route, distance_matrix)
            
            no_of_stops = len(route) 
            dwell_time = no_of_stops * DWELL_TIME
            trip_time = run_time + dwell_time
            
            # Create subroute passenger km details
            subroute_details = []
            for subroute in subroute_passenger_km:
                subroute_details.append(f"{subroute['segment']}: {subroute['passengers_on_board']} pax × {subroute['segment_distance']} km = {subroute['passenger_km']:.2f} pax-km")
            
            route_stops_display = '→'.join(map(str, route))
            
            data.append({
                'Route_Stops': route_stops_display,
                'No_of_Stops': no_of_stops,
                'Run_Time_minutes': round(run_time, 2),
                'Dwell_Time_minutes': dwell_time,
                'Trip_Time_minutes': round(trip_time, 2),
                'Vehicle_Distance_km': round(total_distance, 3),
                'Total_Passenger_km': round(total_passenger_km, 2),
                'Subroute_Passenger_km_Details': '; '.join(subroute_details)
            })
        else:
            print(f"⚠️ Travel time not found for route: {'→'.join(map(str, route))}")
    
    # Sort by passenger kilometers (descending)
    data.sort(key=lambda x: x['Total_Passenger_km'], reverse=True)
    
    df = pd.DataFrame(data)
    df.to_excel(output_file, sheet_name='Route_Analysis', index=False)
    
    print(f"\n✅ Excel file created successfully: {output_file}")
    print(f"📋 Total routes analyzed: {len(data)}")
    print("🏁 All routes start at: 748 and end at: 747")
    
    # Show example calculation for route 747→3972→748
    print(f"\n📊 EXAMPLE CALCULATION FOR ROUTE 747→3972→748:")
    example_route = [748, 3968, 747]
    example_passenger_km, example_subroutes = calculate_passenger_km_for_route(example_route, distance_matrix)
    
    print(f"Route: {example_route}")
    for subroute in example_subroutes:
        print(f"  Segment {subroute['segment']}:")
        print(f"    Distance: {subroute['segment_distance']} km")
        print(f"    Passengers on board: {subroute['passengers_on_board']}")
        print(f"    Passenger-km: {subroute['passenger_km']:.2f}")
    print(f"  TOTAL PASSENGER-KM: {example_passenger_km:.2f}")

if __name__ == "__main__":
    main()