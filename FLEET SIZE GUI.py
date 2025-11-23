import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
import math
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import os

class BusSimulationGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Bus Movement Simulation - Dark Theme")
        self.root.geometry("1200x800")
        
        # Variables
        self.from_routes_count = tk.IntVar(value=2)
        self.to_routes_count = tk.IntVar(value=1)
        self.operational_duration = tk.IntVar(value=60)
        
        # Data storage for routes
        self.from_routes_data = []
        self.to_routes_data = []
        self.timeline_data = []
        self.simulation_results = {}
        
        self.configure_dark_theme()
        self.create_widgets()
    
    def configure_dark_theme(self):
        style = ttk.Style()
        
        bg_color = '#2b2b2b'
        dark_grey = '#3c3f41'
        medium_grey = '#555555'
        light_grey = '#bbbbbb'
        accent_color = '#4ec9b0'
        
        style.theme_use('default')
        
        style.configure('TFrame', background=bg_color)
        style.configure('TLabel', background=bg_color, foreground=light_grey, font=('Arial', 10))
        style.configure('TButton', background=dark_grey, foreground=light_grey, 
                       font=('Arial', 10, 'bold'), borderwidth=1, focusthickness=3, focuscolor='none')
        style.configure('TLabelframe', background=bg_color, foreground=accent_color, font=('Arial', 11, 'bold'))
        style.configure('TLabelframe.Label', background=bg_color, foreground=accent_color)
        
        style.configure('Treeview', 
                       background=dark_grey,
                       foreground=light_grey,
                       fieldbackground=dark_grey,
                       font=('Arial', 9))
        
        style.configure('Treeview.Heading', 
                       background=medium_grey,
                       foreground=light_grey,
                       font=('Arial', 10, 'bold'))
        
        style.map('Treeview', background=[('selected', '#0d3d56')])
        style.map('TButton', background=[('active', '#555555')])
        
        # Configure custom styles
        style.configure('Title.TLabel', background=bg_color, foreground=accent_color, font=('Arial', 16, 'bold'))
        style.configure('Header.TLabel', background=bg_color, foreground=light_grey, font=('Arial', 9, 'bold'))
        style.configure('Accent.TButton', background=accent_color, foreground=bg_color, font=('Arial', 10, 'bold'))
    
    def create_widgets(self):
        # Configure root background
        self.root.configure(bg='#2b2b2b')
        
        # Main frame
        main_frame = ttk.Frame(self.root, padding="15")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        title_label = tk.Label(main_frame, text="🚌 Bus Movement Simulation", 
                              font=('Arial', 18, 'bold'), 
                              bg='#2b2b2b', fg='#4ec9b0')
        title_label.grid(row=0, column=0, columnspan=4, pady=(0, 20))
        
        # Configuration section
        config_frame = ttk.LabelFrame(main_frame, text="⚙️ CONFIGURATION", padding="12")
        config_frame.grid(row=1, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(0, 15))
        
        # Route counts
        ttk.Label(config_frame, text="FROM Haram Routes:").grid(row=0, column=0, sticky=tk.W)
        from_spinbox = ttk.Spinbox(config_frame, from_=1, to=4, textvariable=self.from_routes_count,
                                  command=self.update_route_inputs, width=5)
        from_spinbox.grid(row=0, column=1, padx=(5, 20))
        
        ttk.Label(config_frame, text="TO Haram Routes:").grid(row=0, column=2, sticky=tk.W)
        to_spinbox = ttk.Spinbox(config_frame, from_=1, to=4, textvariable=self.to_routes_count,
                                command=self.update_route_inputs, width=5)
        to_spinbox.grid(row=0, column=3, padx=(5, 20))
        
        ttk.Label(config_frame, text="Operational Duration (min):").grid(row=0, column=4, sticky=tk.W)
        duration_entry = ttk.Entry(config_frame, textvariable=self.operational_duration, width=10)
        duration_entry.grid(row=0, column=5, padx=(5, 0))
        
        # Routes input frame
        self.routes_frame = ttk.Frame(main_frame)
        self.routes_frame.grid(row=2, column=0, columnspan=4, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 15))
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=3, column=0, columnspan=4, pady=15)
        
        ttk.Button(button_frame, text="🔄 Update Routes", 
                  command=self.update_route_inputs).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="🚀 Run Simulation", 
                  command=self.run_simulation).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="📊 Generate Excel Report", 
                  command=self.generate_excel).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="🗑️ Clear", 
                  command=self.clear_all).pack(side=tk.LEFT)
        
        # Output area
        output_frame = ttk.LabelFrame(main_frame, text="📋 SIMULATION OUTPUT", padding="12")
        output_frame.grid(row=4, column=0, columnspan=4, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure scrolled text with dark theme
        self.output_text = scrolledtext.ScrolledText(output_frame, width=140, height=30,
                                                   bg='#3c3f41', fg='#bbbbbb', 
                                                   insertbackground='#bbbbbb',
                                                   selectbackground='#0d3d56',
                                                   font=('Consolas', 9))
        self.output_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(4, weight=1)
        output_frame.columnconfigure(0, weight=1)
        output_frame.rowconfigure(0, weight=1)
        
        # Initialize route inputs
        self.update_route_inputs()
    
    def update_route_inputs(self):
        # Clear existing inputs
        for widget in self.routes_frame.winfo_children():
            widget.destroy()
        
        self.from_routes_data = []
        self.to_routes_data = []
        
        # FROM Haram routes
        from_frame = ttk.LabelFrame(self.routes_frame, text="📍 FROM HARAM ROUTES", padding="10")
        from_frame.grid(row=0, column=0, padx=(0, 10), sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Headers
        headers = ["Route", "Trip Time", "Headway", "Buses/Group"]
        for col, header in enumerate(headers):
            ttk.Label(from_frame, text=header, font=("Arial", 9, "bold")).grid(row=0, column=col, padx=5, pady=2)
        
        # FROM routes inputs
        for i in range(self.from_routes_count.get()):
            route_vars = {
                'trip_time': tk.DoubleVar(value=12.0 if i == 0 else 24.0),
                'headway': tk.DoubleVar(value=3.0 if i == 0 else 4.0),
                'buses_per_group': tk.IntVar(value=6 if i == 0 else 20)
            }
            self.from_routes_data.append(route_vars)
            
            ttk.Label(from_frame, text=f"Route {i+1}").grid(row=i+1, column=0, padx=5, pady=2)
            ttk.Entry(from_frame, textvariable=route_vars['trip_time'], width=10).grid(row=i+1, column=1, padx=5, pady=2)
            ttk.Entry(from_frame, textvariable=route_vars['headway'], width=10).grid(row=i+1, column=2, padx=5, pady=2)
            ttk.Entry(from_frame, textvariable=route_vars['buses_per_group'], width=10).grid(row=i+1, column=3, padx=5, pady=2)
        
        # TO Haram routes
        to_frame = ttk.LabelFrame(self.routes_frame, text="🎯 TO HARAM ROUTES", padding="10")
        to_frame.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Headers
        for col, header in enumerate(headers):
            ttk.Label(to_frame, text=header, font=("Arial", 9, "bold")).grid(row=0, column=col, padx=5, pady=2)
        
        # TO routes inputs
        for i in range(self.to_routes_count.get()):
            route_vars = {
                'trip_time': tk.DoubleVar(value=24.0),
                'headway': tk.DoubleVar(value=10.0),
                'buses_per_group': tk.IntVar(value=79)
            }
            self.to_routes_data.append(route_vars)
            
            ttk.Label(to_frame, text=f"Route {i+1}").grid(row=i+1, column=0, padx=5, pady=2)
            ttk.Entry(to_frame, textvariable=route_vars['trip_time'], width=10).grid(row=i+1, column=1, padx=5, pady=2)
            ttk.Entry(to_frame, textvariable=route_vars['headway'], width=10).grid(row=i+1, column=2, padx=5, pady=2)
            ttk.Entry(to_frame, textvariable=route_vars['buses_per_group'], width=10).grid(row=i+1, column=3, padx=5, pady=2)
    
    def get_route_data(self):
        from_routes = []
        to_routes = []
        
        for i, route_vars in enumerate(self.from_routes_data):
            from_routes.append({
                'name': f'Route {i+1}',
                'trip_time': route_vars['trip_time'].get(),
                'headway': route_vars['headway'].get(),
                'buses_per_group': route_vars['buses_per_group'].get()
            })
        
        for i, route_vars in enumerate(self.to_routes_data):
            to_routes.append({
                'name': f'Route {i+1}',
                'trip_time': route_vars['trip_time'].get(),
                'headway': route_vars['headway'].get(),
                'buses_per_group': route_vars['buses_per_group'].get()
            })
        
        return from_routes, to_routes
    
    def run_simulation(self):
        try:
            from_routes, to_routes = self.get_route_data()
            operational_duration = self.operational_duration.get()
            
            # Validate inputs
            for route in from_routes + to_routes:
                if route['trip_time'] <= 0 or route['headway'] <= 0 or route['buses_per_group'] <= 0:
                    raise ValueError("All values must be positive numbers")
            
            # Run simulation
            result = self.simulate_bus_movements(from_routes, to_routes, operational_duration)
            
            # Display results
            self.output_text.delete(1.0, tk.END)
            self.output_text.insert(tk.END, result)
            
        except Exception as e:
            messagebox.showerror("Error", f"Simulation failed: {str(e)}")
    
    def simulate_bus_movements(self, from_routes, to_routes, operational_duration):
        output_lines = []
        
        # Calculate departures for all routes
        departures_from = []
        departures_to = []
        
        output_lines.append("🔧 BUS MOVEMENT SIMULATION")
        output_lines.append("=" * 70)
        
        # -------------------------------
        # DYNAMIC OPERATIONAL DURATION CALCULATION - SAME LOGIC
        # -------------------------------
        # Find last departures before operational_duration minutes for each route
        last_departures_arrivals = []
        
        # FROM routes
        for route in from_routes:
            if route['headway'] > 0:
                last_dep = max([t for t in range(0, operational_duration, int(route['headway']))])
                arrival_time = last_dep + route['trip_time']
                last_departures_arrivals.append(arrival_time)
            
        # TO routes
        for route in to_routes:
            if route['headway'] > 0:
                last_dep = max([t for t in range(0, operational_duration, int(route['headway']))])
                arrival_time = last_dep + route['trip_time']
                last_departures_arrivals.append(arrival_time)
        
        # Take maximum arrival time
        OPERATIONAL_DURATION = max(last_departures_arrivals) if last_departures_arrivals else operational_duration
        
        output_lines.append(f"OPERATIONAL PERIOD: {OPERATIONAL_DURATION} minutes")
        output_lines.append(f"(Calculated from last arrivals before {operational_duration} minutes)")
        
        # FROM routes
        output_lines.append("\nFROM Haram Routes:")
        total_from_buses = 0
        for i, route in enumerate(from_routes):
            num_trips = int(OPERATIONAL_DURATION / route['headway']) + 1
            route_departures = [round(i * route['headway'], 1) for i in range(num_trips) if i * route['headway'] <= OPERATIONAL_DURATION]
            total_buses = len(route_departures) * route['buses_per_group']
            total_from_buses += total_buses
            
            departures_from.append({
                'route': route,
                'departures': route_departures,
                'num_trips': len(route_departures)
            })
            
            output_lines.append(f"  {route['name']}: {len(route_departures)} trips")
            output_lines.append(f"        {route['trip_time']}min trip, {route['headway']}min headway, {route['buses_per_group']} buses/trip")
        
        # TO routes
        output_lines.append("\nTO Haram Routes:")
        total_to_buses = 0
        for i, route in enumerate(to_routes):
            num_trips = int(OPERATIONAL_DURATION / route['headway']) + 1
            route_departures = [round(i * route['headway'], 1) for i in range(num_trips) if i * route['headway'] <= OPERATIONAL_DURATION]
            total_buses = len(route_departures) * route['buses_per_group']
            total_to_buses += total_buses
            
            departures_to.append({
                'route': route,
                'departures': route_departures,
                'num_trips': len(route_departures)
            })
            
            output_lines.append(f"  {route['name']}: {len(route_departures)} trips")
            output_lines.append(f"        {route['trip_time']}min trip, {route['headway']}min headway, {route['buses_per_group']} buses/trip")
        
        # Initialize simulation
        inventory_from_haram = 0
        inventory_to_haram = 0
        generated_from_haram = 0
        generated_to_haram = 0
        
        # Track arrivals
        arrivals_to_haram = {}
        arrivals_from_haram = {}
        
        # Schedule arrivals
        for route_data in departures_from:
            for t in route_data['departures']:
                arrival_time = t + route_data['route']['trip_time']
                if arrival_time <= OPERATIONAL_DURATION:  # Only include arrivals within operational period
                    arrivals_to_haram[arrival_time] = arrivals_to_haram.get(arrival_time, 0) + route_data['route']['buses_per_group']
        
        for route_data in departures_to:
            for t in route_data['departures']:
                arrival_time = t + route_data['route']['trip_time']
                if arrival_time <= OPERATIONAL_DURATION:  # Only include arrivals within operational period
                    arrivals_from_haram[arrival_time] = arrivals_from_haram.get(arrival_time, 0) + route_data['route']['buses_per_group']
        
        # Prepare for timeline simulation
        self.timeline_data = []
        
        # Create column headers for individual routes
        from_headers = []
        to_headers = []
        
        for i in range(len(from_routes)):
            from_headers.append(f'From_R{i+1}')
        for i in range(len(to_routes)):
            to_headers.append(f'To_R{i+1}')
        
        # Simulation header
        output_lines.append("\n🕒 TIMELINE - BUS MOVEMENTS")
        header_line = f"{'Time':<6}"
        for header in from_headers:
            header_line += f" {header:<8}"
        for header in to_headers:
            header_line += f" {header:<8}"
        header_line += f" {'Gen_From':<10} {'Gen_To':<10} {'Inv_From':<10} {'Inv_To':<10}"
        
        output_lines.append("=" * len(header_line))
        output_lines.append(header_line)
        output_lines.append("-" * len(header_line))
        
        # Simulation loop
        for t in range(int(OPERATIONAL_DURATION) + 1):
            gen_this_minute_from_haram = 0
            gen_this_minute_to_haram = 0
            departure_from_routes = [0] * len(from_routes)  # Separate tracking for each FROM route
            departure_to_routes = [0] * len(to_routes)      # Separate tracking for each TO route
            
            # Handle arrivals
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
            
            # Departures FROM Haram (all routes) - KEEP SEPARATE
            for i, route_data in enumerate(departures_from):
                if t in route_data['departures']:
                    needed = route_data['route']['buses_per_group']
                    departure_from_routes[i] = needed
                    
                    if inventory_from_haram >= needed:
                        inventory_from_haram -= needed
                    else:
                        new_buses = needed - inventory_from_haram
                        gen_this_minute_from_haram += new_buses
                        generated_from_haram += new_buses
                        inventory_from_haram = 0
            
            # Departures TO Haram (all routes) - KEEP SEPARATE
            for i, route_data in enumerate(departures_to):
                if t in route_data['departures']:
                    needed = route_data['route']['buses_per_group']
                    departure_to_routes[i] = needed
                    
                    if inventory_to_haram >= needed:
                        inventory_to_haram -= needed
                    else:
                        new_buses = needed - inventory_to_haram
                        gen_this_minute_to_haram += new_buses
                        generated_to_haram += new_buses
                        inventory_to_haram = 0
            
            # Format output - Show individual routes
            timeline_line = f"{t:<6}"
            
            # FROM routes columns
            for dep in departure_from_routes:
                timeline_line += f" {dep if dep > 0 else '':<8}"
            
            # TO routes columns  
            for dep in departure_to_routes:
                timeline_line += f" {dep if dep > 0 else '':<8}"
            
            # Generation and inventory columns
            gen_from = f"{gen_this_minute_from_haram}" if gen_this_minute_from_haram > 0 else ""
            gen_to = f"{gen_this_minute_to_haram}" if gen_this_minute_to_haram > 0 else ""
            
            timeline_line += f" {gen_from:<10} {gen_to:<10} {inventory_from_haram:<10} {inventory_to_haram:<10}"
            output_lines.append(timeline_line)
            
            # Store for Excel - individual routes
            timeline_entry = {'Time': t}
            
            # FROM routes data
            for i, dep in enumerate(departure_from_routes):
                timeline_entry[f'From_R{i+1}'] = dep if dep > 0 else ''
            
            # TO routes data
            for i, dep in enumerate(departure_to_routes):
                timeline_entry[f'To_R{i+1}'] = dep if dep > 0 else ''
            
            # Generation and inventory
            timeline_entry['Gen_From'] = gen_this_minute_from_haram if gen_this_minute_from_haram > 0 else ''
            timeline_entry['Gen_To'] = gen_this_minute_to_haram if gen_this_minute_to_haram > 0 else ''
            timeline_entry['Inv_From'] = inventory_from_haram
            timeline_entry['Inv_To'] = inventory_to_haram
            
            self.timeline_data.append(timeline_entry)
        
        output_lines.append("-" * len(header_line))
        
        # Summary
        output_lines.append("\n📊 OPERATIONAL SUMMARY")
        output_lines.append("=" * 60)
        output_lines.append(f"TRIPS COMPLETED:")
        output_lines.append(f"  FROM Haram: {total_from_buses} buses")
        output_lines.append(f"  TO Haram:   {total_to_buses} buses")
        output_lines.append(f"  TOTAL:      {total_from_buses + total_to_buses} bus movements")
        
        output_lines.append(f"\nFLEET GENERATION:")
        output_lines.append(f"  Generated at Haram (From): {generated_from_haram} buses")
        output_lines.append(f"  Generated at 748 (To):     {generated_to_haram} buses")
        output_lines.append(f"  Total generated:           {generated_from_haram + generated_to_haram} buses")
        
        output_lines.append(f"\nFINAL INVENTORY:")
        output_lines.append(f"  Buses at Haram (From): {inventory_from_haram}")
        output_lines.append(f"  Buses at 748 (To):     {inventory_to_haram}")
        
        # Store results for Excel
        self.simulation_results = {
            'operational_duration': OPERATIONAL_DURATION,
            'total_from_buses': total_from_buses,
            'total_to_buses': total_to_buses,
            'generated_from_haram': generated_from_haram,
            'generated_to_haram': generated_to_haram,
            'final_inventory_from': inventory_from_haram,
            'final_inventory_to': inventory_to_haram
        }
        
        return "\n".join(output_lines)
    
    def create_excel_report(self, file_path):
        # Create DataFrame
        df = pd.DataFrame(self.timeline_data)
        
        # Create Excel writer
        with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
            # Write timeline data
            df.to_excel(writer, sheet_name='Timeline', index=False)
            
            # Write summary data
            summary_data = {
                'Operational Period (min)': self.simulation_results['operational_duration'],
                'Total FROM Haram Buses': self.simulation_results['total_from_buses'],
                'Total TO Haram Buses': self.simulation_results['total_to_buses'],
                'Total Bus Movements': self.simulation_results['total_from_buses'] + self.simulation_results['total_to_buses'],
                'Generated at Haram': self.simulation_results['generated_from_haram'],
                'Generated at 748': self.simulation_results['generated_to_haram'],
                'Total Generated': self.simulation_results['generated_from_haram'] + self.simulation_results['generated_to_haram'],
                'Final Inventory Haram': self.simulation_results['final_inventory_from'],
                'Final Inventory 748': self.simulation_results['final_inventory_to']
            }
            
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
            for col in range(1, len(df.columns) + 1):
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
    
    def generate_excel(self):
        try:
            if not self.timeline_data:
                messagebox.showwarning("Warning", "Please run simulation first!")
                return
            
            # Get desktop path
            desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
            file_path = os.path.join(desktop_path, "bus_simulation_report.xlsx")
            
            # Create Excel report
            self.create_excel_report(file_path)
            
            messagebox.showinfo("Success", f"Excel report generated at:\n{file_path}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Excel generation failed: {str(e)}")
    
    def clear_all(self):
        self.output_text.delete(1.0, tk.END)
        self.from_routes_count.set(2)
        self.to_routes_count.set(1)
        self.operational_duration.set(60)
        self.timeline_data = []
        self.simulation_results = {}
        self.update_route_inputs()

def main():
    root = tk.Tk()
    app = BusSimulationGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()