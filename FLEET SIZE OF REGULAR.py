# Route parameters
TRIP_TIME_FROM_HARAM_1 = 12.1  
TRIP_TIME_FROM_HARAM_2 = 24.1  
TRIP_TIME_TO_HARAM = 24  

HEADWAY_FROM_HARAM_1 = 3           
HEADWAY_FROM_HARAM_2 = 4           
HEADWAY_TO_HARAM = 10         

BUSES_PER_GROUP_FROM_HARAM_1 = 6  
BUSES_PER_GROUP_FROM_HARAM_2 = 20  
BUSES_PER_GROUP_TO_HARAM = 79

# -------------------------------
# SCHEDULE CALCULATION
# -------------------------------
print("🔧 BUS MOVEMENT SIMULATION - 2 ROUTES FROM HARAM, 1 ROUTE TO HARAM")
print("=" * 70)

# Fixed number of trips
NUM_TRIPS_FROM_HARAM_1 = 12
NUM_TRIPS_FROM_HARAM_2 = 6
NUM_TRIPS_TO_HARAM = 6

# Calculate departure schedules for all routes
departures_from_haram_1 = [i * HEADWAY_FROM_HARAM_1 for i in range(NUM_TRIPS_FROM_HARAM_1)]
departures_from_haram_2 = [i * HEADWAY_FROM_HARAM_2 for i in range(NUM_TRIPS_FROM_HARAM_2)]
departures_to_haram = [i * HEADWAY_TO_HARAM for i in range(NUM_TRIPS_TO_HARAM)]

# Calculate when the last trips arrive (this determines end time)
last_from_haram_1_arrival = departures_from_haram_1[-1] + TRIP_TIME_FROM_HARAM_1
last_from_haram_2_arrival = departures_from_haram_2[-1] + TRIP_TIME_FROM_HARAM_2
last_to_haram_arrival = departures_to_haram[-1] + TRIP_TIME_TO_HARAM

# Simulation ends exactly when last trip arrives (no buffer)
SIM_DURATION = max(last_from_haram_1_arrival, last_from_haram_2_arrival, last_to_haram_arrival)

print(f"FROM Haram Route 1: {NUM_TRIPS_FROM_HARAM_1} trips at: {[f'{t:.1f}' for t in departures_from_haram_1]} minutes")
print(f"FROM Haram Route 2: {NUM_TRIPS_FROM_HARAM_2} trips at: {[f'{t:.1f}' for t in departures_from_haram_2]} minutes")
print(f"TO Haram:           {NUM_TRIPS_TO_HARAM} trips at:   {[f'{t:.1f}' for t in departures_to_haram]} minutes")
print(f"SIMULATION DURATION: {SIM_DURATION:.1f} minutes (automatically determined)")

# -------------------------------
# INITIALIZATION
# -------------------------------
# Inventory at each location (buses available for dispatch)
inventory_from_haram = 0  # Buses at Haram available for FROM Haram trips
inventory_to_haram = 0    # Buses at 748 available for TO Haram trips

# Track buses generated (when inventory is insufficient)
generated_from_haram = 0
generated_to_haram = 0

# Track arrivals for each route
arrivals_from_haram_1 = {}
arrivals_from_haram_2 = {}
arrivals_to_haram = {}

# Pre-schedule all arrivals based on departures
for t in departures_from_haram_1:
    arrival_time = t + TRIP_TIME_FROM_HARAM_1
    if arrival_time <= SIM_DURATION:
        arrivals_to_haram[arrival_time] = arrivals_to_haram.get(arrival_time, 0) + BUSES_PER_GROUP_FROM_HARAM_1

for t in departures_from_haram_2:
    arrival_time = t + TRIP_TIME_FROM_HARAM_2
    if arrival_time <= SIM_DURATION:
        arrivals_to_haram[arrival_time] = arrivals_to_haram.get(arrival_time, 0) + BUSES_PER_GROUP_FROM_HARAM_2

for t in departures_to_haram:
    arrival_time = t + TRIP_TIME_TO_HARAM
    if arrival_time <= SIM_DURATION:
        arrivals_from_haram_1[arrival_time] = arrivals_from_haram_1.get(arrival_time, 0) + BUSES_PER_GROUP_TO_HARAM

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
    
    # STEP 1: Handle arrivals first (buses completing trips)
    arrivals_this_minute = []
    
    # Arrivals at 748 (FROM Haram trips completing)
    if t in arrivals_to_haram:
        inventory_to_haram += arrivals_to_haram[t]
        arrivals_this_minute.append(f"ArrTo:{arrivals_to_haram[t]}")
    
    # Arrivals at Haram (TO Haram trips completing)  
    if t in arrivals_from_haram_1:
        inventory_from_haram += arrivals_from_haram_1[t]
        arrivals_this_minute.append(f"ArrFrom:{arrivals_from_haram_1[t]}")
    
    if arrivals_this_minute:
        status = " + ".join(arrivals_this_minute)
    
    # STEP 2: Departures FROM Haram (both routes)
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
    
    # STEP 3: Departures TO Haram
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

print("-" * 100)

# -------------------------------
# RESULTS SUMMARY
# -------------------------------
print("\n📊 OPERATIONAL SUMMARY")
print("=" * 60)

total_buses_from_haram_1 = NUM_TRIPS_FROM_HARAM_1 * BUSES_PER_GROUP_FROM_HARAM_1
total_buses_from_haram_2 = NUM_TRIPS_FROM_HARAM_2 * BUSES_PER_GROUP_FROM_HARAM_2
total_buses_to_haram = NUM_TRIPS_TO_HARAM * BUSES_PER_GROUP_TO_HARAM

total_from_haram = total_buses_from_haram_1 + total_buses_from_haram_2

print(f"TRIPS COMPLETED:")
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

print(f"\nSCHEDULE DETAILS:")
print(f"  Last FROM Haram R1: dep {departures_from_haram_1[-1]:.1f}min, arr {last_from_haram_1_arrival:.1f}min")
print(f"  Last FROM Haram R2: dep {departures_from_haram_2[-1]:.1f}min, arr {last_from_haram_2_arrival:.1f}min")
print(f"  Last TO Haram:      dep {departures_to_haram[-1]:.1f}min, arr {last_to_haram_arrival:.1f}min")

print("\n" + "=" * 70)
print("✅ SIMULATION COMPLETE - 2 FROM ROUTES, 1 TO ROUTE")
print("=" * 70)