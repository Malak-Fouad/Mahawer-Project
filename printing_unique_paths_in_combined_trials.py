import pandas as pd
from tkinter import Tk, filedialog
import re

Tk().withdraw()

file_path = filedialog.askopenfilename(
    title="Select Excel file",
    filetypes=[("Excel files", "*.xlsx *.xls")]
)

df = pd.read_excel(file_path)

if 'Route_Details' not in df.columns:
    raise ValueError("Column 'Route_Details' not found in Excel file!")

unique_paths = set()

for cell in df['Route_Details'].dropna():
    routes = [r.strip() for r in str(cell).split(';')]
    for route in routes:
        match = re.search(r':\s*(.*)', route)
        if match:
            path = match.group(1).strip()
            unique_paths.add(path)

print("\n✅ Unique Route Paths Found:")
for p in sorted(unique_paths):
    print(p)

print(f"\nTotal Unique Paths: {len(unique_paths)}")