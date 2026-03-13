import sys
import os

# Point to the actual app directory
app_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "COMP 1021")
sys.path.insert(0, app_dir)
os.chdir(app_dir)

# Execute the actual Streamlit app
exec(open(os.path.join(app_dir, "app.py"), encoding="utf-8").read())
