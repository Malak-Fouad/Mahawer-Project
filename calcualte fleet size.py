import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
import math

TRIP_TIME_FROM_HARAM_1 = 12
TRIP_TIME_FROM_HARAM_2 = 24
TRIP_TIME_TO_HARAM = 24  

HEADWAY_FROM_HARAM_1 = 3           
HEADWAY_FROM_HARAM_2 = 4           
HEADWAY_TO_HARAM = 10         

BUSES_PER_GROUP_FROM_HARAM_1 = 6  
BUSES_PER_GROUP_FROM_HARAM_2 = 20  
BUSES_PER_GROUP_TO_HARAM = 79

# Operational period
OPERATIONAL_DURATION = 60 


print("🔧 BUS MOVEMENT SIMULATION - 2 ROUTES FROM HARAM, 1 ROUTE TO HARAM")
print("=" * 70)

NUM_TRIPS_FROM_HARAM_1 = int(OPERATIONAL_DURATION / HEADWAY_FROM_HARAM_1)
NUM_TRIPS_FROM_HARAM_2 = int(OPERATIONAL_DURATION / HEADWAY_FROM_HARAM_2)
NUM_TRIPS_TO_HARAM = int(OPERATIONAL_DURATION / HEADWAY_TO_HARAM)

# Calculate departure schedules for all routes (departures before 60 minutes)
departures_from_haram_1 = [i * HEADWAY_FROM_HARAM_1 for i in range(NUM_TRIPS_FROM_HARAM_1) if i * HEADWAY_FROM_HARAM_1 < OPERATIONAL_DURATION]
departures_from_haram_2 = [i * HEADWAY_FROM_HARAM_2 for i in range(NUM_TRIPS_FROM_HARAM_2) if i * HEADWAY_FROM_HARAM_2 < OPERATIONAL_DURATION]
departures_to_haram = [i * HEADWAY_TO_HARAM for i in range(NUM_TRIPS_TO_HARAM) if i * HEADWAY_TO_HARAM < OPERATIONAL_DURATION]

NUM_TRIPS_FROM_HARAM_1 = len(departures_from_haram_1)
NUM_TRIPS_FROM_HARAM_2 = len(departures_from_haram_2)
NUM_TRIPS_TO_HARAM = len(departures_to_haram)

# Calculate when the last trips arrive (using exact decimals)
last_from_haram_1_arrival = departures_from_haram_1[-1] + TRIP_TIME_FROM_HARAM_1 if departures_from_haram_1 else 0
last_from_haram_2_arrival = departures_from_haram_2[-1] + TRIP_TIME_FROM_HARAM_2 if departures_from_haram_2 else 0
last_to_haram_arrival = departures_to_haram[-1] + TRIP_TIME_TO_HARAM if departures_to_haram else 0

# Simulation ends when last trip arrives (within operational period + trip time)
SIM_DURATION = math.ceil(max(last_from_haram_1_arrival, last_from_haram_2_arrival, last_to_haram_arrival))

print(f"OPERATIONAL PERIOD: {OPERATIONAL_DURATION} minutes")
print(f"FROM Haram Route 1: {NUM_TRIPS_FROM_HARAM_1} trips at: {[f'{t:.1f}' for t in departures_from_haram_1]} minutes")
print(f"FROM Haram Route 2: {NUM_TRIPS_FROM_HARAM_2} trips at: {[f'{t:.1f}' for t in departures_from_haram_2]} minutes")
print(f"TO Haram:           {NUM_TRIPS_TO_HARAM} trips at:   {[f'{t:.1f}' for t in departures_to_haram]} minutes")
print(f"SIMULATION DURATION: {SIM_DURATION:.1f} minutes (until last arrival)")

# -------------------------------
# INITIALIZATION
# -------------------------------
# Inventory at each location (buses available for dispatch)
inventory_from_haram = 0  # Buses at Haram available for FROM Haram trips
inventory_to_haram = 0    # Buses at 748 available for TO Haram trips

# Track buses generated (when inventory is insufficient)
generated_from_haram = 0
generated_to_haram = 0

# Track arrivals for each route with exact decimal times
arrivals_to_haram = {}  # FROM Haram trips arriving at 748
arrivals_from_haram = {}  # TO Haram trips arriving at Haram

# Pre-schedule all arrivals based on departures with exact decimal times
# FROM Haram trips arrive at 748 (add to inventory_to_haram)
for t in departures_from_haram_1:
    arrival_time = t + TRIP_TIME_FROM_HARAM_1
    arrivals_to_haram[arrival_time] = arrivals_to_haram.get(arrival_time, 0) + BUSES_PER_GROUP_FROM_HARAM_1

for t in departures_from_haram_2:
    arrival_time = t + TRIP_TIME_FROM_HARAM_2
    arrivals_to_haram[arrival_time] = arrivals_to_haram.get(arrival_time, 0) + BUSES_PER_GROUP_FROM_HARAM_2

# TO Haram trips arrive at Haram (add to inventory_from_haram)
for t in departures_to_haram:
    arrival_time = t + TRIP_TIME_TO_HARAM
    arrivals_from_haram[arrival_time] = arrivals_from_haram.get(arrival_time, 0) + BUSES_PER_GROUP_TO_HARAM

# Data collection for Excel
timeline_data = []

# -------------------------------
# SIMULATION (1-minute time steps)
# -------------------------------
print("\n🕒 TIMELINE - BUS MOVEMENTS")
print("=" * 100)
print(f"{'Time':<6} {'From_H1':<8} {'From_H2':<8} {'To_H':<8} {'Gen_From':<10} {'Gen_To':<10} {'Inv_From':<10} {'Inv_To':<10} {'Status'}")
print("-" * 100)

for t in range(int(SIM_DURATION) + 1):
    gen_this_minute_from_haram = 0
    gen_this_minute_to_haram = 0
    departure_from_haram_1 = 0
    departure_from_haram_2 = 0
    departure_to_haram = 0
    status = "-"
    
    # STEP 1: Handle arrivals first (buses completing trips) - check exact decimal times
    arrivals_this_minute = []
    
    # Check for arrivals at exact decimal times (within 0.1 minute tolerance)
    # FROM Haram trips arriving at 748 (add to inventory_to_haram)
    for arrival_time, buses in list(arrivals_to_haram.items()):
        if abs(arrival_time - t) < 0.1:  # Arrival at exact decimal time
            inventory_to_haram += buses
            arrivals_this_minute.append(f"ArrTo748:{buses}")
            # Remove this arrival from future consideration
            del arrivals_to_haram[arrival_time]
    
    # TO Haram trips arriving at Haram (add to inventory_from_haram)
    for arrival_time, buses in list(arrivals_from_haram.items()):
        if abs(arrival_time - t) < 0.1:  # Arrival at exact decimal time
            inventory_from_haram += buses
            arrivals_this_minute.append(f"ArrToHaram:{buses}")
            # Remove this arrival from future consideration
            del arrivals_from_haram[arrival_time]
    
    if arrivals_this_minute:
        status = " + ".join(arrivals_this_minute)
    
    # STEP 2: Departures FROM Haram (both routes) - only if within operational period
    if t < OPERATIONAL_DURATION:
        if t in departures_from_haram_1:
            needed = BUSES_PER_GROUP_FROM_HARAM_1
            departure_from_haram_1 = needed
            
            if inventory_from_haram >= needed:
                inventory_from_haram -= needed
                status = "DepFromR1" if status == "-" else status + " + DepFromR1"
            else:
                new_buses = needed - inventory_from_haram
                gen_this_minute_from_haram += new_buses
                generated_from_haram += new_buses
                inventory_from_haram = 0
                status = "DepFromR1+Gen" if status == "-" else status + " + DepFromR1+Gen"
        
        if t in departures_from_haram_2:
            needed = BUSES_PER_GROUP_FROM_HARAM_2
            departure_from_haram_2 = needed
            
            if inventory_from_haram >= needed:
                inventory_from_haram -= needed
                status = "DepFromR2" if status == "-" else status + " + DepFromR2"
            else:
                new_buses = needed - inventory_from_haram
                gen_this_minute_from_haram += new_buses
                generated_from_haram += new_buses
                inventory_from_haram = 0
                status = "DepFromR2+Gen" if status == "-" else status + " + DepFromR2+Gen"
    
    # STEP 3: Departures TO Haram - only if within operational period
    if t < OPERATIONAL_DURATION:
        if t in departures_to_haram:
            needed = BUSES_PER_GROUP_TO_HARAM
            departure_to_haram = needed
            
            if inventory_to_haram >= needed:
                inventory_to_haram -= needed
                status = "DepTo" if status == "-" else status + " + DepTo"
            else:
                new_buses = needed - inventory_to_haram
                gen_this_minute_to_haram += new_buses
                generated_to_haram += new_buses
                inventory_to_haram = 0
                status = "DepTo+Gen" if status == "-" else status + " + DepTo+Gen"
    
    # Print EVERY minute
    from_h1 = f"{departure_from_haram_1}" if departure_from_haram_1 > 0 else "-"
    from_h2 = f"{departure_from_haram_2}" if departure_from_haram_2 > 0 else "-"
    to_h = f"{departure_to_haram}" if departure_to_haram > 0 else "-"
    gen_from = f"+{gen_this_minute_from_haram}" if gen_this_minute_from_haram > 0 else "-"
    gen_to = f"+{gen_this_minute_to_haram}" if gen_this_minute_to_haram > 0 else "-"
    
    print(f"{t:<6} {from_h1:<8} {from_h2:<8} {to_h:<8} {gen_from:<10} {gen_to:<10} {inventory_from_haram:<10} {inventory_to_haram:<10} {status}")
    
    # Collect data for Excel
    timeline_data.append({
        'Time': t,
        'From_H1': departure_from_haram_1 if departure_from_haram_1 > 0 else '-',
        'From_H2': departure_from_haram_2 if departure_from_haram_2 > 0 else '-',
        'To_H': departure_to_haram if departure_to_haram > 0 else '-',
        'Gen_From': f"+{gen_this_minute_from_haram}" if gen_this_minute_from_haram > 0 else '-',
        'Gen_To': f"+{gen_this_minute_to_haram}" if gen_this_minute_to_haram > 0 else '-',
        'Inv_From': inventory_from_haram,
        'Inv_To': inventory_to_haram,
        'Status': status
    })

print("-" * 100)

# -------------------------------
# EXCEL OUTPUT GENERATION
# -------------------------------
def create_excel_report(timeline_data, summary_data):
    # Create DataFrame
    df = pd.DataFrame(timeline_data)
    
    # Create Excel writer
    with pd.ExcelWriter('bus_simulation_report.xlsx', engine='openpyxl') as writer:
        # Write timeline data
        df.to_excel(writer, sheet_name='Timeline', index=False)
        
        # Write summary data
        summary_df = pd.DataFrame([summary_data])
        summary_df.to_excel(writer, sheet_name='Summary', index=False)
        
        # Get workbook and worksheets
        workbook = writer.book
        timeline_sheet = writer.sheets['Timeline']
        summary_sheet = writer.sheets['Summary']
        
        # Styling for headers
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        
        # Style timeline headers
        for col in range(1, 10):  # Columns A to I
            cell = timeline_sheet.cell(1, col)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center')
        
        # Style summary headers
        for col in range(1, len(summary_data) + 1):
            cell = summary_sheet.cell(1, col)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center')
        
        # Adjust column widths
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
        
        for column in summary_sheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = (max_length + 2)
            summary_sheet.column_dimensions[column_letter].width = adjusted_width

# Prepare summary data
summary_data = {
    'Operational Period (min)': OPERATIONAL_DURATION,
    'FROM Haram Route 1 Trips': NUM_TRIPS_FROM_HARAM_1,
    'FROM Haram Route 2 Trips': NUM_TRIPS_FROM_HARAM_2,
    'TO Haram Trips': NUM_TRIPS_TO_HARAM,
    'Total FROM Haram Buses': NUM_TRIPS_FROM_HARAM_1 * BUSES_PER_GROUP_FROM_HARAM_1 + NUM_TRIPS_FROM_HARAM_2 * BUSES_PER_GROUP_FROM_HARAM_2,
    'Total TO Haram Buses': NUM_TRIPS_TO_HARAM * BUSES_PER_GROUP_TO_HARAM,
    'Grand Total Movements': (NUM_TRIPS_FROM_HARAM_1 * BUSES_PER_GROUP_FROM_HARAM_1 + 
                             NUM_TRIPS_FROM_HARAM_2 * BUSES_PER_GROUP_FROM_HARAM_2 + 
                             NUM_TRIPS_TO_HARAM * BUSES_PER_GROUP_TO_HARAM),
    'Generated at Haram': generated_from_haram,
    'Generated at 748': generated_to_haram,
    'Total Generated': generated_from_haram + generated_to_haram,
    'Final Inventory Haram': inventory_from_haram,
    'Final Inventory 748': inventory_to_haram
}

# Generate Excel report
create_excel_report(timeline_data, summary_data)
print(f"\n📊 Excel report generated: 'bus_simulation_report.xlsx'")

# -------------------------------
# RESULTS SUMMARY
# -------------------------------
print("\n📊 OPERATIONAL SUMMARY")
print("=" * 60)

total_buses_from_haram_1 = NUM_TRIPS_FROM_HARAM_1 * BUSES_PER_GROUP_FROM_HARAM_1
total_buses_from_haram_2 = NUM_TRIPS_FROM_HARAM_2 * BUSES_PER_GROUP_FROM_HARAM_2
total_buses_to_haram = NUM_TRIPS_TO_HARAM * BUSES_PER_GROUP_TO_HARAM

total_from_haram = total_buses_from_haram_1 + total_buses_from_haram_2

print(f"OPERATIONAL PERIOD: {OPERATIONAL_DURATION} minutes")
print(f"\nTRIPS COMPLETED:")
print(f"  FROM Haram Route 1: {NUM_TRIPS_FROM_HARAM_1} × {BUSES_PER_GROUP_FROM_HARAM_1} = {total_buses_from_haram_1} buses")
print(f"  FROM Haram Route 2: {NUM_TRIPS_FROM_HARAM_2} × {BUSES_PER_GROUP_FROM_HARAM_2} = {total_buses_from_haram_2} buses")
print(f"  TO Haram:           {NUM_TRIPS_TO_HARAM} × {BUSES_PER_GROUP_TO_HARAM} = {total_buses_to_haram} buses")
print(f"  TOTAL FROM Haram: {total_from_haram} buses")
print(f"  TOTAL TO Haram:   {total_buses_to_haram} buses")  
print(f"  GRAND TOTAL: {total_from_haram + total_buses_to_haram} bus movements")

print(f"\nFLEET GENERATION:")
print(f"  Generated at Haram (From): {generated_from_haram} buses")
print(f"  Generated at 748 (To):     {generated_to_haram} buses")
print(f"  Total buses generated:     {generated_from_haram + generated_to_haram} buses")

print(f"\nFINAL INVENTORY:")
print(f"  Buses at Haram (From): {inventory_from_haram}")
print(f"  Buses at 748 (To):     {inventory_to_haram}")

print(f"\nROUTE CHARACTERISTICS:")
print(f"  Route 1 FROM: {TRIP_TIME_FROM_HARAM_1}min trip, {HEADWAY_FROM_HARAM_1}min headway, {BUSES_PER_GROUP_FROM_HARAM_1} buses/trip")
print(f"  Route 2 FROM: {TRIP_TIME_FROM_HARAM_2}min trip, {HEADWAY_FROM_HARAM_2}min headway, {BUSES_PER_GROUP_FROM_HARAM_2} buses/trip") 
print(f"  Route TO:     {TRIP_TIME_TO_HARAM}min trip, {HEADWAY_TO_HARAM}min headway, {BUSES_PER_GROUP_TO_HARAM} buses/trip")

print("\n" + "=" * 70)
print("✅ SIMULATION COMPLETE - CORRECTED ARRIVAL LOGIC")
print("=" * 70)