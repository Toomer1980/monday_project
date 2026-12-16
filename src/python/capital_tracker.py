import customtkinter as ctk

app = ctk.CTk()
app.attributes("-alpha", 0.9) 
app.title("CAPITAL ACQUISITION - MONDAY")
app.geometry("400x300")

ctk.CTkLabel(app, text="LOAN TARGET: $20,000", font=("Orbitron", 24), text_color="#00FF00").pack(pady=20)

# Progress Bar toward the $20k
progress = ctk.CTkProgressBar(app, width=300, progress_color="#00FF00")
progress.pack(pady=10)
progress.set(0.1) # Starting at 10% (Documentation Phase)

status = ctk.CTkLabel(app, text="STATUS: DRAFTING SBA FORM 1919", font=("Arial", 14))
status.pack(pady=10)

app.mainloop()
