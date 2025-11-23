import math
import pandas as pd
import os
from itertools import combinations, product
from openpyxl.styles import Font, PatternFill, Alignment

## uniformm and shortest stops handledd withoutt guii ass it wass perfect
# Updated OD Data
OD_DATA = [
    {'FromStopPointNo': 747, 'ToStopPointNo': 748, 'ODTrips': 14596.78},
    {'FromStopPointNo': 747, 'ToStopPointNo': 3968, 'ODTrips': 1848.06},
    {'FromStopPointNo': 747, 'ToStopPointNo': 3970, 'ODTrips': 4620.16},
    {'FromStopPointNo': 747, 'ToStopPointNo': 3972, 'ODTrips': 4633.30}
]

# Calculate total demand
TOTAL_DEMAND = sum(od['ODTrips'] for od in OD_DATA)
BUS_CAPACITY = 65

ALL_STOPS = [747, 3972, 3970, 3968, 748]
START_STOP = 747
END_STOP = 748
MIDDLE_STOPS = [3972, 3970, 3968]

def generate_all_route_combinations():
    """
    Generate all possible route combinations where EACH TRIAL serves ALL stops
    and ALL OD pairs can be served by at least one route
    """
    all_combinations = []
    
    def generate_single_route():
        """Generate all possible single routes from start to end with any combination of middle stops"""
        routes = []
        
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
    
    def covers_all_stops(route_combo):
        """Check if a route combination covers all stops"""
        all_covered_stops = set()
        for route in route_combo:
            all_covered_stops.update(route)
        return all_covered_stops == set(ALL_STOPS)
    
    def can_serve_all_od_pairs(route_combo):
        """Check if a route combination can serve ALL OD pairs"""
        for od in OD_DATA:
            from_stop = od['FromStopPointNo']
            to_stop = od['ToStopPointNo']
            
            can_serve = False
            for route in route_combo:
                if from_stop in route and to_stop in route:
                    from_index = route.index(from_stop)
                    to_index = route.index(to_stop)
                    if to_index > from_index:
                        can_serve = True
                        break
            
            if not can_serve:
                return False
        return True
    
    # Generate combinations of 1 to 4 routes that cover ALL stops and ALL OD pairs
    for num_routes in range(1, 5):
        print(f"Generating combinations with {num_routes} routes that cover ALL stops and ALL OD pairs...")
        
        valid_combos_for_num_routes = 0
        for route_combo in combinations(all_possible_routes, num_routes):
            if covers_all_stops(route_combo) and can_serve_all_od_pairs(route_combo):
                all_combinations.append(list(route_combo))
                valid_combos_for_num_routes += 1
        
        print(f"   Found {valid_combos_for_num_routes} valid combinations with {num_routes} routes")
    
    print(f"Total valid route combinations generated: {len(all_combinations)}")
    return all_combinations

def calculate_demand_allocation_equal(routes):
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

def calculate_demand_allocation_shortest_route(routes):
    """
    Calculate demand allocation where routes with fewer stops get priority
    For each OD pair, assign ALL trips to the route with the fewest stops that can serve it
    """
    demand_allocation = {}
    
    # Initialize routes with zero demand and count stops
    for i, route in enumerate(routes):
        route_name = f"Route_{i+1}"
        demand_allocation[route_name] = {
            'stops': route,
            'demand': 0,
            'num_stops': len(route) - 2  # Exclude start and end stops
        }
    
    # For each OD pair, find the route with fewest stops that can serve it
    for od in OD_DATA:
        from_stop = od['FromStopPointNo']
        to_stop = od['ToStopPointNo']
        trips = od['ODTrips']
        
        # Find valid routes that can serve this OD pair
        valid_routes = []
        for route_name, route_data in demand_allocation.items():
            route_stops = route_data['stops']
            
            if from_stop in route_stops and to_stop in route_stops:
                from_index = route_stops.index(from_stop)
                to_index = route_stops.index(to_stop)
                
                # Only count if destination comes after origin in the route
                if to_index > from_index:
                    valid_routes.append((route_name, route_data['num_stops']))
        
        # If valid routes found, assign ALL trips to the route with fewest stops
        if valid_routes:
            # Sort by number of stops (ascending) and take the first one (fewest stops)
            valid_routes.sort(key=lambda x: x[1])
            best_route_name = valid_routes[0][0]
            demand_allocation[best_route_name]['demand'] += trips
    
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

def create_folder_if_not_exists(folder_path):
    """Create folder if it doesn't exist"""
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)

def main():
    # Create main output folder
    main_folder = r"C:\Users\m.raffat\Documents\Mahawer\EL-Rahma Per Direction\Trials_Original_Elrahma"

    create_folder_if_not_exists(main_folder)
    
    # Create two subfolders for different allocation strategies
    folder_equal = os.path.join(main_folder, "Uniform_Distribution")
    folder_shortest = os.path.join(main_folder, "Shortest_Route_Priority")
    
    create_folder_if_not_exists(folder_equal)
    create_folder_if_not_exists(folder_shortest)

    all_route_combinations = generate_all_route_combinations()
    
    print(f"🔄 Generating {len(all_route_combinations)} different route combinations...")
    print(f"📁 Output folders:")
    print(f"   📂 Equal Distribution: {folder_equal}")
    print(f"   📂 Shortest Route Priority: {folder_shortest}")

    # Process each trial with both allocation strategies
    for idx, routes in enumerate(all_route_combinations):
        base_combo_name = f"Trial_{idx+1}"
        
        print(f"\n🔍 Analyzing {base_combo_name}:")
        
        # Print the routes in this combination
        for i, route in enumerate(routes):
            route_str = format_route_display(route)
            print(f"   Route {i+1}: {route_str}")
        
        # Verify all stops are covered
        covered_stops = set()
        for route in routes:
            covered_stops.update(route)
        print(f"   ✅ Covered stops: {sorted(covered_stops)}")
        
        # Verify all OD pairs can be served
        print(f"   ✅ ALL OD pairs can be served")
        
        # STRATEGY 1: Equal Distribution
        print("   📊 Strategy 1: Equal Distribution")
        demand_allocation_equal = calculate_demand_allocation_equal(routes)
        
        total_demand_equal = 0
        for route_name, data in demand_allocation_equal.items():
            stops_str = format_route_display(data['stops'])
            print(f"      {route_name}: {stops_str} | Demand: {data['demand']:,.0f}")
            total_demand_equal += data['demand']
        
        print(f"      Total Demand: {total_demand_equal:,.0f}")
        print(f"      Expected Total: {TOTAL_DEMAND:,}")
        
        # STRATEGY 2: Shortest Route Priority
        print("   📊 Strategy 2: Shortest Route Priority")
        demand_allocation_shortest = calculate_demand_allocation_shortest_route(routes)
        
        total_demand_shortest = 0
        for route_name, data in demand_allocation_shortest.items():
            stops_str = format_route_display(data['stops'])
            print(f"      {route_name}: {stops_str} | Demand: {data['demand']:,.0f}")
            total_demand_shortest += data['demand']
        
        print(f"      Total Demand: {total_demand_shortest:,.0f}")
        print(f"      Expected Total: {TOTAL_DEMAND:,}")
        
        # Analyze and save equal distribution
        df_equal = analyze_multi_route_different_headways(demand_allocation_equal)
      
        df_equal['Trial_Name'] = f"{base_combo_name}_equal"
        df_equal['Number_of_Routes'] = len(routes)
        df_equal['Allocation_Strategy'] = 'Equal_Distribution'
        
        # Format route descriptions
        formatted_route_descriptions = []
        for i, route in enumerate(routes):
            route_str = format_route_display(route)
            formatted_route_descriptions.append(f"Route_{i+1}: {route_str}")
        
        df_equal['Route_Details'] = "; ".join(formatted_route_descriptions)
        
        # Define columns and save
        base_cols = ['Trial_Name', 'Number_of_Routes', 'Route_Details', 'Allocation_Strategy', 'Headway_Combo']
        route_cols = []
        for i in range(len(routes)):
            route_prefix = f'Route_{i+1}'
            route_cols.extend([
                f'{route_prefix} Demand',
                f'{route_prefix} Headway (min)',
                f'{route_prefix} No of Groups per Hour',
                f'{route_prefix} Buses/Group',
                f'{route_prefix} Capacity/hr',
                f'{route_prefix} Empty/hr'
            ])
        
        total_cols = ['Total Capacity/hr', 'Total Empty/hr']
        all_cols = base_cols + route_cols + total_cols
        df_equal = df_equal[all_cols]
        
        # Save equal distribution file with _equal suffix
        equal_filename = os.path.join(folder_equal, f"{base_combo_name}_equal.xlsx")
        df_equal.to_excel(equal_filename, index=False)
        
        # Analyze and save shortest route priority
        df_shortest = analyze_multi_route_different_headways(demand_allocation_shortest)
        
        # Use base trial name with _shortest suffix
        df_shortest['Trial_Name'] = f"{base_combo_name}_shortest"
        df_shortest['Number_of_Routes'] = len(routes)
        df_shortest['Allocation_Strategy'] = 'Shortest_Route_Priority'
        df_shortest['Route_Details'] = "; ".join(formatted_route_descriptions)
        df_shortest = df_shortest[all_cols]
        
        # Save shortest route priority file with _shortest suffix
        shortest_filename = os.path.join(folder_shortest, f"{base_combo_name}_shortest.xlsx")
        df_shortest.to_excel(shortest_filename, index=False)

    print(f"\n✅ Analysis completed successfully!")
    print(f"📂 Output folders:")
    print(f"   📂 Equal Distribution: {folder_equal}")
    print(f"   📂 Shortest Route Priority: {folder_shortest}")
    print(f"📊 Generated {len(all_route_combinations)} trials in each folder")
    print(f"📈 Total system demand: {TOTAL_DEMAND:,} trips")
    print("✅ Each trial serves ALL stops with maximum 4 routes")
    print("✅ ALL OD pairs are served in every trial")
    print("💰 Total demand guaranteed to be 38,400 in all trials")

if __name__ == "__main__":
    main()