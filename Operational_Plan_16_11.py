import math
import pandas as pd
import os
from itertools import combinations, product
import numpy as np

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

TRIP_TIMES = {
    'from_haram': {
        '747→3972→3970→3968→748': 24.1,
        '747→3970→3968→748': 20.1,
        '747→3972→3970→748': 20.1,
        '747→3970→748': 16.1,
        '747→3972→3968→748': 20.1,
        '747→3968→748': 16.1,
        '747→3972→748': 16.1,
        '747→748': 12.1
    },
    'to_haram': {
        '748→3968→3970→3972→747': 24.0,
        '748→3968→3970→747': 20.0,
        '748→3970→3972→747': 20.0,
        '748→3968→3972→747': 20.0,
        '748→3970→747': 16.0,
        '748→3968→747': 16.0,
        '748→3972→747': 16.0,
        '748→747': 12.0
    }
}

BUS_CAPACITY = 65

def get_trip_time(route_stops, direction_key):
    """Get trip time in minutes for a route based on direction"""
    route_str = "→".join(map(str, route_stops))
    return TRIP_TIMES[direction_key].get(route_str, 0)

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

def calculate_max_section_load(route_stops, allocated_od_pairs):
    """Calculate maximum section load for a route based on allocated OD pairs"""
    if len(route_stops) < 2:
        return 0, []
    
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
    section_loads = []
    max_load = 0
    
    for seg_idx in range(len(route_stops) - 1):
        from_stop = route_stops[seg_idx]
        to_stop = route_stops[seg_idx + 1]
        
        current_passengers += boarding[from_stop]
        
        section_loads.append({
            'segment': f"{from_stop}→{to_stop}",
            'load': current_passengers
        })
        
        if current_passengers > max_load:
            max_load = current_passengers
        
        current_passengers -= alighting[to_stop]
    
    return max_load, section_loads

def calculate_passenger_km_for_route(route_stops, allocated_od_pairs, direction_config):
    """Calculate passenger kilometers for a route based on allocated OD pairs"""
    if len(route_stops) < 2 or route_stops[0] != direction_config['START_STOP'] or route_stops[-1] != direction_config['END_STOP']:
        return 0, [], ""
    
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
    detailed_calculation_parts = []
    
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
        
        detailed_calculation_parts.append(f"{from_stop}→{to_stop}: {current_passengers:.0f}pax × {segment_distance:.3f}km = {segment_passenger_km:.2f}pax-km")
        
        total_passenger_km += segment_passenger_km
        current_passengers -= alighting[to_stop]
    
    detailed_calculation = f"Sum of segments: {' + '.join([f'{seg['passenger_km']:.2f}' for seg in subroute_passenger_km])} = {total_passenger_km:.2f} pax-km"
    detailed_calculation += f" | Breakdown: {', '.join(detailed_calculation_parts)}"
    
    return total_passenger_km, subroute_passenger_km, detailed_calculation

def generate_all_route_combinations(direction_config):
    """Generate all possible route combinations that serve ALL stops and ALL OD pairs"""
    all_combinations = []
    
    def generate_single_route():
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
        all_covered_stops = set()
        for route in route_combo:
            all_covered_stops.update(route)
        return all_covered_stops == set(direction_config['ALL_STOPS'])
    
    def can_serve_all_od_pairs(route_combo):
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

def calculate_demand_allocation_equal(routes, direction_config, direction_key):
    """Calculate demand allocation with equal distribution among routes"""
    demand_allocation = {}
    constant_distance = direction_config['CONSTANT_ROUTE_DISTANCE']
    
    for i, route in enumerate(routes):
        route_name = f"Route_{i+1}"
        demand_allocation[route_name] = {
            'stops': route,
            'distance': constant_distance,
            'trip_time_minutes': get_trip_time(route, direction_key),
            'desired_demand': 0,
            'max_section_load': 0,
            'section_load_details': [],
            'allocated_od_pairs': [],
            'passenger_km': 0,
            'passenger_km_calculation': "",
            'subroute_details': [],
            'desired_demand_calculation': "",
            'sum_od_trips': 0,
            'rider_ship_density': 0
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
                divided_od = od.copy()
                divided_od['ODTrips'] = trips_per_route
                demand_allocation[route_name]['allocated_od_pairs'].append(divided_od)
                demand_allocation[route_name]['sum_od_trips'] += trips_per_route
    
    for route_name, route_data in demand_allocation.items():
        max_load, section_loads = calculate_max_section_load(
            route_data['stops'], route_data['allocated_od_pairs']
        )
        route_data['desired_demand'] = max_load
        route_data['max_section_load'] = max_load
        route_data['section_load_details'] = section_loads
        route_data['rider_ship_density'] = route_data['sum_od_trips'] / route_data['distance']
        
        calc_parts = []
        for seg in section_loads:
            calc_parts.append(f"{seg['segment']}: {seg['load']:.0f}pax")
        
        route_data['desired_demand_calculation'] = f"Max section load = {max_load:.0f}pax (from: {', '.join(calc_parts)})"
        
        passenger_km, subroute_details, passenger_km_calc = calculate_passenger_km_for_route(
            route_data['stops'], route_data['allocated_od_pairs'], direction_config
        )
        route_data['passenger_km'] = passenger_km
        route_data['subroute_details'] = subroute_details
        route_data['passenger_km_calculation'] = passenger_km_calc
    
    return demand_allocation

def calculate_demand_allocation_shortest_route(routes, direction_config, direction_key):
    """Calculate demand allocation with shortest route priority"""
    demand_allocation = {}
    constant_distance = direction_config['CONSTANT_ROUTE_DISTANCE']
    
    for i, route in enumerate(routes):
        route_name = f"Route_{i+1}"
        demand_allocation[route_name] = {
            'stops': route,
            'distance': constant_distance,
            'trip_time_minutes': get_trip_time(route, direction_key),
            'desired_demand': 0,
            'max_section_load': 0,
            'section_load_details': [],
            'num_stops': len(route) - 2,
            'allocated_od_pairs': [],
            'passenger_km': 0,
            'passenger_km_calculation': "",
            'subroute_details': [],
            'desired_demand_calculation': "",
            'sum_od_trips': 0,
            'rider_ship_density': 0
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
            demand_allocation[best_route_name]['allocated_od_pairs'].append(od.copy())
            demand_allocation[best_route_name]['sum_od_trips'] += trips
    
    for route_name, route_data in demand_allocation.items():
        max_load, section_loads = calculate_max_section_load(
            route_data['stops'], route_data['allocated_od_pairs']
        )
        route_data['desired_demand'] = max_load
        route_data['max_section_load'] = max_load
        route_data['section_load_details'] = section_loads
        route_data['rider_ship_density'] = route_data['sum_od_trips'] / route_data['distance']
        
        calc_parts = []
        for seg in section_loads:
            calc_parts.append(f"{seg['segment']}: {seg['load']:.0f}pax")
        
        route_data['desired_demand_calculation'] = f"Max section load = {max_load:.0f}pax (from: {', '.join(calc_parts)})"
        
        passenger_km, subroute_details, passenger_km_calc = calculate_passenger_km_for_route(
            route_data['stops'], route_data['allocated_od_pairs'], direction_config
        )
        route_data['passenger_km'] = passenger_km
        route_data['subroute_details'] = subroute_details
        route_data['passenger_km_calculation'] = passenger_km_calc
    
    return demand_allocation

def analyze_route_with_headway(route_data, headway):
    """Analyze a single route with a specific headway - CORRECT empty seats calculation"""
    max_section_load = route_data['max_section_load']
    route_distance = route_data['distance']
    section_load_details = route_data['section_load_details']
    
    if max_section_load > 0:
        groups_per_hour = math.ceil(60 / headway)
        required_demand_per_group = max_section_load / groups_per_hour
        buses_per_group = math.ceil(required_demand_per_group / BUS_CAPACITY)
        actual_capacity_per_group = buses_per_group * BUS_CAPACITY
        total_capacity_per_hour = actual_capacity_per_group * groups_per_hour
        
        # CORRECT: Calculate empty seats for each section and sum them
        total_empty_seats = 0
        for section in section_load_details:
            section_empty = max(0, total_capacity_per_hour - section['load'])
            total_empty_seats += section_empty
        
        service_km_per_hour = groups_per_hour * buses_per_group * route_distance
        
        # NEW: Calculate sum of section loads and number of sections
        sum_section_loads = sum(section['load'] for section in section_load_details)
        num_sections = len(section_load_details)
        
        # NEW: Calculate utilization percentage (sum of section loads / (capacity per hour × number of sections))
        if total_capacity_per_hour > 0 and num_sections > 0:
            utilization_percentage = (sum_section_loads / (total_capacity_per_hour * num_sections)) * 100
        else:
            utilization_percentage = 0
            
        # NEW: Calculate system km and passenger km / system km
        system_km = route_distance * total_capacity_per_hour
        passenger_km = route_data['passenger_km']
        passenger_km_per_system_km = passenger_km / system_km if system_km > 0 else 0
        
    else:
        buses_per_group = 0
        total_capacity_per_hour = 0
        total_empty_seats = 0
        groups_per_hour = 0
        service_km_per_hour = 0
        sum_section_loads = 0
        num_sections = 0
        utilization_percentage = 0
        system_km = 0
        passenger_km_per_system_km = 0
    
    return {
        'buses_per_group': buses_per_group,
        'total_capacity_per_hour': total_capacity_per_hour,
        'empty_seats': total_empty_seats,  
        'groups_per_hour': groups_per_hour,
        'service_km_per_hour': service_km_per_hour,
        'sum_section_loads': sum_section_loads,
        'num_sections': num_sections,
        'utilization_percentage': utilization_percentage,
        'system_km': system_km,
        'passenger_km_per_system_km': passenger_km_per_system_km
    }

def analyze_multi_route_different_headways(demand_allocation, min_headway=3, max_headway=10):
    """Analyze system with multiple routes where each route can have different headways"""
    results = []
    route_names = list(demand_allocation.keys())
    
    headway_range = range(min_headway, max_headway + 1)
    headway_combinations = list(product(headway_range, repeat=len(route_names)))
    
    for headway_combo in headway_combinations:
        total_capacity = 0
        total_empty = 0
        total_passenger_km = 0
        total_service_km = 0
        total_sum_od_trips = 0
        total_rider_ship_density = 0
        total_system_km = 0
        
        # Lists to calculate statistics
        service_qualities = []
        rider_ship_densities = []
        utilization_percentages = []
        route_details = {}
        
        for i, route_name in enumerate(route_names):
            route_details[f'{route_name} Headway (min)'] = headway_combo[i]

        for i, (route_name, route_data) in enumerate(demand_allocation.items()):
            headway = headway_combo[i]
            analysis = analyze_route_with_headway(route_data, headway)
            
            # Calculate route service quality as passenger_km / 
            
            
            if analysis['service_km_per_hour'] > 0:
                route_service_quality = route_data['passenger_km'] / analysis['service_km_per_hour']
            else:
                route_service_quality = 0

            service_qualities.append(route_service_quality)
            rider_ship_densities.append(route_data['rider_ship_density'])
            utilization_percentages.append(analysis['utilization_percentage'])
            
            total_capacity += analysis['total_capacity_per_hour']
            total_empty += analysis['empty_seats']
            total_passenger_km += route_data['passenger_km']
            total_service_km += analysis['service_km_per_hour']
            total_sum_od_trips += route_data['sum_od_trips']
            total_rider_ship_density += route_data['rider_ship_density']
            total_system_km += analysis['system_km']
            
            # Existing columns
            route_details[f'{route_name} Buses/Group'] = analysis['buses_per_group']
            route_details[f'{route_name} No of Groups per Hour'] = analysis['groups_per_hour']
            route_details[f'{route_name} Capacity/hr'] = analysis['total_capacity_per_hour']
            route_details[f'{route_name} Empty/hr'] = analysis['empty_seats']
            route_details[f'{route_name} Utilization_Percentage'] = analysis['utilization_percentage']
            route_details[f'{route_name} Desired_Demand'] = route_data['desired_demand']
            route_details[f'{route_name} Desired_Demand_Calculation'] = route_data['desired_demand_calculation']
            route_details[f'{route_name} Sum_OD_Trips'] = route_data['sum_od_trips']
            route_details[f'{route_name} Rider_Ship_Density'] = route_data['rider_ship_density']
            route_details[f'{route_name} Passenger_km'] = route_data['passenger_km']
            route_details[f'{route_name} Passenger_km_Calculation'] = route_data['passenger_km_calculation']
            route_details[f'{route_name} Service_km/hr'] = analysis['service_km_per_hour']
            route_details[f'{route_name} Route_Distance'] = route_data['distance']
            route_details[f'{route_name} Service_Quality'] = route_service_quality
            route_details[f'{route_name} Trip_Time_minutes'] = route_data['trip_time_minutes']

            # NEW COLUMNS
            route_details[f'{route_name} Sum_Section_Loads'] = analysis['sum_section_loads']
            route_details[f'{route_name} Num_Sections'] = analysis['num_sections']
            route_details[f'{route_name} System_km'] = analysis['system_km']
            route_details[f'{route_name} Passenger_km_per_System_km'] = analysis['passenger_km_per_system_km']

        # Calculate statistics
        avg_service_quality = sum(service_qualities) / len(service_qualities) if service_qualities else 0
        min_service_quality = min(service_qualities) if service_qualities else 0
        max_service_quality = max(service_qualities) if service_qualities else 0
        std_service_quality = np.std(service_qualities) if service_qualities else 0
        
        avg_rider_ship_density = sum(rider_ship_densities) / len(rider_ship_densities) if rider_ship_densities else 0
        min_rider_ship_density = min(rider_ship_densities) if rider_ship_densities else 0
        max_rider_ship_density = max(rider_ship_densities) if rider_ship_densities else 0
        std_rider_ship_density = np.std(rider_ship_densities) if rider_ship_densities else 0
        
        avg_utilization_percentage = sum(utilization_percentages) / len(utilization_percentages) if utilization_percentages else 0
        min_utilization_percentage = min(utilization_percentages) if utilization_percentages else 0
        max_utilization_percentage = max(utilization_percentages) if utilization_percentages else 0
        std_utilization_percentage = np.std(utilization_percentages) if utilization_percentages else 0
        


        total_service_quality = total_passenger_km / total_service_km if total_service_km > 0 else 0

        # Existing total columns
        route_details['Total Capacity/hr'] = total_capacity
        route_details['Total Empty/hr'] = total_empty
        route_details['Total Passenger_km'] = total_passenger_km
        route_details['Total Service_km/hr'] = total_service_km
        route_details['Total Sum_OD_Trips'] = total_sum_od_trips
        route_details['Total System_km'] = total_system_km
        
        # Service Quality Statistics
        route_details['Service_Quality_Avg'] = avg_service_quality
        route_details['Service_Quality_Min'] = min_service_quality
        route_details['Service_Quality_Max'] = max_service_quality
        route_details['Service_Quality_Std'] = std_service_quality
        
        # Rider Ship Density Statistics
        route_details['Rider_Ship_Density_Avg'] = avg_rider_ship_density
        route_details['Rider_Ship_Density_Min'] = min_rider_ship_density
        route_details['Rider_Ship_Density_Max'] = max_rider_ship_density
        route_details['Rider_Ship_Density_Std'] = std_rider_ship_density
        
        # Utilization Percentage Statistics
        route_details['Utilization_Percentage_Avg'] = avg_utilization_percentage
        route_details['Utilization_Percentage_Min'] = min_utilization_percentage
        route_details['Utilization_Percentage_Max'] = max_utilization_percentage
        route_details['Utilization_Percentage_Std'] = std_utilization_percentage
        


        route_details['Total_Service_Quality'] = total_service_quality
        route_details['Headway_Combo'] = '-'.join(map(str, headway_combo))
        
        results.append(route_details)

    return pd.DataFrame(results)

def format_route_display(route):
    """Format route for display"""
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
    print(f"📊 Using MAXIMUM SECTION LOAD for desired demand calculation")

    for idx, routes in enumerate(all_route_combinations):
        base_combo_name = f"Trial_{idx+1}"
        
        print(f"\n🔍 Analyzing {base_combo_name} for {direction_name}:")
        
        for i, route in enumerate(routes):
            route_str = format_route_display(route)
            actual_distance = calculate_route_distance(route, direction_config)
            trip_time = get_trip_time(route, direction_key)
            print(f"   Route {i+1}: {route_str} | Actual Distance: {actual_distance:.3f} km | Service Distance: {direction_config['CONSTANT_ROUTE_DISTANCE']} km | Trip Time: {trip_time} min")
        
        print("   📊 Strategy 1: Equal Distribution")
        demand_allocation_equal = calculate_demand_allocation_equal(routes, direction_config, direction_key)
        
        total_max_load_equal = 0
        total_passenger_km_equal = 0
        total_sum_od_trips_equal = 0
        for route_name, data in demand_allocation_equal.items():
            stops_str = format_route_display(data['stops'])
            print(f"      {route_name}: {stops_str}")
            print(f"        Trip Time: {data['trip_time_minutes']} min | Service Distance: {data['distance']} km | Desired Demand: {data['desired_demand']:,.0f} | Sum OD Trips: {data['sum_od_trips']:,.0f} | Rider Ship Density: {data['rider_ship_density']:,.2f} pax/km")
            print(f"        {data['desired_demand_calculation']}")
            total_max_load_equal += data['desired_demand']
            total_passenger_km_equal += data['passenger_km']
            total_sum_od_trips_equal += data['sum_od_trips']
            
        print(f"      Total Desired Demand: {total_max_load_equal:,.0f}")
        print(f"      Total Passenger-km: {total_passenger_km_equal:,.2f}")
        print(f"      Total Sum OD Trips: {total_sum_od_trips_equal:,.0f}")
        
        print("   📊 Strategy 2: Shortest Route Priority")
        demand_allocation_shortest = calculate_demand_allocation_shortest_route(routes, direction_config, direction_key)
        
        total_max_load_shortest = 0
        total_passenger_km_shortest = 0
        total_sum_od_trips_shortest = 0
        for route_name, data in demand_allocation_shortest.items():
            stops_str = format_route_display(data['stops'])
            print(f"      {route_name}: {stops_str}")
            print(f"        Trip Time: {data['trip_time_minutes']} min | Service Distance: {data['distance']} km | Desired Demand: {data['desired_demand']:,.0f} | Sum OD Trips: {data['sum_od_trips']:,.0f} | Rider Ship Density: {data['rider_ship_density']:,.2f} pax/km")
            print(f"        {data['desired_demand_calculation']}")
            total_max_load_shortest += data['desired_demand']
            total_passenger_km_shortest += data['passenger_km']
            total_sum_od_trips_shortest += data['sum_od_trips']
        
        print(f"      Total Desired Demand: {total_max_load_shortest:,.0f}")
        print(f"      Total Passenger-km: {total_passenger_km_shortest:,.2f}")
        print(f"      Total Sum OD Trips: {total_sum_od_trips_shortest:,.0f}")
        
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
                f'{route_prefix} Desired_Demand',
                f'{route_prefix} Desired_Demand_Calculation',
                f'{route_prefix} Sum_OD_Trips',
                f'{route_prefix} Rider_Ship_Density',
                f'{route_prefix} Headway (min)',
                f'{route_prefix} No of Groups per Hour',
                f'{route_prefix} Buses/Group',
                f'{route_prefix} Capacity/hr',
                f'{route_prefix} Empty/hr',
                f'{route_prefix} Utilization_Percentage',
                f'{route_prefix} Passenger_km',
                f'{route_prefix} Passenger_km_Calculation',
                f'{route_prefix} Service_km/hr',
                f'{route_prefix} Route_Distance',
                f'{route_prefix} Service_Quality',
                f'{route_prefix} Trip_Time_minutes',
                # NEW COLUMNS
                f'{route_prefix} Sum_Section_Loads',
                f'{route_prefix} Num_Sections',
                f'{route_prefix} System_km',
                f'{route_prefix} Passenger_km_per_System_km'
            ])
        
        total_cols = [
            'Total Capacity/hr', 
            'Total Empty/hr', 
            'Total Passenger_km',
            'Total Service_km/hr',
            'Total Sum_OD_Trips',
            'Total System_km',
            'Total_Service_Quality',
            'Service_Quality_Avg',
            'Service_Quality_Min', 
            'Service_Quality_Max',
            'Service_Quality_Std',
            'Rider_Ship_Density_Avg',
            'Rider_Ship_Density_Min',
            'Rider_Ship_Density_Max', 
            'Rider_Ship_Density_Std',
            'Utilization_Percentage_Avg',
            'Utilization_Percentage_Min',
            'Utilization_Percentage_Max',
            'Utilization_Percentage_Std'
        ]
        
        all_cols = base_cols + route_cols + total_cols
        
        df_equal = df_equal.reindex(columns=all_cols)
        equal_filename = os.path.join(folder_equal, f"{base_combo_name}_equal.xlsx")
        df_equal.to_excel(equal_filename, index=False)
        
        df_shortest = analyze_multi_route_different_headways(demand_allocation_shortest)
        df_shortest['Trial_Name'] = f"{base_combo_name}_shortest"
        df_shortest['Number_of_Routes'] = len(routes)
        df_shortest['Allocation_Strategy'] = 'Shortest_Route_Priority'
        df_shortest['Route_Details'] = "; ".join(formatted_route_descriptions)
        df_shortest = df_shortest.reindex(columns=all_cols)
        
        shortest_filename = os.path.join(folder_shortest, f"{base_combo_name}_shortest.xlsx")
        df_shortest.to_excel(shortest_filename, index=False)

    print(f"\n✅ {direction_name} analysis completed successfully!")
    print(f"📂 Output folder: {direction_folder}")
    print(f"📊 Generated {len(all_route_combinations)} trials")

def main():
    main_folder = r"C:\Users\m.raffat\Documents\Mahawer\EL-Rahma Per Direction"
    create_folder_if_not_exists(main_folder)
    
    print("🚌 EL-Rahma Bus Route Analysis - Both Directions")
    print("=" * 50)
    print("🆕 UPDATED FEATURES:")
    print("   • Using MAXIMUM SECTION LOAD as desired demand")
    print("   • Added Trip Time for each route")
    print("   • Added Rider Ship Density calculation")
    print("   • Added detailed passenger-km calculation")
    print("   • Two service quality calculations")
    print("   • CORRECTED Utilization Percentage calculation")
    print("   • ADDED System km and Passenger km / System km calculations")
    
    for direction_key, direction_config in DIRECTIONS.items():
        print(f"\n{'='*60}")
        print(f"Analyzing {direction_config['name']} Direction")
        print(f"{'='*60}")
        analyze_direction(direction_key, direction_config, main_folder)
    
    print(f"\n🎉 All analyses completed successfully!")
    print(f"📁 Main output folder: {main_folder}")

if __name__ == "__main__":
    main()
