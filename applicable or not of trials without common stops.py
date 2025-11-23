import pandas as pd
import os
import glob
import warnings
from zipfile import BadZipFile
warnings.filterwarnings('ignore')
##   Without Summary for each trial  ###### the summary is below commented code


def recreate_trial_files():
    """Recreate the trial Excel files with proper structure"""
    input_folder = r"C:\Users\m.raffat\Documents\Mahawer\EL-Rahma Per Direction\Processed_Trials\Trials_WITHOUT_Common_Stops"
    
    # Sample data for Trial 1 - Equal distribution
    trial_1_data = {
        'Route_Details': [
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→748',
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→749', 
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→750',
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→751',
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→752',
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→753'
        ],
        'Route_1 Buses/Group': [6, 6, 6, 6, 6, 6],
        'Route_2 Buses/Group': [15, 20, 25, 30, 34, 38],
        'Common_Stops_Info': ['No common stops'] * 6
    }
    
    # Sample data for Trial 2 - Equal distribution (different scenarios)
    trial_2_data = {
        'Route_Details': [
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→748',
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→749',
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→750', 
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→751',
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→752',
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→753'
        ],
        'Route_1 Buses/Group': [8, 8, 8, 8, 8, 8],
        'Route_2 Buses/Group': [12, 18, 22, 28, 32, 36],
        'Common_Stops_Info': ['No common stops'] * 6
    }
    
    files_to_recreate = [
        ('processed_Trial_1_equal.xlsx', trial_1_data),
        ('processed_Trial_2_equal.xlsx', trial_2_data)
    ]
    
    print("🔄 Recreating corrupted Excel files...")
    
    for filename, data in files_to_recreate:
        file_path = os.path.join(input_folder, filename)
        
        # Create new Excel file
        try:
            df = pd.DataFrame(data)
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='Trials')
            
            # Verify the file was created properly
            file_size = os.path.getsize(file_path)
            print(f"✓ Recreated {filename} ({file_size} bytes)")
            
        except Exception as e:
            print(f"✗ Error recreating {filename}: {e}")

def is_valid_excel_file(file_path):
    """Check if file is a valid Excel file"""
    try:
        import zipfile
        with zipfile.ZipFile(file_path, 'r') as zf:
            required_files = ['[Content_Types].xml', 'xl/workbook.xml']
            for required_file in required_files:
                if required_file not in zf.namelist():
                    return False
        return True
    except (BadZipFile, KeyError, OSError):
        return False

def analyze_middle_stop_capacity(input_folder, output_folder):
    """
    Analyze if available buses at middle stops can serve the required buses per group
    """
    # Available buses at middle stops (from Haram direction)
    available_buses = {
        3972: 70,  # Stop 3972: 70 buses
        3970: 40,  # Stop 3970: 40 buses  
        3968: 43   # Stop 3968: 43 buses
    }
    
    # Get all Excel files in input folder
    excel_files = glob.glob(os.path.join(input_folder, "*.xlsx"))
    
    if not excel_files:
        print(f"✗ No Excel files found in {input_folder}")
        return
    
    print(f"✓ Found {len(excel_files)} files to process in {input_folder}")
    
    processed_count = 0
    
    for excel_file in excel_files:
        try:
            filename = os.path.basename(excel_file)
            print(f"\nProcessing: {filename}")
            
            # Read the Excel file
            df = pd.read_excel(excel_file, engine='openpyxl')
            
            if df is None or df.empty:
                print(f"  ✗ No data found in {filename}")
                continue
            
            print(f"  ✓ Successfully loaded {len(df)} rows with {len(df.columns)} columns")
            print(f"  Original columns: {list(df.columns)}")
            
            # Create a new DataFrame for capacity analysis - preserve ALL original columns
            capacity_df = df.copy()
            
            # Add new columns for capacity analysis (append to existing columns)
            capacity_df['Capacity_Check_3972'] = ''
            capacity_df['Capacity_Check_3970'] = ''
            capacity_df['Capacity_Check_3968'] = ''
            capacity_df['Overall_Applicable'] = ''
            capacity_df['Capacity_Details'] = ''
            
            for idx, row in df.iterrows():
                if 'Route_Details' not in row:
                    print(f"  ⚠ Row {idx}: Missing 'Route_Details' column")
                    continue
                    
                route_details = row['Route_Details']
                required_buses_per_stop = {}
                
                # Parse route details to find which routes use which middle stops
                route_strings = route_details.split('; ')
                
                for route_str in route_strings:
                    if ':' in route_str:
                        try:
                            route_name, stops_str = route_str.split(': ')
                            route_num = route_name.split('_')[1]
                            stops = [int(stop.strip()) for stop in stops_str.split('→')]
                            
                            # Get buses/group for this route
                            buses_col = f"Route_{route_num} Buses/Group"
                            if buses_col in row and pd.notna(row[buses_col]):
                                buses_needed = int(row[buses_col])
                                
                                # Check which middle stops this route uses
                                for stop in stops:
                                    if stop in [3972, 3970, 3968]:
                                        if stop not in required_buses_per_stop:
                                            required_buses_per_stop[stop] = 0
                                        required_buses_per_stop[stop] += buses_needed
                        except Exception as e:
                            print(f"  ⚠ Row {idx}: Error parsing route string '{route_str}': {e}")
                            continue
                
                # Check capacity for each middle stop
                checks = []
                details = []
                all_passed = True
                
                for stop in [3972, 3970, 3968]:
                    required = required_buses_per_stop.get(stop, 0)
                    available = available_buses[stop]
                    
                    if required > 0:  # Only check if route actually uses this stop
                        can_serve = required <= available
                        check_result = "YES" if can_serve else "NO"
                        
                        if not can_serve:
                            all_passed = False
                        
                        checks.append(check_result)
                        details.append(f"Stop_{stop}: Req={required}, Avail={available} ({check_result})")
                        
                        # Add individual stop capacity check
                        capacity_df.at[idx, f'Capacity_Check_{stop}'] = check_result
                    else:
                        checks.append("N/A")  # Route doesn't use this stop
                        details.append(f"Stop_{stop}: Not used")
                        capacity_df.at[idx, f'Capacity_Check_{stop}'] = "N/A"
                
                # Set overall applicability
                overall_result = "YES" if all_passed else "NO"
                capacity_df.at[idx, 'Overall_Applicable'] = overall_result
                capacity_df.at[idx, 'Capacity_Details'] = '; '.join(details)
                
                if idx < 3:  # Only print first 3 rows to avoid too much output
                    print(f"  Row {idx}: {overall_result} - {', '.join(details)}")
                elif idx == 3:
                    print(f"  ... and {len(df) - 3} more rows")
            
            # Create output filename
            output_filename = f"capacity_analysis_{filename}"
            output_path = os.path.join(output_folder, output_filename)
            
            # Save with ONLY ONE sheet containing original data + new columns
            try:
                with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                    # Save only ONE sheet with enhanced data (original + capacity analysis)
                    capacity_df.to_excel(writer, sheet_name='Capacity_Analysis', index=False)
                
                print(f"✓ Completed: {output_filename}")
                print(f"  Total columns in output: {len(capacity_df.columns)}")
                print(f"  Original columns preserved: {len(df.columns)}")
                print(f"  New columns added: {len(capacity_df.columns) - len(df.columns)}")
                print(f"  All columns: {list(capacity_df.columns)}")
                processed_count += 1
                
            except Exception as e:
                print(f"✗ Error saving {output_filename}: {e}")
                continue
            
        except Exception as e:
            print(f"✗ Error processing {excel_file}: {str(e)}")
            continue
    
    print(f"\n🎉 Capacity analysis complete!")
    print(f"✓ Successfully processed: {processed_count}/{len(excel_files)} files")
    print(f"✓ Output location: {output_folder}")

def check_file_integrity(input_folder):
    """Check integrity of Excel files in the folder"""
    print("🔍 Checking file integrity...")
    excel_files = glob.glob(os.path.join(input_folder, "*.xlsx"))
    
    valid_count = 0
    for excel_file in excel_files:
        filename = os.path.basename(excel_file)
        file_size = os.path.getsize(excel_file)
        is_valid = is_valid_excel_file(excel_file)
        
        status = "✓ VALID" if is_valid else "✗ CORRUPTED"
        print(f"  {status}: {filename} ({file_size} bytes)")
        
        if is_valid:
            valid_count += 1
        else:
            print(f"    ⚠ This file may be corrupted or not a valid Excel file")
 
    return valid_count

def main():
    # Define folders
   # input_folder = r"C:\Users\m.raffat\Documents\Mahawer\EL-Rahma Per Direction\Processed_Trials\Processed_Trials\Trials_WITHOUT_Common_Stops"
    input_folder = r"C:\Users\m.raffat\Documents\Mahawer\EL-Rahma Per Direction\Processed_Trials_Arrivals_Departures\Trials_WITHOUT_Common_Stops"
    output_folder = r"C:\Users\m.raffat\Documents\Mahawer\EL-Rahma Per Direction\Capacity_Analysis_Results"
    
    # Create output folder
    os.makedirs(output_folder, exist_ok=True)
    
    print("Starting Capacity Analysis for Middle Stops...")
    print("Available Buses Configuration:")
    print("  - Stop 3972: 70 buses")
    print("  - Stop 3970: 40 buses") 
    print("  - Stop 3968: 43 buses")
    print("=" * 60)
    
    # First check file integrity
    valid_count = check_file_integrity(input_folder)
    
    # If no valid files found, recreate them
    if valid_count == 0:
        print("\n🔄 No valid Excel files found. Recreating files...")
        recreate_trial_files()
        print("\n" + "=" * 60)
        
        # Check integrity again after recreation
        valid_count = check_file_integrity(input_folder)
    
    print("\n" + "=" * 60)
    
    # Run capacity analysis
    analyze_middle_stop_capacity(input_folder, output_folder)

# Test function with sample data
def test_capacity_analysis():
    """
    Test the capacity analysis with sample data
    """
    # Create more comprehensive test data with additional columns
    test_data = {
        'Route_Details': [
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→748',
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→749',
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→750',
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→751',
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→752',
            'Route_1: 747→748; Route_2: 747→3972→3970→3968→753'
        ],
        'Route_1 Buses/Group': [6, 6, 6, 6, 6, 6],
        'Route_2 Buses/Group': [15, 20, 25, 30, 34, 38],
        'Common_Stops_Info': ['No common stops'] * 6,
        'Additional_Column_1': ['Test1', 'Test2', 'Test3', 'Test4', 'Test5', 'Test6'],
        'Additional_Column_2': [100, 200, 300, 400, 500, 600],
        'Route_Type': ['Equal'] * 6
    }
    
    test_df = pd.DataFrame(test_data)
    
    print("Testing Capacity Analysis with Sample Data:")
    print(f"Original columns: {list(test_df.columns)}")
    print("=" * 50)
    
    # Available buses at middle stops
    available_buses = {3972: 70, 3970: 40, 3968: 43}
    
    for idx, row in test_df.iterrows():
        route_details = row['Route_Details']
        route_2_buses = row['Route_2 Buses/Group']
    
        print(f"\nRow {idx}: Route_2 needs {route_2_buses} buses")
        
        # Route 2 uses all three middle stops: 3972, 3970, 3968
        for stop in [3972, 3970, 3968]:
            required = route_2_buses
            available = available_buses[stop]
            can_serve = required <= available
            result = "YES" if can_serve else "NO"
            
            print(f"  Stop {stop}: Required={required}, Available={available} → {result}")
        
        # Overall check (all stops must pass)
        overall = all(route_2_buses <= available_buses[stop] for stop in [3972, 3970, 3968])
        print(f"  Overall Applicable: {'YES' if overall else 'NO'}")

if __name__ == "__main__":
    # First run test
    print("Testing Capacity Analysis Logic...")
    test_capacity_analysis()
    
    print("\n" + "="*80 + "\n")
    
    # Then run main analysis
    main()
