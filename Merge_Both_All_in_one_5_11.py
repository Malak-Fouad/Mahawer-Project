import math
import pandas as pd
import os
from itertools import combinations, product


DIRECTIONS = {
    'from_haram': {
        'name': 'From_Haram',
        'OD_DATA': [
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
        ],
        'ALL_STOPS': [747, 3972, 3970, 3968, 748],
        'START_STOP': 747,
        'END_STOP': 748,
        'MIDDLE_STOPS': [3972, 3970, 3968],
        'BASE_DISTANCES': {
            (747, 3972): 1.832,
            (3972, 3970): 0.296,
            (3970, 3968): 0.909,
            (3968, 748): 0.388
        },
        'CONSTANT_ROUTE_DISTANCE': 3.425
    },
    'to_haram': {
        'name': 'To_Haram',
        'OD_DATA': [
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
        ],
        'ALL_STOPS': [748, 3968, 3970, 3972, 747],
        'START_STOP': 748,
        'END_STOP': 747,
        'MIDDLE_STOPS': [3968, 3970, 3972],
        'BASE_DISTANCES': {
            (748, 3968): 0.369,
            (3968, 3970): 0.885,
            (3970, 3972): 0.291,
            (3972, 747): 1.8
        },
        'CONSTANT_ROUTE_DISTANCE': 3.345
    }
}

BUS_CAPACITY = 65

def calculate_route_distance(route_stops, direction_config):
    """Calculate total distance for a route by summing consecutive segments"""
    total_distance = 0
    for i in range(len(route_stops) - 1):
        from_stop = route_stops[i]
        to_stop = route_stops[i + 1]
        
        if (from_stop, to_stop) in direction_config['BASE_DISTANCES']:
            total_distance += direction_config['BASE_DISTANCES'][(from_stop, to_stop)]
        else:
            path_distance = find_path_distance(from_stop, to_stop, direction_config)
            total_distance += path_distance
    
    return total_distance

def find_path_distance(from_stop, to_stop, direction_config):
    """Find distance between any two stops using the available segments"""
    if from_stop == to_stop:
        return 0
    
    if (from_stop, to_stop) in direction_config['BASE_DISTANCES']:
        return direction_config['BASE_DISTANCES'][(from_stop, to_stop)]
    
    all_stops_order = direction_config['ALL_STOPS']
    
    from_index = all_stops_order.index(from_stop)
    to_index = all_stops_order.index(to_stop)
    
    if from_index < to_index:
        path_distance = 0
        for i in range(from_index, to_index):
            segment = (all_stops_order[i], all_stops_order[i + 1])
            if segment in direction_config['BASE_DISTANCES']:
                path_distance += direction_config['BASE_DISTANCES'][segment]
            else:
                return float('inf')  
        return path_distance
    else:
        return float('inf')

def calculate_passenger_km_for_route(route_stops, allocated_od_pairs, direction_config):
    """
    Calculate passenger kilometers for a route based on SPECIFIC allocated OD pairs
    """
    if len(route_stops) < 2 or route_stops[0] != direction_config['START_STOP'] or route_stops[-1] != direction_config['END_STOP']:
        return 0, []
    
    total_passenger_km = 0
    subroute_passenger_km = []
    
    boarding = {stop: 0 for stop in route_stops}
    alighting = {stop: 0 for stop in route_stops}
    
    for od in allocated_od_pairs:
        od_from = od['FromStopPointNo']
        od_to = od['ToStopPointNo']
        od_trips = od['ODTrips']
        
        if od_from in route_stops and od_to in route_stops:
            from_index = route_stops.index(od_from)
            to_index = route_stops.index(od_to)
            
            if to_index > from_index:
                boarding[od_from] += od_trips
                alighting[od_to] += od_trips

    current_passengers = 0
    
    for seg_idx in range(len(route_stops) - 1):
        from_stop = route_stops[seg_idx]
        to_stop = route_stops[seg_idx + 1]
        
        current_passengers += boarding[from_stop]
        
        segment_distance = find_path_distance(from_stop, to_stop, direction_config)
        
        if segment_distance == float('inf'):
            continue

        segment_passenger_km = current_passengers * segment_distance
        
        subroute_passenger_km.append({
            'segment': f"{from_stop}→{to_stop}",
            'passengers_on_board': current_passengers,
            'segment_distance': segment_distance,
            'passenger_km': segment_passenger_km
        })
        total_passenger_km += segment_passenger_km
        current_passengers -= alighting[to_stop]
    
    return total_passenger_km, subroute_passenger_km

def generate_all_route_combinations(direction_config):
    """
    Generate all possible route combinations where EACH TRIAL serves ALL stops
    and ALL OD pairs can be served by at least one route
    """
    all_combinations = []
    
    def generate_single_route():
        """Generate all possible single routes from start to end with any combination of middle stops"""
        routes = []
        middle_stops = direction_config['MIDDLE_STOPS']
        start_stop = direction_config['START_STOP']
        end_stop = direction_config['END_STOP']
        
        for r in range(0, len(middle_stops) + 1):
            for middle_comb in combinations(middle_stops, r):
                if middle_comb:
                    ordered_stops = []
                    for stop in middle_stops:
                        if stop in middle_comb:
                            ordered_stops.append(stop)
                    route = [start_stop] + ordered_stops + [end_stop]
                    routes.append(route)
                else:
                    routes.append([start_stop, end_stop])
        
        return routes
    
    all_possible_routes = generate_single_route()
    print(f"Generated {len(all_possible_routes)} possible single routes")
    
    def covers_all_stops(route_combo):
        """Check if a route combination covers all stops"""
        all_covered_stops = set()
        for route in route_combo:
            all_covered_stops.update(route)
        return all_covered_stops == set(direction_config['ALL_STOPS'])
    
    def can_serve_all_od_pairs(route_combo):
        """Check if a route combination can serve ALL OD pairs"""
        for od in direction_config['OD_DATA']:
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

def calculate_demand_allocation_equal(routes, direction_config):
    """
    Calculate how demand is allocated to each route based on OD pairs
    Divide OD trips by number of routes that serve both origin and destination
    """
    demand_allocation = {}
    constant_distance = direction_config['CONSTANT_ROUTE_DISTANCE']
    
    for i, route in enumerate(routes):
        route_name = f"Route_{i+1}"
        demand_allocation[route_name] = {
            'stops': route,
            'distance': constant_distance,
            'demand': 0,
            'allocated_od_pairs': [], 
            'passenger_km': 0,
            'subroute_details': []
        }
    
    for od in direction_config['OD_DATA']:
        from_stop = od['FromStopPointNo']
        to_stop = od['ToStopPointNo']
        trips = od['ODTrips']
        
        valid_routes = []
        for route_name, route_data in demand_allocation.items():
            route_stops = route_data['stops']
            
            if from_stop in route_stops and to_stop in route_stops:
                from_index = route_stops.index(from_stop)
                to_index = route_stops.index(to_stop)
                
                if to_index > from_index:
                    valid_routes.append(route_name)
        
        if valid_routes:
            trips_per_route = trips / len(valid_routes)
            for route_name in valid_routes:
                demand_allocation[route_name]['demand'] += trips_per_route
                divided_od = od.copy()
                divided_od['ODTrips'] = trips_per_route
                demand_allocation[route_name]['allocated_od_pairs'].append(divided_od)
    
    for route_name, route_data in demand_allocation.items():
        passenger_km, subroute_details = calculate_passenger_km_for_route(
            route_data['stops'], route_data['allocated_od_pairs'], direction_config
        )
        route_data['passenger_km'] = passenger_km
        route_data['subroute_details'] = subroute_details
    
    return demand_allocation

def calculate_demand_allocation_shortest_route(routes, direction_config):
    """
    Calculate demand allocation where routes with fewer stops get priority
    For each OD pair, assign ALL trips to the route with the fewest stops that can serve it
    """
    demand_allocation = {}
    constant_distance = direction_config['CONSTANT_ROUTE_DISTANCE']
    
    for i, route in enumerate(routes):
        route_name = f"Route_{i+1}"
        demand_allocation[route_name] = {
            'stops': route,
            'distance': constant_distance,
            'demand': 0,
            'num_stops': len(route) - 2,  
            'allocated_od_pairs': [], 
            'passenger_km': 0,
            'subroute_details': []
        }
    
    for od in direction_config['OD_DATA']:
        from_stop = od['FromStopPointNo']
        to_stop = od['ToStopPointNo']
        trips = od['ODTrips']
        
        valid_routes = []
        for route_name, route_data in demand_allocation.items():
            route_stops = route_data['stops']
            
            if from_stop in route_stops and to_stop in route_stops:
                from_index = route_stops.index(from_stop)
                to_index = route_stops.index(to_stop)
                
                if to_index > from_index:
                    valid_routes.append((route_name, route_data['num_stops']))
        
        if valid_routes:
            valid_routes.sort(key=lambda x: x[1])
            best_route_name = valid_routes[0][0]
            demand_allocation[best_route_name]['demand'] += trips
            demand_allocation[best_route_name]['allocated_od_pairs'].append(od.copy())
    
    for route_name, route_data in demand_allocation.items():
        passenger_km, subroute_details = calculate_passenger_km_for_route(
            route_data['stops'], route_data['allocated_od_pairs'], direction_config
        )
        route_data['passenger_km'] = passenger_km
        route_data['subroute_details'] = subroute_details
    
    return demand_allocation

def analyze_route_with_headway(route_data, headway):
    """
    Analyze a single route with a specific headway
    """
    demand = route_data['demand']
    route_distance = route_data['distance']
    
    if demand > 0:
        groups_per_hour = math.ceil(60 / headway)
        required_capacity_per_group = demand / groups_per_hour
        buses_per_group = math.ceil(required_capacity_per_group / BUS_CAPACITY)
        actual_capacity_per_group = buses_per_group * BUS_CAPACITY
        total_capacity_per_hour = actual_capacity_per_group * groups_per_hour
        empty_seats = total_capacity_per_hour - demand
        service_km_per_hour = groups_per_hour * buses_per_group * route_distance
    else:
        buses_per_group = 0
        total_capacity_per_hour = 0
        empty_seats = 0
        groups_per_hour = 0
        service_km_per_hour = 0
    
    return {
        'buses_per_group': buses_per_group,
        'total_capacity_per_hour': total_capacity_per_hour,
        'empty_seats': empty_seats,
        'groups_per_hour': groups_per_hour,
        'service_km_per_hour': service_km_per_hour
    }

def analyze_multi_route_different_headways(demand_allocation, min_headway=3, max_headway=10):
    """
    Analyze system with multiple routes where each route can have different headways
    """
    results = []
    route_names = list(demand_allocation.keys())
    
    headway_range = range(min_headway, max_headway + 1)
    headway_combinations = list(product(headway_range, repeat=len(route_names)))
    
    print(f"   Analyzing {len(headway_combinations)} headway combinations for {len(route_names)} routes")
    
    for headway_combo in headway_combinations:
        total_capacity = 0
        total_empty = 0
        total_passenger_km = 0
        total_service_km = 0
        
        route_details = {}
        
        for i, route_name in enumerate(route_names):
            route_details[f'{route_name} Headway (min)'] = headway_combo[i]
        
        for i, (route_name, route_data) in enumerate(demand_allocation.items()):
            headway = headway_combo[i]
            analysis = analyze_route_with_headway(route_data, headway)
            
            total_capacity += analysis['total_capacity_per_hour']
            total_empty += analysis['empty_seats']
            total_passenger_km += route_data['passenger_km']
            total_service_km += analysis['service_km_per_hour']
            
            route_details[f'{route_name} Buses/Group'] = analysis['buses_per_group']
            route_details[f'{route_name} No of Groups per Hour'] = analysis['groups_per_hour']
            route_details[f'{route_name} Capacity/hr'] = analysis['total_capacity_per_hour']
            route_details[f'{route_name} Empty/hr'] = analysis['empty_seats']
            route_details[f'{route_name} Demand'] = route_data['demand']
            route_details[f'{route_name} Passenger_km'] = route_data['passenger_km']
            route_details[f'{route_name} Service_km/hr'] = analysis['service_km_per_hour']
            route_details[f'{route_name} Route_Distance'] = route_data['distance']

        route_details['Total Capacity/hr'] = total_capacity
        route_details['Total Empty/hr'] = total_empty
        route_details['Total Passenger_km'] = total_passenger_km
        route_details['Total Service_km/hr'] = total_service_km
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

def analyze_direction(direction_key, direction_config, main_folder):
    """Analyze a specific direction"""
    direction_name = direction_config['name']
    direction_folder = os.path.join(main_folder, f"Trials_Original_{direction_name}")
    
    create_folder_if_not_exists(direction_folder)
    
    folder_equal = os.path.join(direction_folder, "Uniform_Distribution")
    folder_shortest = os.path.join(direction_folder, "Shortest_Route_Priority")
    
    create_folder_if_not_exists(folder_equal)
    create_folder_if_not_exists(folder_shortest)

    all_route_combinations = generate_all_route_combinations(direction_config)
    
    print(f"🔄 Generating {len(all_route_combinations)} different route combinations for {direction_name}...")
    print(f"📁 Output folders:")
    print(f"   📂 Equal Distribution: {folder_equal}")
    print(f"   📂 Shortest Route Priority: {folder_shortest}")
    print(f"📏 Constant Route Distance: {direction_config['CONSTANT_ROUTE_DISTANCE']} km")

    for idx, routes in enumerate(all_route_combinations):
        base_combo_name = f"Trial_{idx+1}"
        
        print(f"\n🔍 Analyzing {base_combo_name} for {direction_name}:")
        
        for i, route in enumerate(routes):
            route_str = format_route_display(route)
            actual_distance = calculate_route_distance(route, direction_config)
            print(f"   Route {i+1}: {route_str} | Actual Distance: {actual_distance:.3f} km | Service Distance: {direction_config['CONSTANT_ROUTE_DISTANCE']} km")
        
        print("   📊 Strategy 1: Equal Distribution")
        demand_allocation_equal = calculate_demand_allocation_equal(routes, direction_config)
        
        total_demand_equal = 0
        total_passenger_km_equal = 0
        for route_name, data in demand_allocation_equal.items():
            stops_str = format_route_display(data['stops'])
            print(f"      {route_name}: {stops_str} | Service Distance: {data['distance']} km | Demand: {data['demand']:,.0f} | Passenger-km: {data['passenger_km']:,.2f}")
            total_demand_equal += data['demand']
            total_passenger_km_equal += data['passenger_km']
            
        print(f"      Total Demand: {total_demand_equal:,.0f}")
        print(f"      Total Passenger-km: {total_passenger_km_equal:,.2f}")
        print(f"      Expected Total Demand: {sum(od['ODTrips'] for od in direction_config['OD_DATA']):,}")
        
        print("   📊 Strategy 2: Shortest Route Priority")
        demand_allocation_shortest = calculate_demand_allocation_shortest_route(routes, direction_config)
        
        total_demand_shortest = 0
        total_passenger_km_shortest = 0
        for route_name, data in demand_allocation_shortest.items():
            stops_str = format_route_display(data['stops'])
            print(f"      {route_name}: {stops_str} | Service Distance: {data['distance']} km | Demand: {data['demand']:,.0f} | Passenger-km: {data['passenger_km']:,.2f}")
            total_demand_shortest += data['demand']
            total_passenger_km_shortest += data['passenger_km']
        
        print(f"      Total Demand: {total_demand_shortest:,.0f}")
        print(f"      Total Passenger-km: {total_passenger_km_shortest:,.2f}")
        print(f"      Expected Total Demand: {sum(od['ODTrips'] for od in direction_config['OD_DATA']):,}")
        
        # Analyze and save equal distribution results
        df_equal = analyze_multi_route_different_headways(demand_allocation_equal)
        df_equal['Trial_Name'] = f"{base_combo_name}_equal"
        df_equal['Number_of_Routes'] = len(routes)
        df_equal['Allocation_Strategy'] = 'Equal_Distribution'
        
        formatted_route_descriptions = []
        for i, route in enumerate(routes):
            route_str = format_route_display(route)
            formatted_route_descriptions.append(f"Route_{i+1}: {route_str}")
        
        df_equal['Route_Details'] = "; ".join(formatted_route_descriptions)
        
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
                f'{route_prefix} Empty/hr',
                f'{route_prefix} Passenger_km',
                f'{route_prefix} Service_km/hr',
                f'{route_prefix} Route_Distance'
            ])
        
        total_cols = ['Total Capacity/hr', 'Total Empty/hr', 'Total Passenger_km', 'Total Service_km/hr']
        all_cols = base_cols + route_cols + total_cols
        
        df_equal = df_equal[all_cols]
        equal_filename = os.path.join(folder_equal, f"{base_combo_name}_equal.xlsx")
        df_equal.to_excel(equal_filename, index=False)
        
        # Analyze and save shortest route priority results
        df_shortest = analyze_multi_route_different_headways(demand_allocation_shortest)
        df_shortest['Trial_Name'] = f"{base_combo_name}_shortest"
        df_shortest['Number_of_Routes'] = len(routes)
        df_shortest['Allocation_Strategy'] = 'Shortest_Route_Priority'
        df_shortest['Route_Details'] = "; ".join(formatted_route_descriptions)
        df_shortest = df_shortest[all_cols]
        
        shortest_filename = os.path.join(folder_shortest, f"{base_combo_name}_shortest.xlsx")
        df_shortest.to_excel(shortest_filename, index=False)

    print(f"\n✅ {direction_name} analysis completed successfully!")
    print(f"📂 Output folder: {direction_folder}")
    print(f"📊 Generated {len(all_route_combinations)} trials")
    print(f"📏 Constant Service Distance used: {direction_config['CONSTANT_ROUTE_DISTANCE']} km")

def main():
    main_folder = r"C:\Users\m.raffat\Documents\Mahawer\EL-Rahma Per Direction"
    create_folder_if_not_exists(main_folder)
    
    print("🚌 EL-Rahma Bus Route Analysis - Both Directions")
    print("=" * 50)
    
    # Analyze both directions
    for direction_key, direction_config in DIRECTIONS.items():
        print(f"\n{'='*60}")
        print(f"Analyzing {direction_config['name']} Direction")
        print(f"{'='*60}")
        analyze_direction(direction_key, direction_config, main_folder)
    
    print(f"\n🎉 All analyses completed successfully!")
    print(f"📁 Main output folder: {main_folder}")

if __name__ == "__main__":
    main()