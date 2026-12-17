import customtkinter as ctk

app = ctk.CTk()
app.title("Turnitin Class Manager")
app.geometry("500x400")

label = ctk.CTkLabel(app, text="Turnitin Bot Ready", font=("Arial", 20))
label.pack(pady=20)

app.mainloop()