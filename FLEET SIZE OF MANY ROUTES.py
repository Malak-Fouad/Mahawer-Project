import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

TRIP_TIME_FROM_HARAM_1 = 12
TRIP_TIME_FROM_HARAM_2 = 24
TRIP_TIME_TO_HARAM = 24  

HEADWAY_FROM_HARAM_1 = 3           
HEADWAY_FROM_HARAM_2 = 4           
HEADWAY_TO_HARAM = 10         

BUSES_PER_GROUP_FROM_HARAM_1 = 6  
BUSES_PER_GROUP_FROM_HARAM_2 = 20  
BUSES_PER_GROUP_TO_HARAM = 79

print("🔧 BUS MOVEMENT SIMULATION")
print("=" * 70)

# -------------------------------
# DYNAMIC OPERATIONAL DURATION CALCULATION
# -------------------------------
# Find last departures before 60 minutes
last_dep_before_60_route1 = max([t for t in range(0, 60, HEADWAY_FROM_HARAM_1)])
last_dep_before_60_route2 = max([t for t in range(0, 60, HEADWAY_FROM_HARAM_2)]) 
last_dep_before_60_to_haram = max([t for t in range(0, 60, HEADWAY_TO_HARAM)])

# Calculate arrival times for these last departures
arrival_route1 = last_dep_before_60_route1 + TRIP_TIME_FROM_HARAM_1
arrival_route2 = last_dep_before_60_route2 + TRIP_TIME_FROM_HARAM_2
arrival_to_haram = last_dep_before_60_to_haram + TRIP_TIME_TO_HARAM

# Take maximum arrival time
OPERATIONAL_DURATION = max(arrival_route1, arrival_route2, arrival_to_haram)

print(f"Last departures before 60 minutes:")
print(f"  Route 1: Time {last_dep_before_60_route1} → Arrives {arrival_route1}")
print(f"  Route 2: Time {last_dep_before_60_route2} → Arrives {arrival_route2}") 
print(f"  To Haram: Time {last_dep_before_60_to_haram} → Arrives {arrival_to_haram}")
print(f"MAXIMUM ARRIVAL TIME: {OPERATIONAL_DURATION} minutes")
print("=" * 70)

# Calculate departures within operational period
departures_from_haram_1 = [i * HEADWAY_FROM_HARAM_1 for i in range(int(OPERATIONAL_DURATION / HEADWAY_FROM_HARAM_1) + 1) if i * HEADWAY_FROM_HARAM_1 <= OPERATIONAL_DURATION]
departures_from_haram_2 = [i * HEADWAY_FROM_HARAM_2 for i in range(int(OPERATIONAL_DURATION / HEADWAY_FROM_HARAM_2) + 1) if i * HEADWAY_FROM_HARAM_2 <= OPERATIONAL_DURATION]
departures_to_haram = [i * HEADWAY_TO_HARAM for i in range(int(OPERATIONAL_DURATION / HEADWAY_TO_HARAM) + 1) if i * HEADWAY_TO_HARAM <= OPERATIONAL_DURATION]

NUM_TRIPS_FROM_HARAM_1 = len(departures_from_haram_1)
NUM_TRIPS_FROM_HARAM_2 = len(departures_from_haram_2)
NUM_TRIPS_TO_HARAM = len(departures_to_haram)

print(f"OPERATIONAL PERIOD: {OPERATIONAL_DURATION} minutes")
print(f"FROM Haram Route 1: {NUM_TRIPS_FROM_HARAM_1} trips")
print(f"FROM Haram Route 2: {NUM_TRIPS_FROM_HARAM_2} trips")
print(f"TO Haram: {NUM_TRIPS_TO_HARAM} trips")

# -------------------------------
# INITIALIZATION
# -------------------------------
inventory_from_haram = 0
inventory_to_haram = 0

# Track arrivals
arrivals_to_haram = {}
arrivals_from_haram = {}

# Pre-schedule all arrivals
for t in departures_from_haram_1:
    arrival_time = t + TRIP_TIME_FROM_HARAM_1
    if arrival_time <= OPERATIONAL_DURATION:  # Only include arrivals within operational period
        arrivals_to_haram[arrival_time] = arrivals_to_haram.get(arrival_time, 0) + BUSES_PER_GROUP_FROM_HARAM_1

for t in departures_from_haram_2:
    arrival_time = t + TRIP_TIME_FROM_HARAM_2
    if arrival_time <= OPERATIONAL_DURATION:  # Only include arrivals within operational period
        arrivals_to_haram[arrival_time] = arrivals_to_haram.get(arrival_time, 0) + BUSES_PER_GROUP_FROM_HARAM_2

for t in departures_to_haram:
    arrival_time = t + TRIP_TIME_TO_HARAM
    if arrival_time <= OPERATIONAL_DURATION:  # Only include arrivals within operational period
        arrivals_from_haram[arrival_time] = arrivals_from_haram.get(arrival_time, 0) + BUSES_PER_GROUP_TO_HARAM

# Data collection
timeline_data = []

# -------------------------------
# SIMULATION
# -------------------------------
print("\n🕒 TIMELINE - BUS MOVEMENTS")
print("=" * 80)
print(f"{'Time':<6} {'From_H1':<8} {'From_H2':<8} {'To_H':<8} {'Gen_From':<10} {'Gen_To':<10} {'Inv_From':<10} {'Inv_To':<10}")
print("-" * 80)

for t in range(OPERATIONAL_DURATION + 1):
    gen_this_minute_from_haram = 0
    gen_this_minute_to_haram = 0
    departure_from_haram_1 = 0
    departure_from_haram_2 = 0
    departure_to_haram = 0
    
    # STEP 1: Handle arrivals
    # FROM Haram trips arriving at 748
    for arrival_time, buses in list(arrivals_to_haram.items()):
        if abs(arrival_time - t) < 0.1:
            inventory_to_haram += buses
            del arrivals_to_haram[arrival_time]
    
    # TO Haram trips arriving at Haram
    for arrival_time, buses in list(arrivals_from_haram.items()):
        if abs(arrival_time - t) < 0.1:
            inventory_from_haram += buses
            del arrivals_from_haram[arrival_time]
    
    # STEP 2: Departures FROM Haram (generate buses for ALL departures)
    if t in departures_from_haram_1:
        needed = BUSES_PER_GROUP_FROM_HARAM_1
        departure_from_haram_1 = needed
        
        if inventory_from_haram >= needed:
            inventory_from_haram -= needed
        else:
            new_buses = needed - inventory_from_haram
            gen_this_minute_from_haram += new_buses
            inventory_from_haram = 0
    
    if t in departures_from_haram_2:
        needed = BUSES_PER_GROUP_FROM_HARAM_2
        departure_from_haram_2 = needed
        
        if inventory_from_haram >= needed:
            inventory_from_haram -= needed
        else:
            new_buses = needed - inventory_from_haram
            gen_this_minute_from_haram += new_buses
            inventory_from_haram = 0
    
    # STEP 3: Departures TO Haram (generate buses for ALL departures)
    if t in departures_to_haram:
        needed = BUSES_PER_GROUP_TO_HARAM
        departure_to_haram = needed
        
        if inventory_to_haram >= needed:
            inventory_to_haram -= needed
        else:
            new_buses = needed - inventory_to_haram
            gen_this_minute_to_haram += new_buses
            inventory_to_haram = 0
    
    # Print output - Show fixed bus numbers (6, 20, 79) in departure columns
    from_h1 = f"{BUSES_PER_GROUP_FROM_HARAM_1}" if departure_from_haram_1 > 0 else ""
    from_h2 = f"{BUSES_PER_GROUP_FROM_HARAM_2}" if departure_from_haram_2 > 0 else ""
    to_h = f"{BUSES_PER_GROUP_TO_HARAM}" if departure_to_haram > 0 else ""
    gen_from = f"{gen_this_minute_from_haram}" if gen_this_minute_from_haram > 0 else ""
    gen_to = f"{gen_this_minute_to_haram}" if gen_this_minute_to_haram > 0 else ""
    
    print(f"{t:<6} {from_h1:<8} {from_h2:<8} {to_h:<8} {gen_from:<10} {gen_to:<10} {inventory_from_haram:<10} {inventory_to_haram:<10}")
    
    # Collect data - Show fixed bus numbers (6, 20, 79) in departure columns
    timeline_data.append({
        'Time': t,
        'From_H1': BUSES_PER_GROUP_FROM_HARAM_1 if departure_from_haram_1 > 0 else '',
        'From_H2': BUSES_PER_GROUP_FROM_HARAM_2 if departure_from_haram_2 > 0 else '',
        'To_H': BUSES_PER_GROUP_TO_HARAM if departure_to_haram > 0 else '',
        'Gen_From': gen_this_minute_from_haram if gen_this_minute_from_haram > 0 else '',
        'Gen_To': gen_this_minute_to_haram if gen_this_minute_to_haram > 0 else '',
        'Inv_From': inventory_from_haram,
        'Inv_To': inventory_to_haram
    })

print("-" * 80)

# -------------------------------
# EXCEL OUTPUT
# -------------------------------
def create_excel_report(timeline_data):
    df = pd.DataFrame(timeline_data)
    
    with pd.ExcelWriter('bus_simulation_report.xlsx', engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Timeline', index=False)
        
        workbook = writer.book
        timeline_sheet = writer.sheets['Timeline']
        
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        
        for col in range(1, 9):  # Changed from 10 to 9 columns
            cell = timeline_sheet.cell(1, col)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center')
        
        for column in timeline_sheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = (max_length + 2)
            timeline_sheet.column_dimensions[column_letter].width = adjusted_width

create_excel_report(timeline_data)
print(f"\n📊 Excel report generated: 'bus_simulation_report.xlsx'")

# -------------------------------
# SUMMARY
# -------------------------------
print("\n📊 OPERATIONAL SUMMARY")
print("=" * 50)

total_buses_from_haram_1 = NUM_TRIPS_FROM_HARAM_1 * BUSES_PER_GROUP_FROM_HARAM_1
total_buses_from_haram_2 = NUM_TRIPS_FROM_HARAM_2 * BUSES_PER_GROUP_FROM_HARAM_2
total_buses_to_haram = NUM_TRIPS_TO_HARAM * BUSES_PER_GROUP_TO_HARAM

print(f"FROM Haram Route 1: {NUM_TRIPS_FROM_HARAM_1} × {BUSES_PER_GROUP_FROM_HARAM_1} = {total_buses_from_haram_1} buses")
print(f"FROM Haram Route 2: {NUM_TRIPS_FROM_HARAM_2} × {BUSES_PER_GROUP_FROM_HARAM_2} = {total_buses_from_haram_2} buses")
print(f"TO Haram:           {NUM_TRIPS_TO_HARAM} × {BUSES_PER_GROUP_TO_HARAM} = {total_buses_to_haram} buses")
print(f"TOTAL MOVEMENTS: {total_buses_from_haram_1 + total_buses_from_haram_2 + total_buses_to_haram} buses")


print("\n" + "=" * 70)
print("✅ SIMULATION COMPLETE")
print("=" * 70)