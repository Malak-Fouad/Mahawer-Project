import pandas as pd
import os
from datetime import datetime
import glob

def run_fleet_simulation(from_haram_params, to_haram_params, output_dir):
    """
    Run fleet simulation for a combination of From Haram and To Haram parameters
    Supports up to 4 routes in each direction
    """
    print(f"🔧 SIMULATION: From_Haram {from_haram_params['number_of_routes']} routes × To_Haram {to_haram_params['number_of_routes']} routes")

    # Extract From Haram parameters
    from_routes = []
    for i in range(1, from_haram_params['number_of_routes'] + 1):
        route_key = f'route_{i}'
        if route_key in from_haram_params:
            from_routes.append({
                'trip_time': from_haram_params[route_key]['trip_time'],
                'headway': from_haram_params[route_key]['headway'],
                'buses_per_group': from_haram_params[route_key]['buses_per_group'],
                'num_trips': 60 // from_haram_params[route_key]['headway']  # Assuming 1-hour operation
            })

    # Extract To Haram parameters
    to_routes = []
    for i in range(1, to_haram_params['number_of_routes'] + 1):
        route_key = f'route_{i}'
        if route_key in to_haram_params:
            to_routes.append({
                'trip_time': to_haram_params[route_key]['trip_time'],
                'headway': to_haram_params[route_key]['headway'],
                'buses_per_group': to_haram_params[route_key]['buses_per_group'],
                'num_trips': 60 // to_haram_params[route_key]['headway']  # Assuming 1-hour operation
            })

    # Calculate departure schedules
    departures_from_haram = {}
    departures_to_haram = {}
    
    for i, route in enumerate(from_routes, 1):
        departures_from_haram[i] = [t * route['headway'] for t in range(route['num_trips'])]
    
    for i, route in enumerate(to_routes, 1):
        departures_to_haram[i] = [t * route['headway'] for t in range(route['num_trips'])]

    # Calculate when the last trips arrive
    last_arrivals_from_haram = []
    last_arrivals_to_haram = []
    
    for i, route in enumerate(from_routes, 1):
        if departures_from_haram[i]:
            last_arrivals_from_haram.append(departures_from_haram[i][-1] + route['trip_time'])
    
    for i, route in enumerate(to_routes, 1):
        if departures_to_haram[i]:
            last_arrivals_to_haram.append(departures_to_haram[i][-1] + route['trip_time'])

    # Simulation ends exactly when last trip arrives
    SIM_DURATION = max(last_arrivals_from_haram + last_arrivals_to_haram) if (last_arrivals_from_haram and last_arrivals_to_haram) else 0

    # INITIALIZATION
    inventory_from_haram = 0
    inventory_to_haram = 0
    generated_from_haram = 0
    generated_to_haram = 0

    arrivals_from_haram = {}
    arrivals_to_haram = {}

    # Pre-schedule all arrivals based on departures (From Haram → To Haram inventory)
    for i, route in enumerate(from_routes, 1):
        for t in departures_from_haram[i]:
            arrival_time = t + route['trip_time']
            if arrival_time <= SIM_DURATION:
                arrivals_to_haram[arrival_time] = arrivals_to_haram.get(arrival_time, 0) + route['buses_per_group']

    # Pre-schedule all arrivals based on departures (To Haram → From Haram inventory)
    for i, route in enumerate(to_routes, 1):
        for t in departures_to_haram[i]:
            arrival_time = t + route['trip_time']
            if arrival_time <= SIM_DURATION:
                arrivals_from_haram[arrival_time] = arrivals_from_haram.get(arrival_time, 0) + route['buses_per_group']

    # SIMULATION (1-minute time steps)
    timeline_data = []

    for t in range(int(SIM_DURATION) + 1):
        gen_this_minute_from_haram = 0
        gen_this_minute_to_haram = 0
        departures_from = {i: 0 for i in range(1, len(from_routes) + 1)}
        departures_to = {i: 0 for i in range(1, len(to_routes) + 1)}
        status = "-"
        
        # STEP 1: Handle arrivals first
        if t in arrivals_from_haram:
            inventory_from_haram += arrivals_from_haram[t]
            status = f"Arr From:{arrivals_from_haram[t]}"
        
        if t in arrivals_to_haram:
            inventory_to_haram += arrivals_to_haram[t]
            if status == "-":
                status = f"Arr To:{arrivals_to_haram[t]}"
            else:
                status += f" + Arr To:{arrivals_to_haram[t]}"
        
        # STEP 2: Departures from Haram (all routes)
        for i, route in enumerate(from_routes, 1):
            if t in departures_from_haram[i]:
                needed = route['buses_per_group']
                departures_from[i] = needed
                
                if inventory_from_haram >= needed:
                    inventory_from_haram -= needed
                    status = f"Dep From{i}" if status == "-" else status + f" + Dep From{i}"
                else:
                    new_buses = needed - inventory_from_haram
                    gen_this_minute_from_haram += new_buses
                    generated_from_haram += new_buses
                    inventory_from_haram = 0
                    status = f"Dep From{i}+Gen" if status == "-" else status + f" + Dep From{i}+Gen"
        
        # STEP 3: Departures to Haram (all routes)
        for i, route in enumerate(to_routes, 1):
            if t in departures_to_haram[i]:
                needed = route['buses_per_group']
                departures_to[i] = needed
                
                if inventory_to_haram >= needed:
                    inventory_to_haram -= needed
                    status = f"Dep To{i}" if status == "-" else status + f" + Dep To{i}"
                else:
                    new_buses = needed - inventory_to_haram
                    gen_this_minute_to_haram += new_buses
                    generated_to_haram += new_buses
                    inventory_to_haram = 0
                    status = f"Dep To{i}+Gen" if status == "-" else status + f" + Dep To{i}+Gen"
        
        # Collect data
        timeline_row = {
            'Time (min)': t,
            'Generated_From_Haram': gen_this_minute_from_haram,
            'Generated_To_Haram': gen_this_minute_to_haram,
            'Inventory_From_Haram': inventory_from_haram,
            'Inventory_To_Haram': inventory_to_haram,
            'Status': status
        }
        
        # Add departure columns for each route
        for i in range(1, len(from_routes) + 1):
            timeline_row[f'From_Haram_Route_{i}_Departures'] = departures_from[i]
        
        for i in range(1, len(to_routes) + 1):
            timeline_row[f'To_Haram_Route_{i}_Departures'] = departures_to[i]
        
        timeline_data.append(timeline_row)

    # Calculate summary metrics
    total_buses_moved_from_haram = sum(route['num_trips'] * route['buses_per_group'] for route in from_routes)
    total_buses_moved_to_haram = sum(route['num_trips'] * route['buses_per_group'] for route in to_routes)
    
    # Fleet size calculation (minimum buses needed)
    fleet_size = max(generated_from_haram, generated_to_haram) + inventory_from_haram + inventory_to_haram
    
    # Build summary
    summary = {
        'From_Haram_File': from_haram_params['file_name'],
        'To_Haram_File': to_haram_params['file_name'],
        'From_Haram_Routes': from_haram_params['number_of_routes'],
        'To_Haram_Routes': to_haram_params['number_of_routes'],
        'Simulation_Duration': SIM_DURATION,
        'Total_Buses_Moved_From_Haram': total_buses_moved_from_haram,
        'Total_Buses_Moved_To_Haram': total_buses_moved_to_haram,
        'Generated_At_Haram': generated_from_haram,
        'Generated_At_748': generated_to_haram,
        'Total_Buses_Generated': generated_from_haram + generated_to_haram,
        'Final_Inventory_At_Haram': inventory_from_haram,
        'Final_Inventory_At_748': inventory_to_haram,
        'Calculated_Fleet_Size': fleet_size,
    }
    
    # Add route-specific parameters to summary
    for i, route in enumerate(from_routes, 1):
        summary[f'From_Route_{i}_Headway'] = route['headway']
        summary[f'From_Route_{i}_BusesPerGroup'] = route['buses_per_group']
        summary[f'From_Route_{i}_TripTime'] = route['trip_time']
    
    for i, route in enumerate(to_routes, 1):
        summary[f'To_Route_{i}_Headway'] = route['headway']
        summary[f'To_Route_{i}_BusesPerGroup'] = route['buses_per_group']
        summary[f'To_Route_{i}_TripTime'] = route['trip_time']
    
    return summary, timeline_data

def read_from_haram_file(file_path):
    """Read and parse From Haram trial file - supports up to 4 routes"""
    df = pd.read_excel(file_path)
    params_list = []
    
    for _, row in df.iterrows():
        number_of_routes = int(row.get('Number_of_Routes', 1))
        
        params = {
            'file_name': os.path.basename(file_path),
            'trial_name': row.get('Trial_Name', ''),
            'number_of_routes': number_of_routes
        }
        
        # Extract parameters for each route
        for i in range(1, number_of_routes + 1):
            route_key = f'route_{i}'
            params[route_key] = {
                'headway': row.get(f'Route_{i} Headway (min)', 0),
                'buses_per_group': row.get(f'Route_{i} Buses/Group', 0),
                'trip_time': row.get(f'Route_{i} Trip_Time_minutes', 0)
            }
        
        # Only add if we have valid data for at least one route
        valid_data = False
        for i in range(1, number_of_routes + 1):
            route_key = f'route_{i}'
            if (params[route_key]['headway'] > 0 and 
                params[route_key]['buses_per_group'] > 0):
                valid_data = True
                break
        
        if valid_data:
            params_list.append(params)
    
    return params_list

def read_to_haram_file(file_path):
    """Read and parse To Haram trial file - supports up to 4 routes"""
    df = pd.read_excel(file_path)
    params_list = []
    
    for _, row in df.iterrows():
        number_of_routes = int(row.get('Number_of_Routes', 1))
        
        params = {
            'file_name': os.path.basename(file_path),
            'trial_name': row.get('Trial_Name', ''),
            'number_of_routes': number_of_routes
        }
        
        # Extract parameters for each route
        for i in range(1, number_of_routes + 1):
            route_key = f'route_{i}'
            params[route_key] = {
                'headway': row.get(f'Route_{i} Headway (min)', 0),
                'buses_per_group': row.get(f'Route_{i} Buses/Group', 0),
                'trip_time': row.get(f'Route_{i} Trip_Time_minutes', 0)
            }
        
        # Only add if we have valid data for at least one route
        valid_data = False
        for i in range(1, number_of_routes + 1):
            route_key = f'route_{i}'
            if (params[route_key]['headway'] > 0 and 
                params[route_key]['buses_per_group'] > 0):
                valid_data = True
                break
        
        if valid_data:
            params_list.append(params)
    
    return params_list

def create_sample_template():
    """Create a sample template file showing the required format for 4 routes"""
    template_data = {
        'Trial_Name': ['Sample_4_Routes'],
        'Number_of_Routes': [4],
        'Route_1 Headway (min)': [3],
        'Route_1 Buses/Group': [6],
        'Route_1 Trip_Time_minutes': [12.1],
        'Route_2 Headway (min)': [4],
        'Route_2 Buses/Group': [20],
        'Route_2 Trip_Time_minutes': [24.1],
        'Route_3 Headway (min)': [5],
        'Route_3 Buses/Group': [15],
        'Route_3 Trip_Time_minutes': [18.5],
        'Route_4 Headway (min)': [6],
        'Route_4 Buses/Group': [10],
        'Route_4 Trip_Time_minutes': [15.2]
    }
    
    template_df = pd.DataFrame(template_data)
    return template_df

def main():
    # Define folders
    from_haram_folder = r"C:\Users\m.raffat\Documents\Mahawer\EL-Rahma Per Direction\Trials_Original_From_Haram\Uniform_Distribution"
    to_haram_folder = r"C:\Users\m.raffat\Documents\Mahawer\EL-Rahma Per Direction\Trials_Original_To_Haram\Uniform_Distribution"
    output_dir = r"C:\Users\m.raffat\Documents\Mahawer\EL-Rahma Per Direction\Fleet_Size_Results_4_Routes"
    
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)
    
    # Create and save template
    template_df = create_sample_template()
    template_path = os.path.join(output_dir, "TEMPLATE_4_Routes_Format.xlsx")
    template_df.to_excel(template_path, index=False)
    print(f"📋 Template created: {template_path}")
    
    # Find all Excel files
    from_haram_files = glob.glob(os.path.join(from_haram_folder, "*.xlsx"))
    to_haram_files = glob.glob(os.path.join(to_haram_folder, "*.xlsx"))
    
    print(f"📁 Found {len(from_haram_files)} From Haram files")
    print(f"📁 Found {len(to_haram_files)} To Haram files")
    
    # Read all parameters
    all_from_haram_params = []
    all_to_haram_params = []
    
    for file_path in from_haram_files:
        try:
            params_list = read_from_haram_file(file_path)
            all_from_haram_params.extend(params_list)
            print(f"   📊 Read {len(params_list)} scenarios from {os.path.basename(file_path)}")
        except Exception as e:
            print(f"   ❌ Error reading {file_path}: {e}")
    
    for file_path in to_haram_files:
        try:
            params_list = read_to_haram_file(file_path)
            all_to_haram_params.extend(params_list)
            print(f"   📊 Read {len(params_list)} scenarios from {os.path.basename(file_path)}")
        except Exception as e:
            print(f"   ❌ Error reading {file_path}: {e}")
    
    # Analyze route distribution
    from_routes_count = {1: 0, 2: 0, 3: 0, 4: 0}
    to_routes_count = {1: 0, 2: 0, 3: 0, 4: 0}
    
    for params in all_from_haram_params:
        from_routes_count[params['number_of_routes']] += 1
    
    for params in all_to_haram_params:
        to_routes_count[params['number_of_routes']] += 1
    
    print(f"\n📊 From Haram Route Distribution:")
    for routes, count in from_routes_count.items():
        if count > 0:
            print(f"   {routes} route(s): {count} scenarios")
    
    print(f"📊 To Haram Route Distribution:")
    for routes, count in to_routes_count.items():
        if count > 0:
            print(f"   {routes} route(s): {count} scenarios")
    
    print(f"\n🎯 Total: {len(all_from_haram_params)} From Haram scenarios × {len(all_to_haram_params)} To Haram scenarios")
    print(f"🎯 Total combinations: {len(all_from_haram_params) * len(all_to_haram_params)}")
    
    # Run simulations for all combinations
    all_summaries = []
    combination_count = 0
    
    for from_params in all_from_haram_params:
        for to_params in all_to_haram_params:
            combination_count += 1
            print(f"\n🔧 Processing combination {combination_count}/{len(all_from_haram_params) * len(all_to_haram_params)}")
            print(f"   From: {from_params['number_of_routes']} routes, To: {to_params['number_of_routes']} routes")
            
            try:
                summary, timeline_data = run_fleet_simulation(from_params, to_params, output_dir)
                summary['Combination_ID'] = combination_count
                all_summaries.append(summary)
                
                # Save individual combination results
                combo_df = pd.DataFrame([summary])
                combo_filename = (f"Combo_{combination_count:04d}_"
                                 f"From{from_params['number_of_routes']}R_"
                                 f"To{to_params['number_of_routes']}R.xlsx")
                combo_filepath = os.path.join(output_dir, combo_filename)
                
                with pd.ExcelWriter(combo_filepath, engine='openpyxl') as writer:
                    combo_df.to_excel(writer, sheet_name='Summary', index=False)
                    pd.DataFrame(timeline_data).to_excel(writer, sheet_name='Timeline', index=False)
                    
            except Exception as e:
                print(f"   ❌ Error in combination {combination_count}: {e}")
                continue
    
    # Save comprehensive results
    if all_summaries:
        summary_df = pd.DataFrame(all_summaries)
        
        # Sort by fleet size (most efficient first)
        summary_df = summary_df.sort_values('Calculated_Fleet_Size')
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        master_filename = f"Fleet_Size_Analysis_4_Routes_{timestamp}.xlsx"
        master_filepath = os.path.join(output_dir, master_filename)
        
        with pd.ExcelWriter(master_filepath, engine='openpyxl') as writer:
            summary_df.to_excel(writer, sheet_name='All_Combinations', index=False)
            
            # Create summaries by route combination
            route_combinations = summary_df[['From_Haram_Routes', 'To_Haram_Routes']].drop_duplicates()
            
            for _, combo in route_combinations.iterrows():
                from_routes = combo['From_Haram_Routes']
                to_routes = combo['To_Haram_Routes']
                sheet_name = f"From{from_routes}_To{to_routes}"
                
                combo_data = summary_df[
                    (summary_df['From_Haram_Routes'] == from_routes) & 
                    (summary_df['To_Haram_Routes'] == to_routes)
                ].sort_values('Calculated_Fleet_Size')
                
                if not combo_data.empty:
                    combo_data.to_excel(writer, sheet_name=sheet_name, index=False)
            
            # Best overall combinations
            best_combinations = summary_df.head(50)
            best_combinations.to_excel(writer, sheet_name='Top_50_Combinations', index=False)
        
        print(f"\n✅ ANALYSIS COMPLETE!")
        print(f"📊 Total combinations processed: {len(all_summaries)}")
        print(f"💾 Master file saved: {master_filename}")
        print(f"🏆 Most efficient fleet size: {summary_df['Calculated_Fleet_Size'].min()} buses")
        print(f"📈 Average fleet size: {summary_df['Calculated_Fleet_Size'].mean():.1f} buses")
        
        # Display top 5 most efficient combinations
        print(f"\n🏅 TOP 5 MOST EFFICIENT COMBINATIONS:")
        print("=" * 100)
        for i, (_, row) in enumerate(summary_df.head().iterrows(), 1):
            print(f"{i}. Fleet Size: {row['Calculated_Fleet_Size']:3d} buses | "
                  f"From: {row['From_Haram_Routes']} route(s) | "
                  f"To: {row['To_Haram_Routes']} route(s) | "
                  f"File: {os.path.basename(row['From_Haram_File'])} × {os.path.basename(row['To_Haram_File'])}")
    
    else:
        print("❌ No successful simulations completed!")

if __name__ == "__main__":
    main()