import pandas as pd
import os
import glob
from collections import defaultdict
import traceback
import shutil

# DWELL TIME 3 MIN
# ARRIVALS AND DEPARTURES OF ALL ROUTES THAT HAVE COMMON STOPS
def load_travel_times():
    """
    Create travel times dataframe based on the provided example
    """
    travel_times_data = {
        'FromStop': [747, 3972, 3970, 3968, 747, 3972, 3970, 747, 3970],
        'ToStop': [3972, 3970, 3968, 748, 3968, 3968, 3968, 3970, 748],
        'Timeee': [2.20, 0.35, 1.08, 0.47, 3.63, 1.43, 1.08, 2.55, 1.30]
    }
    return pd.DataFrame(travel_times_data)

def parse_route_details(route_details_str):
    """
    Parse route details string into structured data
    """
    routes = {}
    
    route_strings = route_details_str.split('; ')
    
    for route_str in route_strings:
        if ':' in route_str:
            route_name, stops_str = route_str.split(': ')
            route_num = route_name.split('_')[1]
            stops = [int(stop.strip()) for stop in stops_str.split('→')]
            routes[route_num] = {
                'name': route_name.strip(),
                'stops': stops
            }
    
    return routes

def find_common_stops_any_combination(routes):
    """
    Find stops that are common to ANY combination of at least 2 routes
    """
    if len(routes) < 2:
        return {}
    # Count how many routes pass through each stop
    stop_route_count = defaultdict(list)
    
    for route_num, route_info in routes.items():
        for stop in route_info['stops']:
            stop_route_count[stop].append(route_num)
    
    # Find stops that appear in at least 2 routes
    common_stops = {}
    for stop, route_list in stop_route_count.items():
        if len(route_list) >= 2:
            common_stops[stop] = route_list
    
    # Remove start and end stops
    start_stops = {route_info['stops'][0] for route_info in routes.values()}
    end_stops = {route_info['stops'][-1] for route_info in routes.values()}
    
    meaningful_common_stops = {
        stop: routes for stop, routes in common_stops.items() 
        if stop not in start_stops and stop not in end_stops
    }
    
    return meaningful_common_stops

def calculate_travel_time_to_stop_with_dwell(route_stops, target_stop, travel_times_df, dwell_time_per_stop=3):
    """
    Calculate travel time from start to target stop for a given route including dwell times
    """
    travel_time = 0
    found_target = False
    stops_before_target = 0
    
    for i in range(len(route_stops) - 1):
        from_stop = route_stops[i]
        to_stop = route_stops[i + 1]
        
        # Count stops before target (excluding the target stop itself)
        if from_stop != target_stop and from_stop != route_stops[0]:  # Don't count first stop
            stops_before_target += 1

        # Find travel time between these stops
        travel_time_row = travel_times_df[
            (travel_times_df['FromStop'] == from_stop) & 
            (travel_times_df['ToStop'] == to_stop)
        ]
        
        if not travel_time_row.empty:
            segment_time = travel_time_row['Timeee'].values[0]
            travel_time += segment_time
        
        # Check if we reached the target stop
        if to_stop == target_stop:
            found_target = True
            break
    
    if found_target:
        total_dwell_time = stops_before_target * dwell_time_per_stop
        total_travel_time = travel_time + total_dwell_time
        return total_travel_time, stops_before_target
    else:
        return None, 0

def calculate_arrival_times(headway, travel_time_to_stop, groups_per_hour):
    """
    Calculate bus arrival times at stop based on number of groups per hour
    Returns exactly 'groups_per_hour' arrival times in one hour
    """
    if headway <= 0 or travel_time_to_stop is None or groups_per_hour <= 0:
        return []
    
    first_arrival = travel_time_to_stop
    arrivals = []
    
    for i in range(groups_per_hour):
        arrival_time = first_arrival + (i * headway)
        if arrival_time <= 60:  
            arrivals.append(float(round(arrival_time, 2)))
    
    return arrivals

def calculate_departure_times(arrival_times, dwell_time=3):
    """
    Calculate departure times by adding dwell time to arrival times
    """
    if not arrival_times:
        return []
    
    departures = [round(arrival + dwell_time, 2) for arrival in arrival_times]
    return departures

def has_common_stops_in_file(trial_file_path):
    """
    Check if a trial file has any common stops
    """
    try:
        trial_df = pd.read_excel(trial_file_path)
        
        for idx, row in trial_df.iterrows():
            if 'Route_Details' not in row:
                continue
                
            route_details = row['Route_Details']
            routes = parse_route_details(route_details)
            
            common_stops_info = find_common_stops_any_combination(routes)
            
            if common_stops_info:
                return True  # File has common stops
        
        return False  # File has no common stops
        
    except Exception as e:
        print(f"✗ Error checking common stops in {trial_file_path}: {str(e)}")
        return False

def process_trial_file(trial_file_path, travel_times_df, output_folder_with_common, output_folder_without_common):
    """
    Process a single trial file and add arrival times columns with dwell times
    Returns the output dataframe and a boolean indicating if file has common stops
    """
    try:
        print(f"Processing: {trial_file_path}")
        
        trial_df = pd.read_excel(trial_file_path)
        
        output_df = trial_df.copy()
        file_has_common_stops = False
        
        for idx, row in trial_df.iterrows():
            if 'Route_Details' not in row:
                continue
                
            route_details = row['Route_Details']
            routes = parse_route_details(route_details)
            
            common_stops_info = find_common_stops_any_combination(routes)
            
            if not common_stops_info:
                output_df.at[idx, 'Common_Stops_Info'] = 'No common stops'
                continue
            else:
                file_has_common_stops = True
                common_stops_str = '; '.join([
                    f"{stop}[{', '.join([f'Route {r}' for r in routes])}]" 
                    for stop, routes in common_stops_info.items()
                ])
                output_df.at[idx, 'Common_Stops_Info'] = common_stops_str
           
            for stop, routes_involved in common_stops_info.items():
                routes_str = ', '.join([f'Route_{r}' for r in routes_involved])
                output_df.at[idx, f'Common_Stop_{stop}_Routes'] = routes_str
        
                for route_num in routes_involved:
                    headway_col = f"Route_{route_num} Headway (min)"
                    groups_col = f"Route_{route_num} No of Groups per Hour"
                    
                    if (headway_col in row and not pd.isna(row[headway_col]) and
                        groups_col in row and not pd.isna(row[groups_col])):
                        
                        headway = row[headway_col]
                        groups_per_hour = int(row[groups_col])
                        
                        travel_time, stops_before = calculate_travel_time_to_stop_with_dwell(
                            routes[route_num]['stops'], stop, travel_times_df
                        )
                        
                        if travel_time is not None:
                            arrival_times = calculate_arrival_times(
                                headway, travel_time, groups_per_hour
                            )
                            # Add column with arrival times
                            arrival_column_name = f"Route_{route_num}_Stop_{stop}_Arrivals"
                            output_df.at[idx, arrival_column_name] = str(arrival_times)
                            
                            # Add column with departure times (arrival + 3 minutes)
                            departure_times = calculate_departure_times(arrival_times)
                            departure_column_name = f"Route_{route_num}_Stop_{stop}_Departures"
                            output_df.at[idx, departure_column_name] = str(departure_times)
                            
                            # Add information about travel time calculation
                            info_column = f"Route_{route_num}_Stop_{stop}_Info"
                            first_stop = routes[route_num]['stops'][0]
                            output_df.at[idx, info_column] = f"Travel time: {travel_time:.2f} min ({stops_before} stops × 3 min dwell, excluding first stop {first_stop})"

        # Determine output folder based on whether file has common stops
        if file_has_common_stops:
            output_folder = output_folder_with_common
            folder_type = "Trials_WITH_Common_Stops"
        else:
            output_folder = output_folder_without_common
            folder_type = "Trials_WITHOUT_Common_Stops"

        output_filename = f"processed_{os.path.basename(trial_file_path)}"
        output_filepath = os.path.join(output_folder, output_filename)
        
        output_df.to_excel(output_filepath, index=False, engine='openpyxl')
        
        print(f"✓ Completed: {output_filename} → {folder_type}")
        return output_df, file_has_common_stops
        
    except Exception as e:
        print(f"✗ Error processing {trial_file_path}: {str(e)}")
        traceback.print_exc()
        return None, False

def main():
    input_folder = r"C:\Users\m.raffat\Documents\Mahawer\EL-Rahma Per Direction\Trials\Trials_Original_From_Haram\Uniform_Distribution"
    #input_folder = r"C:\Users\m.raffat\Documents\Mahawer\EL-Rahma Per Direction\Trials_Original_From_Haram_3972_3970\Uniform_Distribution"
    base_output_folder = r"C:\Users\m.raffat\Documents\Mahawer\EL-Rahma Per Direction\Processed_Trials_Arrivals_Departures"
    
    # Create two separate output folders
    output_folder_with_common = os.path.join(base_output_folder, "Trials_WITH_Common_Stops")
    output_folder_without_common = os.path.join(base_output_folder, "Trials_WITHOUT_Common_Stops")
    
    # Create output directories
    os.makedirs(output_folder_with_common, exist_ok=True)
    os.makedirs(output_folder_without_common, exist_ok=True)
    
    travel_times_df = load_travel_times()
    print("✓ Travel times data loaded")
    
    # Get all Excel files in input folder
    trial_files = glob.glob(os.path.join(input_folder, "*.xlsx"))
    
    if not trial_files:
        print(f"✗ No Excel files found in {input_folder}")
        return
    
    print(f"✓ Found {len(trial_files)} trial files to process")
    
    # Process each trial file and count statistics
    successful_processing = 0
    files_with_common_stops = 0
    files_without_common_stops = 0
    
    for trial_file in trial_files:
        result, has_common_stops = process_trial_file(
            trial_file, 
            travel_times_df, 
            output_folder_with_common, 
            output_folder_without_common
        )
        
        if result is not None:
            successful_processing += 1
            if has_common_stops:
                files_with_common_stops += 1
            else:
                files_without_common_stops += 1
    
    print(f"\n🎉 Processing complete!")
    print(f"✓ Successfully processed: {successful_processing}/{len(trial_files)} files")
    print(f"✓ Files WITH common stops: {files_with_common_stops}")
    print(f"✓ Files WITHOUT common stops: {files_without_common_stops}")
    print(f"✓ Output location - WITH common stops: {output_folder_with_common}")
    print(f"✓ Output location - WITHOUT common stops: {output_folder_without_common}")

# Test the updated output format with departures
def test_output_format():
    """
    Test that the output format includes both arrivals and departures
    """
    print("UPDATED OUTPUT FORMAT (with arrivals and departures):")
    print("Common_Stops_Info: 3968[Route 1, Route 2]")
    print("Common_Stop_3968_Routes: Route_1, Route_2")
    
    # Example with Route_2: 747→3972→3970→3968→748
    # Arrival times at stop 3968
    route_2_arrivals = [15.63, 18.63, 21.63, 24.63, 27.63, 30.63, 33.63, 36.63, 39.63, 42.63, 45.63, 48.63, 51.63, 54.63, 57.63]
    
    # Departure times (arrival + 3 minutes)
    route_2_departures = [18.63, 21.63, 24.63, 27.63, 30.63, 33.63, 36.63, 39.63, 42.63, 45.63, 48.63, 51.63, 54.63, 57.63, 60.63]

    # Example with Route_1: 747→3968→748  
    # Arrival times at stop 3968
    route_1_arrivals = [11.63, 14.63, 17.63, 20.63, 23.63, 26.63, 29.63, 32.63, 35.63, 38.63, 41.63, 44.63, 47.63, 50.63, 53.63, 56.63, 59.63]
    
    # Departure times (arrival + 3 minutes)
    route_1_departures = [14.63, 17.63, 20.63, 23.63, 26.63, 29.63, 32.63, 35.63, 38.63, 41.63, 44.63, 47.63, 50.63, 53.63, 56.63, 59.63, 62.63]

    print("Route_2_Stop_3968_Arrivals:", str(route_2_arrivals))
    print("Route_2_Stop_3968_Departures:", str(route_2_departures))
    print("Route_1_Stop_3968_Arrivals:", str(route_1_arrivals))
    print("Route_1_Stop_3968_Departures:", str(route_1_departures))
    print("Route_2_Stop_3968_Info: Travel time: 15.63 min (3 stops × 3 min dwell)")
    print("Route_1_Stop_3968_Info: Travel time: 11.63 min (1 stop × 3 min dwell)")

if __name__ == "__main__":
    test_output_format()
    print("\n" + "="*50 + "\n")

    main()