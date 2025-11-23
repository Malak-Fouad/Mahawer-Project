import math
import pandas as pd
from itertools import combinations, product
from openpyxl.styles import Font, PatternFill, Alignment
##############################
# Uniform Balanced of Od Trips
##############################


OD_DATA = [
    {'FromStopPointNo': 747, 'ToStopPointNo': 748, 'ODTrips': 14000},
    {'FromStopPointNo': 747, 'ToStopPointNo': 3968, 'ODTrips': 1800},
    {'FromStopPointNo': 747, 'ToStopPointNo': 3970, 'ODTrips': 4000},
    {'FromStopPointNo': 747, 'ToStopPointNo': 3972, 'ODTrips': 3000},
    {'FromStopPointNo': 3968, 'ToStopPointNo': 748, 'ODTrips': 5000},
    {'FromStopPointNo': 3970, 'ToStopPointNo': 748, 'ODTrips': 6500},
    {'FromStopPointNo': 3972, 'ToStopPointNo': 748, 'ODTrips': 1000},
    {'FromStopPointNo': 3972, 'ToStopPointNo': 3970, 'ODTrips': 700},
    {'FromStopPointNo': 3972, 'ToStopPointNo': 3968, 'ODTrips': 1500},
    {'FromStopPointNo': 3970, 'ToStopPointNo': 3968, 'ODTrips': 900}
]

'''
🔍 Analyzing Trial_85:
   Route 1: 747→3968→748
   Route 2: 747→3972→3970→748
   Route 3: 747→3972→3970→3968→748
 
Route 1 Total: 4,667 + 900 + 2,500 = 8,067
Route 2 Total: 4,667 + 2,000 + 1,500 + 3,250 + 500 + 350 = 12,267
Route 3 Total: 4,667 + 900 + 2,000 + 1,500 + 2,500 + 3,250 + 500 + 350 + 1,500 + 900 = 18,067
Grand Total: 8,067 + 12,267 + 18,067 = 38,400

'''
# Calculate total demand
TOTAL_DEMAND = sum(od['ODTrips'] for od in OD_DATA)
BUS_CAPACITY = 65

ALL_STOPS = [747, 3972, 3970, 3968, 748]
START_STOP = 747
END_STOP = 748
MIDDLE_STOPS = [3972, 3970, 3968]

def generate_all_route_combinations():
    """
    Generate all possible route combinations where middle stops can be served multiple times
    Maximum 4 routes per trial
    """
    all_combinations = []
    
    def generate_single_route():
        """Generate all possible single routes from start to end with any combination of middle stops"""
        routes = []
        
        # Generate routes with different combinations of middle stops
        for r in range(0, len(MIDDLE_STOPS) + 1):
            for middle_comb in combinations(MIDDLE_STOPS, r):
                if middle_comb:
                    ordered_stops = []
                    for stop in MIDDLE_STOPS:
                        if stop in middle_comb:
                            ordered_stops.append(stop)
                    route = [START_STOP] + ordered_stops + [END_STOP]
                    routes.append(route)
                else:
                    routes.append([START_STOP, END_STOP])
        
        return routes
    
    all_possible_routes = generate_single_route()
    print(f"Generated {len(all_possible_routes)} possible single routes")
    
    # Generate combinations of 1 to 4 routes
    for num_routes in range(1, 5):
        print(f"Generating combinations with {num_routes} routes...")
        
        for route_combo in combinations(all_possible_routes, num_routes):
            # Convert to list and add to all combinations
            all_combinations.append(list(route_combo))
    
    print(f"Total route combinations generated: {len(all_combinations)}")
    return all_combinations

def calculate_demand_allocation(routes):
    """
    Calculate how demand is allocated to each route based on OD pairs
    Divide OD trips by number of routes that serve both origin and destination
    """
    demand_allocation = {}
    
    # Initialize routes with zero demand
    for i, route in enumerate(routes):
        route_name = f"Route_{i+1}"
        demand_allocation[route_name] = {
            'stops': route,
            'demand': 0
        }
    
    # For each OD pair, find all routes that can serve it and divide the trips
    for od in OD_DATA:
        from_stop = od['FromStopPointNo']
        to_stop = od['ToStopPointNo']
        trips = od['ODTrips']
        
        # Find all routes that can serve this OD pair (both stops in correct order)
        valid_routes = []
        for route_name, route_data in demand_allocation.items():
            route_stops = route_data['stops']
            
            if from_stop in route_stops and to_stop in route_stops:
                from_index = route_stops.index(from_stop)
                to_index = route_stops.index(to_stop)
                
                # Only count if destination comes after origin in the route
                if to_index > from_index:
                    valid_routes.append(route_name)
        
        # Divide trips among valid routes
        if valid_routes:
            trips_per_route = trips / len(valid_routes)
            for route_name in valid_routes:
                demand_allocation[route_name]['demand'] += trips_per_route
    
    return demand_allocation

def analyze_route_with_headway(route_data, headway):
    """
    Analyze a single route with a specific headway
    """
    demand = route_data['demand']
    
    if demand > 0:
        groups_per_hour = math.ceil(60 / headway)
        required_capacity_per_group = demand / groups_per_hour
        buses_per_group = math.ceil(required_capacity_per_group / BUS_CAPACITY)
        actual_capacity_per_group = buses_per_group * BUS_CAPACITY
        total_capacity_per_hour = actual_capacity_per_group * groups_per_hour
        empty_seats = total_capacity_per_hour - demand
    else:
        buses_per_group = 0
        total_capacity_per_hour = 0
        empty_seats = 0
        groups_per_hour = 0
    
    return {
        'buses_per_group': buses_per_group,
        'total_capacity_per_hour': total_capacity_per_hour,
        'empty_seats': empty_seats,
        'groups_per_hour': groups_per_hour
    }

def analyze_multi_route_different_headways(demand_allocation, min_headway=3, max_headway=10):
    """
    Analyze system with multiple routes where each route can have different headways
    """
    results = []
    route_names = list(demand_allocation.keys())
    
    # Generate all possible headway combinations for the routes
    headway_range = range(min_headway, max_headway + 1)
    headway_combinations = list(product(headway_range, repeat=len(route_names)))
    
    print(f"   Analyzing {len(headway_combinations)} headway combinations for {len(route_names)} routes")
    
    for headway_combo in headway_combinations:
        total_capacity = 0
        total_empty = 0
        
        route_details = {}
        
        # Store headway for each route
        for i, route_name in enumerate(route_names):
            route_details[f'{route_name} Headway (min)'] = headway_combo[i]
        
        # Analyze each route with its specific headway
        for i, (route_name, route_data) in enumerate(demand_allocation.items()):
            headway = headway_combo[i]
            analysis = analyze_route_with_headway(route_data, headway)
            
            total_capacity += analysis['total_capacity_per_hour']
            total_empty += analysis['empty_seats']
            
            # Store route analysis details
            route_details[f'{route_name} Buses/Group'] = analysis['buses_per_group']
            route_details[f'{route_name} No of Groups per Hour'] = analysis['groups_per_hour']
            route_details[f'{route_name} Capacity/hr'] = analysis['total_capacity_per_hour']
            route_details[f'{route_name} Empty/hr'] = analysis['empty_seats']
            route_details[f'{route_name} Demand'] = route_data['demand']

        route_details['Total Capacity/hr'] = total_capacity
        route_details['Total Empty/hr'] = total_empty
        
        # Add headway combination as identifier
        route_details['Headway_Combo'] = '-'.join(map(str, headway_combo))
        
        results.append(route_details)

    return pd.DataFrame(results)

def format_route_display(route):
    """
    Format route for display
    """
    return "→".join(map(str, route))

def main():
    filename = r"C:\Users\m.raffat\Documents\Mahawer\EL-Rahma Per Direction\Trialss_From_Haram.xlsx"

    all_route_combinations = generate_all_route_combinations()
    
    print(f"🔄 Generating {len(all_route_combinations)} different route combinations...")

    with pd.ExcelWriter(filename, engine='openpyxl') as writer:
        
        for idx, routes in enumerate(all_route_combinations):
            combo_name = f"Trial_{idx+1}"
            print(f"\n🔍 Analyzing {combo_name}:")
            
            # Print the routes in this combination
            for i, route in enumerate(routes):
                route_str = format_route_display(route)
                print(f"   Route {i+1}: {route_str}")
            
            # Calculate demand allocation with division
            demand_allocation = calculate_demand_allocation(routes)
            
            # Print demand allocation
            total_demand_check = 0
            route_descriptions = []
            for route_name, data in demand_allocation.items():
                stops_str = format_route_display(data['stops'])
                print(f"   {route_name}: {stops_str} | Demand: {data['demand']:,.0f}")
                total_demand_check += data['demand']
                route_descriptions.append(f"{route_name}: {stops_str}")
            
            print(f"   Total Demand in Trial: {total_demand_check:,.0f}")
            print(f"   Actual Total Demand: {TOTAL_DEMAND:,}")
            
            # Analyze system with different headways for each route
            df = analyze_multi_route_different_headways(demand_allocation)
            
            # Add combination info
            df['Trial_Name'] = combo_name
            df['Number_of_Routes'] = len(routes)
            
            # Format route descriptions
            formatted_route_descriptions = []
            for i, route in enumerate(routes):
                route_str = format_route_display(route)
                formatted_route_descriptions.append(f"Route_{i+1}: {route_str}")
            
            df['Route_Details'] = "; ".join(formatted_route_descriptions)
            
            # Define the exact columns we want to keep
            base_cols = ['Trial_Name', 'Number_of_Routes', 'Route_Details', 'Headway_Combo']
            
            # Add route-specific columns for each route in this combination
            route_cols = []
            for i in range(len(routes)):
                route_prefix = f'Route_{i+1}'
                route_cols.extend([
                    f'{route_prefix} Headway (min)',
                    f'{route_prefix} Buses/Group',
                    f'{route_prefix} No of Groups per Hour',
                    f'{route_prefix} Capacity/hr',
                    f'{route_prefix} Empty/hr',
                    f'{route_prefix} Demand'
                ])
            
            # Add total columns
            total_cols = ['Total Capacity/hr', 'Total Empty/hr']
            
            # Combine all columns and filter the dataframe
            all_cols = base_cols + route_cols + total_cols
            df = df[all_cols]
            
            # Write to Excel
            sheet_name = f"Trial_{idx+1}"
            # Shorten sheet name if too long
            if len(sheet_name) > 31:
                sheet_name = sheet_name[:31]
                
            df.to_excel(writer, sheet_name=sheet_name, index=False)

            # Excel header styling
            ws = writer.sheets[sheet_name]
            header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            header_font = Font(color="FFFFFF", bold=True)
            for col in range(1, len(df.columns) + 1):
                ws.cell(1, col).fill = header_fill
                ws.cell(1, col).font = header_font
                ws.cell(1, col).alignment = Alignment(horizontal='center')

            # Auto column width
            for column in ws.columns:
                max_length = 0
                col_letter = column[0].column_letter
                for cell in column:
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                adjusted_width = min(max_length + 2, 50)  # Limit maximum width
                ws.column_dimensions[col_letter].width = adjusted_width

    print(f"\n✅ Excel file created successfully at:\n{filename}")
    print(f"📊 Generated {len(all_route_combinations)} different trials")
    print("🚍 Middle stops can be served multiple times in different routes!")
    print(f"📈 Total system demand: {TOTAL_DEMAND:,} trips")
    print("🔢 OD trips are divided by number of routes serving both origin and destination")

if __name__ == "__main__":
    main()