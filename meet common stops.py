import pandas as pd
import os
import glob
from collections import defaultdict
import traceback
import ast
from itertools import combinations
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

def check_for_meetings(departures, arrivals, time_tolerance=0.1):
    """
    Check if any departure from route1 overlaps with arrival of route2
    within the time tolerance
    """
    meetings = []
    
    for i, dep_time in enumerate(departures):
        for j, arr_time in enumerate(arrivals):
            # Check if route2 arrives while route1 is at the stop
            # (route2 arrival time is between route1 departure time and route1 departure time + tolerance)
            if abs(arr_time - dep_time) <= time_tolerance:
                meetings.append({
                    'route1_departure_idx': i,
                    'route2_arrival_idx': j,
                    'route1_departure_time': dep_time,
                    'route2_arrival_time': arr_time,
                    'time_difference': abs(arr_time - dep_time)
                })
    
    return meetings

def analyze_meetings_and_bus_groups(processed_df):
    """
    Analyze if buses from different routes meet at common stops
    and calculate bus groups based on meeting conditions
    """
    result_df = processed_df.copy()
    
    for idx, row in processed_df.iterrows():
        # Find all arrival/departure columns for this row
        arrival_departure_cols = [col for col in row.index if ('Arrivals' in col or 'Departures' in col) and pd.notna(row[col])]
        
        # Group columns by stop and route
        stop_data = {}
        for col in arrival_departure_cols:
            try:
                # Parse column name to extract route and stop info
                parts = col.split('_')
                if 'Stop_' in col:
                    stop_idx = parts.index('Stop')
                    route_num = parts[1]  # Route number
                    stop_id = parts[stop_idx + 1]  # Stop ID
                    
                    # Determine if it's arrivals or departures
                    if 'Arrivals' in col:
                        col_type = 'arrivals'
                    else:
                        col_type = 'departures'
                    
                    # Parse the time list (handle both string lists and actual lists)
                    time_value = row[col]
                    if isinstance(time_value, str):
                        times = ast.literal_eval(time_value)
                    else:
                        times = time_value  # Assume it's already a list
                    
                    # Store in nested dictionary
                    if stop_id not in stop_data:
                        stop_data[stop_id] = {}
                    if route_num not in stop_data[stop_id]:
                        stop_data[stop_id][route_num] = {}
                    
                    stop_data[stop_id][route_num][col_type] = times
            except (ValueError, SyntaxError, IndexError) as e:
                print(f"Error parsing column {col}: {e}")
                continue
        
        # Analyze meetings for each common stop
        for stop_id, routes_data in stop_data.items():
            if len(routes_data) >= 2:  # Only for stops with at least 2 routes
                # Get all combinations of routes at this stop
                route_combinations = list(combinations(routes_data.keys(), 2))
                
                for route1, route2 in route_combinations:
                    if ('departures' in routes_data[route1] and 
                        'arrivals' in routes_data[route2]):
                        
                        route1_departures = routes_data[route1]['departures']
                        route2_arrivals = routes_data[route2]['arrivals']
                        
                        # Check for meetings
                        meetings = check_for_meetings(route1_departures, route2_arrivals)
                        
                        # Add meeting analysis columns
                        col_prefix = f"Stop_{stop_id}_Route{route1}_Departures_Route{route2}_Arrivals"
                        result_df.at[idx, f"{col_prefix}_Meetings"] = str(meetings)
                        result_df.at[idx, f"{col_prefix}_Meet"] = "YES" if meetings else "NO"
                        
                        # Get bus groups per hour for each route
                        route1_buses_col = f"Route_{route1} Buses/Group"
                        route2_buses_col = f"Route_{route2} Buses/Group"
                        
                        route1_groups_col = f"Route_{route1} No of Groups per Hour"
                        route2_groups_col = f"Route_{route2} No of Groups per Hour"
                        
                        route1_buses = 0
                        route2_buses = 0
                        
                        # Try to get buses per group values
                        if route1_buses_col in row and pd.notna(row[route1_buses_col]):
                            route1_buses = float(row[route1_buses_col])
                        elif route1_groups_col in row and pd.notna(row[route1_groups_col]):
                            # If buses/group not available, use groups per hour as fallback
                            route1_buses = float(row[route1_groups_col])
                        
                        if route2_buses_col in row and pd.notna(row[route2_buses_col]):
                            route2_buses = float(row[route2_buses_col])
                        elif route2_groups_col in row and pd.notna(row[route2_groups_col]):
                            # If buses/group not available, use groups per hour as fallback
                            route2_buses = float(row[route2_groups_col])
                        
                        # Calculate bus groups based on meeting condition
                        if meetings:
                            # If they meet: SUM of both bus groups
                            total_buses = route1_buses + route2_buses
                            result_df.at[idx, f"{col_prefix}_BusGroups"] = total_buses
                            result_df.at[idx, f"{col_prefix}_Calculation"] = f"SUM({route1_buses}+{route2_buses})"
                        else:
                            # If they don't meet: MAX of both bus groups
                            max_buses = max(route1_buses, route2_buses)
                            result_df.at[idx, f"{col_prefix}_BusGroups"] = max_buses
                            result_df.at[idx, f"{col_prefix}_Calculation"] = f"MAX({route1_buses},{route2_buses})"
                        
                        # Store the individual bus values for reference
                        result_df.at[idx, f"{col_prefix}_Route{route1}_Buses"] = route1_buses
                        result_df.at[idx, f"{col_prefix}_Route{route2}_Buses"] = route2_buses
    
    return result_df

def process_trial_file(trial_file_path, travel_times_df, output_folder_with_common, output_folder_without_common):
    """
    Process a single trial file and add arrival times columns with dwell times
    Returns: (output_df, has_common_stops)
    """
    try:
        print(f"Processing: {trial_file_path}")
        
        trial_df = pd.read_excel(trial_file_path)
        
        output_df = trial_df.copy()
        has_common_stops = False
        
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
                has_common_stops = True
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

        # Apply meeting analysis only if there are common stops
        if has_common_stops:
            output_df = analyze_meetings_and_bus_groups(output_df)
        
        # Determine output folder based on whether common stops exist
        if has_common_stops:
            output_folder = output_folder_with_common
            folder_type = "WITH Common Stops"
        else:
            output_folder = output_folder_without_common
            folder_type = "WITHOUT Common Stops"
        
        output_filename = f"processed_{os.path.basename(trial_file_path)}"
        output_filepath = os.path.join(output_folder, output_filename)
        
        output_df.to_excel(output_filepath, index=False, engine='openpyxl')
        
        print(f"✓ Completed: {output_filename} → {folder_type}")
        return output_df, has_common_stops
        
    except Exception as e:
        print(f"✗ Error processing {trial_file_path}: {str(e)}")
        traceback.print_exc()
        return None, False

def main():
    input_folder = r"C:\Users\m.raffat\Documents\Mahawer\EL-Rahma Per Direction\Trials\Trials_Original_From_Haram\Uniform_Distribution"
    output_base_folder = r"C:\Users\m.raffat\Documents\Mahawer\EL-Rahma Per Direction\Processed_Trials"
    
    # Create two separate output folders
    output_folder_with_common = os.path.join(output_base_folder, "Trials_WITH_Common_Stops")
    output_folder_without_common = os.path.join(output_base_folder, "Trials_WITHOUT_Common_Stops")
    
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
    print(f"✓ Output folders created:")
    print(f"  - WITH Common Stops: {output_folder_with_common}")
    print(f"  - WITHOUT Common Stops: {output_folder_without_common}")
    
    # Process each trial file and count by type
    successful_processing = 0
    with_common_count = 0
    without_common_count = 0
    
    for trial_file in trial_files:
        result, has_common_stops = process_trial_file(trial_file, travel_times_df, output_folder_with_common, output_folder_without_common)
        if result is not None:
            successful_processing += 1
            if has_common_stops:
                with_common_count += 1
            else:
                without_common_count += 1
    
    print(f"\n🎉 Processing complete!")
    print(f"✓ Successfully processed: {successful_processing}/{len(trial_files)} files")
    print(f"✓ Files WITH Common Stops: {with_common_count} files")
    print(f"✓ Files WITHOUT Common Stops: {without_common_count} files")
    print(f"✓ Output locations:")
    print(f"  - WITH Common Stops: {output_folder_with_common}")
    print(f"  - WITHOUT Common Stops: {output_folder_without_common}")

# FIXED Test function - convert lists to strings to simulate real Excel data
def test_meeting_analysis():
    """
    Test the meeting analysis with the provided example data
    """
    test_data = {
        'Route_1_Stop_3972_Departures': [
            str([5.2, 8.2, 11.2, 14.2, 17.2, 20.2, 23.2, 26.2, 29.2, 32.2, 35.2, 38.2, 41.2, 44.2, 47.2, 50.2, 53.2, 56.2, 59.2, 62.2]),
            str([5.2, 8.2, 11.2, 14.2, 17.2, 20.2, 23.2, 26.2, 29.2, 32.2, 35.2, 38.2, 41.2, 44.2, 47.2, 50.2, 53.2, 56.2, 59.2, 62.2]),
            str([5.2, 8.2, 11.2, 14.2, 17.2, 20.2, 23.2, 26.2, 29.2, 32.2, 35.2, 38.2, 41.2, 44.2, 47.2, 50.2, 53.2, 56.2, 59.2, 62.2])
        ],
        'Route_2_Stop_3972_Arrivals': [
            str([2.2, 5.2, 8.2, 11.2, 14.2, 17.2, 20.2, 23.2, 26.2, 29.2, 32.2, 35.2, 38.2, 41.2, 44.2, 47.2, 50.2, 53.2, 56.2, 59.2]),
            str([2.2, 6.2, 10.2, 14.2, 18.2, 22.2, 26.2, 30.2, 34.2, 38.2, 42.2, 46.2, 50.2, 54.2, 58.2]),
            str([2.2, 7.2, 12.2, 17.2, 22.2, 27.2, 32.2, 37.2, 42.2, 47.2, 52.2, 57.2])
        ],
        'Route_1 Buses/Group': [7, 7, 7],
        'Route_2 Buses/Group': [49, 49, 49],
        'Route_1 No of Groups per Hour': [20, 20, 20],
        'Route_2 No of Groups per Hour': [20, 15, 12]
    }
    
    test_df = pd.DataFrame(test_data)
    
    print("Testing Meeting Analysis with Example Data:")
    print("=" * 50)
    
    result_df = analyze_meetings_and_bus_groups(test_df)
    
    # Display meeting analysis results
    meeting_cols = [col for col in result_df.columns if 'Meet' in col or 'BusGroups' in col or 'Calculation' in col]
    
    for idx, row in result_df.iterrows():
        print(f"\nRow {idx}:")
        for col in meeting_cols:
            if pd.notna(row[col]):
                print(f"  {col}: {row[col]}")
    
    return result_df

if __name__ == "__main__":
    # First test with the example data
    print("Testing Meeting Analysis...")
    test_result = test_meeting_analysis()
    
    print("\n" + "="*80 + "\n")
    
    # Then run the full analysis
    print("Starting Full Processing...")
    main()