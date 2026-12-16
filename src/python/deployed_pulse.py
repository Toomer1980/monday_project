import os

# Define the file path
file_path = r'C:\Users\toome\Desktop\SovereignCore\local_pulse.log'

# Open the file in append mode and write the line to it
with open(file_path, 'a') as file:
    file.write('Oracle Data Path active: True. Total files: 2.\n')