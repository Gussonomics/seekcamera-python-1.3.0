import tkinter as tk
import os
from tkinter import ttk, messagebox
from threading import Condition, Thread
import time
from PIL import Image, ImageTk
import numpy as np
import cv2
from datetime import datetime


from seekcamera import (
    SeekCameraIOType,
    SeekCameraColorPalette,
    SeekCameraManager,
    SeekCameraManagerEvent,
    SeekCameraFrameFormat,
    SeekCamera,
    SeekFrame,
)


class ThermalCameraGUI:
    def __init__(self, root):
        self.dir_name = "D:\\data"
        if not os.path.exists( self.dir_name):
            os.makedirs( self.dir_name)
            print(f"Directory '{ self.dir_name}' created.")
        else:
            print(f"Directory '{ self.dir_name}' already exists.")
            
        self.root = root
        self.root.title("Thermal & Webcam Viewer - Tkinter GUI")
        self.root.geometry("1920x1080")
        
        # Thermal camera and frame management
        self.busy = False
        self.frame = SeekFrame()
        self.camera = SeekCamera()
        self.frame_condition = Condition()
        self.first_frame = True
        self.running = False
        self.manager = None
        self.overlay = False
                # Thermal camera and frame management
        self.busy2 = False
        self.frame2 = SeekFrame()
        self.camera2 = SeekCamera()
        self.frame_condition2 = Condition()
        self.first_frame2 = True
        self.running2 = False
        self.manager2 = None
        
        # Webcamera management
        self.webcam = None
        self.webcam_running = False
        self.webcam_thread = None
    # Webcamera management
        self.webcam2 = None
        self.webcam_running2 = False
        self.webcam_thread2 = None      
        # GUI setup
        self.setup_gui()
        
        # Start camera thread
        self.camera_thread = None
        self.camera_thread2 = None
        self.imageoverlayR = None
        self.imageoverlay = None
        self.side = 0
        
    def setup_gui(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
       # main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # Control panel
        control_frame = ttk.LabelFrame(main_frame, text="Information", padding="5")
        control_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 5))
        
        
        
        # Thermal camera controls
        patient_frame = ttk.LabelFrame(control_frame, text="Patient name", padding="5")
        patient_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        ttk.Label(patient_frame, text="H/N:", font=("Arial", 10)).grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.hn_entry = tk.Entry(patient_frame, width=25, font=("Arial", 10))
        self.hn_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        
        # Name field
        #ttk.Label(patient_frame, text="Name:", font=("Arial", 10)).grid(row=1, column=0, sticky="w", padx=5, pady=5)
        #self.name_entry = tk.Entry(patient_frame, width=25, font=("Arial", 10))
        #self.name_entry.grid(row=1, column=1, padx=5, pady=5, sticky="ew")
        
        # Date field with calendar picker
        #ttk.Label(patient_frame, text="Date:", font=("Arial", 10)).grid(row=2, column=0, sticky="w", padx=5, pady=5)
        #self.date_entry = DateEntry(patient_frame, 
        #                           width=22, 
         #                          background='darkblue',
          #                         foreground='white', 
           #                        borderwidth=2,
            #                       date_pattern='yyyy-mm-dd',
             #                      font=("Arial", 10))
        #self.date_entry.grid(row=2, column=1, padx=5, pady=5, sticky="ew")
        
        # Foot side field
       # ttk.Label(patient_frame, text="Foot side:", font=("Arial", 10)).grid(row=3, column=0, sticky="w", padx=5, pady=5)
       # self.foot_side_var = tk.StringVar()
        #self.foot_side_combo = ttk.Combobox(patient_frame, textvariable=self.foot_side_var, 
         #                             values=["Left", "Right", "Both"], 
          #                            state="readonly", width=22, font=("Arial", 10))
        #self.foot_side_combo.grid(row=3, column=1, padx=5, pady=5, sticky="ew")
        
        self.save_btn = tk.Button(patient_frame, text="Save", 
                           command=self.save_data,
                           bg='#4CAF50', fg='white', 
                           font=("Arial", 10, "bold"),
                           padx=2, pady=5)
        self.save_btn.grid(row=0, column=2,padx=5, pady=0, sticky="ewns")
        #self.save_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # Clear button
        self.clear_btn = tk.Button(patient_frame, text="Clear", 
                            command=self.clear_form,
                            bg='#f44336', fg='white', 
                            font=("Arial", 10, "bold"),
                            padx=2, pady=5)
        self.clear_btn.grid(row=0, column=3,padx=5, pady=0, sticky="ewns")
        #clear_btn.pack(side=tk.LEFT, padx=(0, 10))
    
        self.footL = tk.BooleanVar(value=False)
        self.footL_checkbox = ttk.Checkbutton(patient_frame,text="LEFT FOOT",variable=self.footL)
        self.footL_checkbox.grid(row=0, column=4, sticky=(tk.W, tk.E), padx=(15, 0))
        
        self.footR = tk.BooleanVar(value=False)
        self.footR_checkbox = ttk.Checkbutton(patient_frame,text="RIGHT FOOT",variable=self.footR)
        self.footR_checkbox.grid(row=0, column=5, sticky=(tk.W, tk.E), padx=(15, 0))
        # Webcam controls
        webcam_frame = ttk.LabelFrame(control_frame, text="Camera Control", padding="5")
        webcam_frame.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(5, 0))
        
        self.start_webcam_btn = ttk.Button(webcam_frame, text="Start Webcam", command=self.start_webcam)
        self.start_webcam_btn.grid(row=0, column=3, padx=(50, 0))
        
        #self.start_webcam_btn2 = ttk.Button(webcam_frame, text="Start Webcam2", command=self.start_webcam2)
        #self.start_webcam_btn2.grid(row=3, column=1, padx=(0, 5), pady=(20, 0))
        
        self.stop_webcam_btn = ttk.Button(webcam_frame, text="Stop Webcam", command=self.stop_webcam, state=tk.DISABLED)
        self.stop_webcam_btn.grid(row=0, column=4, padx=(20, 0))
        
            
        #self.stop_webcam_btn2 = ttk.Button(webcam_frame, text="Stop Webcam2", command=self.stop_webcam2, state=tk.DISABLED)
        #self.stop_webcam_btn2.grid(row=3, column=3, padx=(0, 5), pady=(20, 0))
        
        self.webcam_status_label = ttk.Label(webcam_frame, text="Status: Not Connected")
        self.webcam_status_label.grid(row=0, column=5, padx=(5, 0) )
        
        self.start_thermal_btn = ttk.Button(webcam_frame, text="Start Thermal", command=self.start_thermal_camera)
        self.start_thermal_btn.grid(row=0, column=0, padx=(0, 5))
        

        
        
        
        self.stop_thermal_btn = ttk.Button(webcam_frame, text="Stop Thermal", command=self.stop_thermal_camera, state=tk.DISABLED)
        self.stop_thermal_btn.grid(row=0, column=1, padx=(0, 5))
        
        self.thermal_status_label = ttk.Label(webcam_frame, text="Status: Not Connected")
        self.thermal_status_label.grid(row=0, column=2, padx=(0, 5))
  
        
        # Color palette selection
        ttk.Label(webcam_frame, text="Color Palette:").grid(row=1, column=0, sticky=tk.W, pady=(5, 0))
        self.palette_var = tk.StringVar(value="TYRIAN")
        palette_combo = ttk.Combobox(webcam_frame, textvariable=self.palette_var, width=12,
                                   values=["TYRIAN", "GREEN","WHITE_HOT","BLACK_HOT", "HI","AMBER", "SPECTRA", "IRON", "PRISM"])
        palette_combo.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(5, 0))
        palette_combo.bind('<<ComboboxSelected>>', self.on_palette_change)
        self.checkbox_var = tk.BooleanVar(value=False)
        checkbox = ttk.Checkbutton(webcam_frame,text="Overlay foot image",variable=self.checkbox_var, command=self.on_checkbox_toggle)
        checkbox.grid(row=1, column=3, sticky=(tk.W, tk.E), padx=(15, 0))
        

        # Webcam device selection
        #ttk.Label(webcam_frame, text="Device:").grid(row=4, column=0, sticky=tk.W, pady=(5, 0))
        #self.webcam_device_var = tk.StringVar(value="0")
        #device_combo = ttk.Combobox(webcam_frame, textvariable=self.webcam_device_var, width=12,
        #                           values=["0", "1", "2", "3"])
        #device_combo.grid(row=5, column=0, sticky=(tk.W, tk.E), pady=(5, 0))
        
                # Webcam device selection
        #ttk.Label(webcam_frame, text="Device2:").grid(row=4, column=1, sticky=tk.W, pady=(5, 0))
        #self.webcam_device_var2 = tk.StringVar(value="0")
        #device_combo2 = ttk.Combobox(webcam_frame, textvariable=self.webcam_device_var2, width=12,
        #                           values=["0", "1", "2", "3"])
        #device_combo2.grid(row=5, column=1, sticky=(tk.W, tk.E), pady=(5, 0))
        
        # Configure control frame grid
        control_frame.columnconfigure(0, weight=1)
        control_frame.columnconfigure(1, weight=1)
        
        # Images container
        images_frame = ttk.Frame(main_frame)
        images_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))
        images_frame.columnconfigure(0, weight=1)
        images_frame.columnconfigure(1, weight=1)
        images_frame.columnconfigure(2, weight=1)
        images_frame.columnconfigure(3, weight=1)
        #images_frame.rowconfigure(0, weight=1)
        #images_frame.rowconfigure(1, weight=1)
        
        # Thermal image display area
        self.thermal_frame = ttk.LabelFrame(images_frame, text="Thermal Image", padding="5")
        self.thermal_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
        
        # Thermal image label
        self.thermal_label = ttk.Label(self.thermal_frame, text="No thermal image\nClick 'Start Thermal' to begin")
        self.thermal_label.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        
        
        # Thermal image display area
        self.thermal_frame2 = ttk.LabelFrame(images_frame, text="Thermal Image2", padding="5")
        self.thermal_frame2.grid(row=0, column=3, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
        
        # Thermal image label
        self.thermal_label2 = ttk.Label(self.thermal_frame2, text="No thermal image2\nClick 'Start Thermal' to begin")
        self.thermal_label2.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        
        # Configure thermal frame grid
        self.thermal_frame.columnconfigure(0, weight=1)
        self.thermal_frame.rowconfigure(0, weight=1)
        self.thermal_frame2.columnconfigure(0, weight=1)
        self.thermal_frame2.rowconfigure(0, weight=1)
        
        # Webcam image display area
        self.webcam_frame = ttk.LabelFrame(images_frame, text="Webcam Image", padding="5")
        self.webcam_frame.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
        
        # Webcam image label
        self.webcam_label = ttk.Label(self.webcam_frame, text="No webcam image\nClick 'Start Webcam' to begin")
        self.webcam_label.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
                # Webcam image display area
        self.webcam_frame2 = ttk.LabelFrame(images_frame, text="Webcam Image2", padding="5")
        self.webcam_frame2.grid(row=0, column=2, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
        
        # Webcam image label
        self.webcam_label2 = ttk.Label(self.webcam_frame2, text="No webcam image2\nClick 'Start Webcam' to begin")
        self.webcam_label2.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure webcam frame grid
        self.webcam_frame.columnconfigure(0, weight=1)
        self.webcam_frame.rowconfigure(0, weight=1)
        self.webcam_frame2.columnconfigure(0, weight=1)
        self.webcam_frame2.rowconfigure(0, weight=1)
        
        # Info panel
        info_frame = ttk.LabelFrame(main_frame, text="Camera Info", padding="5")
        info_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))
        
        self.info_text = tk.Text(info_frame, height=4, width=50)
        self.info_text.grid(row=0, column=0, sticky=(tk.W, tk.E))
        
        # Scrollbar for info text
        info_scrollbar = ttk.Scrollbar(info_frame, orient=tk.VERTICAL, command=self.info_text.yview)
        info_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.info_text.config(yscrollcommand=info_scrollbar.set)
        
        info_frame.columnconfigure(0, weight=1)
    
    def open_new_window(self):
        self.new_window = tk.Toplevel(self.root)
        self.new_window.title("Preview Window")
        self.new_window.geometry("1920x1080")
        bt_frame = ttk.LabelFrame(self.new_window,  padding="5")
        bt_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))
        save_bt = tk.Button(bt_frame, text="Save", 
                           command=self.capture_image,
                           bg='#4CAF50', fg='white', 
                           font=("Arial", 10, "bold"),
                           padx=2, pady=5)
        save_bt.grid(row=0, column=1,padx=5, pady=0, sticky="ewns")
        #self.save_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # Clear button
        clear_bt = tk.Button(bt_frame, text="Cancel", 
                            command=self.new_window.destroy,
                            bg='#f44336', fg='white', 
                            font=("Arial", 10, "bold"),
                            padx=2, pady=5)
        clear_bt.grid(row=0, column=2,padx=5, pady=0, sticky="ewns")
       
        sideL = self.footL.get()
        sideR = self.footR.get()
        if sideL == True and sideR == False:
            text_info = "SAVE LEFT FOOT IMAGE"
        elif sideL == False and sideR == True:
            text_info ="SAVE RIGTH FOOT IMAGE"
        elif sideL == True and sideR == True:
            if self.side == 0:
                text_info = "SAVE LEFT FOOT IMAGE"
                #self.side = 1
            else:
                text_info ="SAVE RIGHT FOOT IMAGE"
                #self.side = 0
        
        side_info_label = ttk.Label(bt_frame,font=("Arial", 10, "bold"),text=text_info)
        side_info_label.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        bt_frame.columnconfigure(0, weight=1)
        bt_frame.columnconfigure(1, weight=1)
        bt_frame.columnconfigure(2, weight=1)
        
          # Images container
        images_frame = ttk.Frame(self.new_window)
        images_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))
        images_frame.columnconfigure(0, weight=1)
        images_frame.columnconfigure(1, weight=1)
        images_frame.columnconfigure(2, weight=1)
        images_frame.columnconfigure(3, weight=1)
        #images_frame.rowconfigure(0, weight=1)
        #images_frame.rowconfigure(1, weight=1)
        
        # Thermal image display area
        thermal_top = ttk.LabelFrame(images_frame, text="Thermal Image Top", padding="5")
        thermal_top.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
        
        thermal_top_label = ttk.Label(thermal_top)
        thermal_top_label.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        # Thermal image display area
        thermal_bottom = ttk.LabelFrame(images_frame, text="Thermal Image Bottom", padding="5")
        thermal_bottom.grid(row=0, column=3, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
        
        thermal_bottom_label = ttk.Label(thermal_bottom)
        thermal_bottom_label.grid(row=0, column=3, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure thermal frame grid
        thermal_top.columnconfigure(0, weight=1)
        thermal_top.rowconfigure(0, weight=1)
        thermal_bottom.columnconfigure(0, weight=1)
        thermal_bottom.rowconfigure(0, weight=1)
        
        # Webcam image display area
        webcam_top = ttk.LabelFrame(images_frame, text="Webcam Image Top", padding="5")
        webcam_top.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
        
        webcam_top_label = ttk.Label(webcam_top)
        webcam_top_label.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S))
        
                # Webcam image display area
        webcam_bottom = ttk.LabelFrame(images_frame, text="Webcam Image Bottom", padding="5")
        webcam_bottom.grid(row=0, column=2, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
                
        webcam_bottom_label = ttk.Label(webcam_bottom)
        webcam_bottom_label.grid(row=0, column=2, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure webcam frame grid
        webcam_top.columnconfigure(0, weight=1)
        webcam_top.rowconfigure(0, weight=1)
        webcam_bottom.columnconfigure(0, weight=1)
        webcam_bottom.rowconfigure(0, weight=1)
        
        rotated = cv2.rotate(self.frame_rgb, cv2.ROTATE_90_COUNTERCLOCKWISE)
        pil_image = Image.fromarray(rotated)
        photo = ImageTk.PhotoImage(pil_image)
        webcam_top_label.config(image=photo, text="")
        webcam_top_label.image = photo  # Keep reference
        
        rotated = cv2.rotate(self.frame_rgb2, cv2.ROTATE_90_COUNTERCLOCKWISE)
        pil_image = Image.fromarray(rotated)
        photo = ImageTk.PhotoImage(pil_image)
        webcam_bottom_label.config(image=photo, text="")
        webcam_bottom_label.image = photo  # Keep reference
        
        rotated = cv2.rotate(self.frame.data, cv2.ROTATE_90_COUNTERCLOCKWISE)
        pil_image = Image.fromarray(rotated)
        photo = ImageTk.PhotoImage(pil_image)
        thermal_top_label.config(image=photo, text="")
        thermal_top_label.image = photo  # Keep reference
        
        rotated = cv2.rotate(self.frame2.data, cv2.ROTATE_90_COUNTERCLOCKWISE)
        pil_image = Image.fromarray(rotated)
        photo = ImageTk.PhotoImage(pil_image)
        thermal_bottom_label.config(image=photo, text="")
        thermal_bottom_label.image = photo  # Keep reference
    
    
    def on_checkbox_toggle(self):
        if self.checkbox_var.get():
            self.overlay = True
            print("check")
        else:
            print("uncheck")
            self.overlay = False
    
    def overlay_image(self,background, overlay, x_pos=50, y_pos=50, alpha=0.7):

        bg_height, bg_width = background.shape[:2]
        ov_height, ov_width = overlay.shape[:2]
        
        # Check if overlay fits within background bounds
        if x_pos + ov_width > bg_width or y_pos + ov_height > bg_height:
            #print("Warning: Overlay extends beyond background image bounds")
            # Crop overlay to fit
            max_width = min(ov_width, bg_width - x_pos)
            max_height = min(ov_height, bg_height - y_pos)
            overlay = overlay[:max_height, :max_width]
            ov_height, ov_width = overlay.shape[:2]
        
        # Create a copy of the background
        result = background.copy()
        
        # Define the region of interest (ROI) on the background
        roi = result[y_pos:y_pos + ov_height, x_pos:x_pos + ov_width]
        
        # Blend the overlay with the ROI using weighted addition
        blended = cv2.addWeighted(roi, 1 - alpha, overlay, alpha, 0)
        
        # Place the blended region back into the result
        result[y_pos:y_pos + ov_height, x_pos:x_pos + ov_width] = blended
        
        return result

        
    def clear_form(self):
        # Clear all form fields
        self.hn_entry.delete(0, tk.END)
        #self.name_entry.delete(0, tk.END)
        #self.date_entry.set_date(datetime.now().date())
        #self.foot_side_var.set('')
        
        #messagebox.showinfo("Cleared", "Form cleared successfully!")
    def capture_image(self):
        
        now = datetime.now()
        formatted_string = now.strftime("%d_%m_%Y %H_%M_%S")
        data = {
            'H/N': self.hn_entry.get(),
            'Date': formatted_string,
           
        }
        sideL = self.footL.get()
        sideR = self.footR.get()
        if sideL == True and sideR == False:
            s_name= "left"
        elif sideL == False and sideR == True:
            s_name="right"
        elif sideL == True and sideR == True:
            if self.side == 0:
                s_name = "left"
                self.side = 1
            else:
                s_name ="right"
                self.side = 0     
        elif sideL == False and sideR == False:
            self.new_window.destroy()
            messagebox.showinfo("Error", "Please select foot side",icon='error')
            return
        f_name = self.dir_name+"\\"+data['H/N']+"\\"+s_name
        if not os.path.exists(f_name):
            os.makedirs(f_name)
            print(f"Directory '{f_name}' created.")
        else:
            print(f"Directory '{f_name}' already exists.")
            
        name = data['H/N']+' '+data['Date']
        filename = f"{f_name}\\{name}_rbg_top_{s_name}.jpg"
        imagesave = cv2.cvtColor(self.frame_rgb, cv2.COLOR_BGR2RGB)
        cv2.imwrite(filename, imagesave) 
        filename = f"{f_name}\\{name}_rgb_bottom_{s_name}.jpg"
        imagesave = cv2.cvtColor(self.frame_rgb2, cv2.COLOR_BGR2RGB)
        cv2.imwrite(filename, imagesave) 
        filename2 = f"{f_name}\\{name}_thermal_top_{s_name}.jpg"
        cv2.imwrite(filename2, self.frame.data)  
        filename2 = f"{f_name}\\{name}_thermal_bottom_{s_name}.jpg"
        cv2.imwrite(filename2, self.frame2.data)
        if self.side == 0:
            messagebox.showinfo("Image Saved", f"Saved as {data['H/N']}")
            self.clear_form()
        else:
            messagebox.showinfo("Warning", "Change foot side and Capture image",icon="warning")
             
        self.new_window.destroy()
               
    def save_data(self):
            # Get all form data
        now = datetime.now()
        formatted_string = now.strftime("%d_%m_%Y %H_%M_%S")
        self.data = {
            'H/N': self.hn_entry.get(),
            'Date': formatted_string,
           
        }
       
        # Validate required fields
        if not self.data['H/N']:
            messagebox.showerror("Error", "Please fill in H/N and Name fields")
            return
        if self.footL.get()==False and self.footR.get()==False:
            messagebox.showerror("Error", "Please select foot side")
            return
        #self.capture_image(self.data)
        # In a real application, you would save to a database or file
        print("Saving patient data:")
        for key, value in self.data.items():
            self.log_info(f"{key}: {value}")
        
        self.open_new_window()

        #messagebox.showinfo("Success", "Patient information saved successfully!")   
        
    def log_info(self, message):
        """Add message to info panel"""
        self.info_text.insert(tk.END, f"{time.strftime('%H:%M:%S')} - {message}\n")
        self.info_text.see(tk.END)
        
    def on_frame(self, _camera, camera_frame, renderer):
            """Frame callback - called when new frame is available"""
            with renderer.frame_condition:
                renderer.frame = camera_frame.color_argb8888
                renderer.frame_condition.notify()   
    
    def on_frame2(self, _camera, camera_frame, renderer):
            """Frame callback - called when new frame is available"""
            with renderer.frame_condition2:
                renderer.frame2 = camera_frame.color_argb8888
                renderer.frame_condition2.notify()   
                
    def on_palette_change(self, event=None):
        """Handle color palette change"""
        if self.camera and self.busy:
            palette_name = self.palette_var.get()
            try:
                palette = getattr(SeekCameraColorPalette, palette_name)
                self.camera.color_palette = palette
                self.log_info(f"Color palette changed to {palette_name}")
            except AttributeError:
                self.log_info(f"Invalid color palette: {palette_name}")
                
        if self.camera2 and self.busy2:
            palette_name = self.palette_var.get()
            try:
                palette = getattr(SeekCameraColorPalette, palette_name)
                self.camera2.color_palette = palette
                self.log_info(f"Color palette changed to {palette_name}")
            except AttributeError:
                self.log_info(f"Invalid color palette: {palette_name}")
                
    def on_palette_change2(self, event=None):
        """Handle color palette change"""
        if self.camera2 and self.busy2:
            palette_name = self.palette_var.get()
            try:
                palette = getattr(SeekCameraColorPalette, palette_name)
                self.camera2.color_palette = palette
                self.log_info(f"Color palette changed to {palette_name}")
            except AttributeError:
                self.log_info(f"Invalid color palette: {palette_name}")
                
    def start_thermal_camera(self):
        """Start the thermal camera"""
        if self.running:
            return
            
        self.running = True
        self.start_thermal_btn.config(state=tk.DISABLED)
        self.stop_thermal_btn.config(state=tk.NORMAL)
        self.thermal_status_label.config(text="Status: Starting...")
        self.thermal_camera_worker()
        # Start thermal camera in separate thread
        self.camera_thread = Thread(target=self.update_thermal_image, daemon=True)
        self.camera_thread.start()
        #self.camera_thread2 = Thread(target=self.update_thermal_image2, daemon=True)
        #self.camera_thread2.start()
        
        # Start thermal image update loop
        #self.update_thermal_image()
   
        
    def stop_thermal_camera(self):
        """Stop the thermal camera"""
        
        self.running = False
        self.running2 = False
        self.start_thermal_btn.config(state=tk.NORMAL)
        self.stop_thermal_btn.config(state=tk.DISABLED)
        self.thermal_status_label.config(text="Status: Stopping...")
     
        if self.manager:
            try:
                if self.camera and self.busy:
                    print("stop")
                    self.frame_condition.release()
                    self.camera.capture_session_stop()
                 
                    #self.manager = None
                    print("stop1")
                    self.log_info("stop")
                   #self.manager.destroy()
                if self.camera2 and self.busy2:
                    print("stop2")
                    print(self.camera2.chipid)
                    self.frame_condition2.release()
                    self.camera2.capture_session_stop()
                    self.camera_thread.join()
                    #self.manager = None
                    print("stop2")
                    self.log_info("stop2")
                #self.manager = None
            except Exception as e:
                print("erro")
                self.log_info(f"Error stopping thermal camera: {e}")
        print("endstop")
        self.manager.destroy()
        self.busy = False
        self.camera = None
        self.frame = None
        self.busy2 = False
        self.camera2 = None
        self.frame2 = None

        self.thermal_label.config(image="", text="Thermal camera stopped\nClick 'Start Thermal' to begin")
        self.thermal_status_label.config(text="Status: Not Connected")
        self.thermal_label2.config(image="", text="Thermal2 camera stopped\nClick 'Start Thermal' to begin")
       
  
        
    def start_webcam(self):
        """Start the webcam"""
        if self.webcam_running:
            return
        self.imageoverlay = cv2.imread("foot2.png")
        self.webcam_running = True
        self.start_webcam_btn.config(state=tk.DISABLED)
        self.stop_webcam_btn.config(state=tk.NORMAL)
        self.webcam_status_label.config(text="Status: Starting...")
        self.webcam_worker()
        # Start webcam in separate thread
        self.webcam_thread = Thread(target=self.update_webcam_image, daemon=True)
        self.webcam_thread.start()
        self.start_webcam2()
        # Start webcam image update loop
        #self.update_webcam_image()
    def start_webcam2(self):
        """Start the webcam"""
        if self.webcam_running2:
            return
        self.imageoverlayR = cv2.imread("footR.png")
        self.webcam_running = True
        self.webcam_running2 = True
        #self.start_webcam_btn2.config(state=tk.DISABLED)
        #self.stop_webcam_btn2.config(state=tk.NORMAL)
        self.webcam_status_label.config(text="Status: Starting...")
        self.webcam_worker2()
        # Start webcam in separate thread
        self.webcam_thread2 = Thread(target=self.update_webcam_image2, daemon=True)
        self.webcam_thread2.start()
        
        # Start webcam image update loop
        #self.update_webcam_image()
        
    def stop_webcam(self):
        """Stop the webcam"""
        self.webcam_running = False
        self.start_webcam_btn.config(state=tk.NORMAL)
        self.stop_webcam_btn.config(state=tk.DISABLED)
        self.webcam_status_label.config(text="Status: Stopping...")
        
        if self.webcam:
            try:
                self.webcam.release()
                self.webcam = None
            except Exception as e:
                self.log_info(f"Error stopping webcam: {e}")
        
        self.webcam_label.config(image="", text="Webcam stopped\nClick 'Start Webcam' to begin")
        self.webcam_status_label.config(text="Status: Not Connected")
        self.stop_webcam2()
   
    def stop_webcam2(self):
        """Stop the webcam"""
        self.webcam_running2 = False
        #self.start_webcam_btn2.config(state=tk.NORMAL)
        #self.stop_webcam_btn2.config(state=tk.DISABLED)
        self.webcam_status_label.config(text="Status: Stopping...")
        
        if self.webcam2:
            try:
                self.webcam2.release()
                self.webcam2 = None
            except Exception as e:
                self.log_info(f"Error stopping webcam: {e}")
        
        self.webcam_label.config(image="", text="Webcam stopped\nClick 'Start Webcam' to begin")
        self.webcam_status_label.config(text="Status: Not Connected")
        
    def webcam_worker(self):
        """Webcam worker thread"""
        try:
            device_id = int(0)
            print("Device ID:", device_id)
            self.webcam = cv2.VideoCapture(device_id,cv2.CAP_DSHOW)
            print("start webcam1")
            if not self.webcam.isOpened():
                self.log_info(f"Failed to open webcam device {device_id}")
                self.root.after(0, lambda: self.stop_webcam())
                return
                
            self.log_info(f"Webcam device {device_id} opened successfully")
            self.root.after(0, lambda: self.webcam_status_label.config(text="Status: Connected"))
            width = self.webcam.get(cv2.CAP_PROP_FRAME_WIDTH)
            height = self.webcam.get(cv2.CAP_PROP_FRAME_HEIGHT)
            # Set webcam properties
            self.webcam.set(cv2.CAP_PROP_FRAME_WIDTH, 800)
            self.webcam.set(cv2.CAP_PROP_FRAME_HEIGHT, 600)
            self.webcam.set(cv2.CAP_PROP_FPS, 30)

        except Exception as e:
            self.log_info(f"Webcam worker error: {e}")
            self.root.after(0, lambda: messagebox.showerror("Webcam Error", f"Failed to initialize webcam: {e}"))
            self.root.after(0, lambda: self.stop_webcam())
            
    def webcam_worker2(self):
        """Webcam worker thread"""
        try:
            device_id = int(1)
            self.webcam2 = cv2.VideoCapture(device_id,cv2.CAP_DSHOW)
            
            if not self.webcam2.isOpened():
                self.log_info(f"Failed to open webcam device2 {device_id}")
                self.root.after(0, lambda: self.stop_webcam())
                return
                
            self.log_info(f"Webcam2 device {device_id} opened successfully")
            self.root.after(0, lambda: self.webcam_status_label.config(text="Status: Connected"))
            
            # Set webcam properties
            self.webcam2.set(cv2.CAP_PROP_FRAME_WIDTH, 800)
            self.webcam2.set(cv2.CAP_PROP_FRAME_HEIGHT, 600)
            self.webcam2.set(cv2.CAP_PROP_FPS, 30)
            
        except Exception as e:
            self.log_info(f"Webcam worker error: {e}")
            self.root.after(0, lambda: messagebox.showerror("Webcam Error2", f"Failed to initialize webcam: {e}"))
            self.root.after(0, lambda: self.stop_webcam())    
            
    def update_webcam_image(self):
        """Update the webcam image"""
        if not self.webcam_running:
            return
        while self.webcam_running:    
            try:
                if self.webcam and self.webcam.isOpened():
                    ret, frame = self.webcam.read()
                    if ret:
                        # Convert BGR to RGB
                        self.frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        if self.overlay==True:
                            imag_over = self.overlay_image(self.frame_rgb,self.imageoverlayR,0,0,0.3)
                            rotated = cv2.rotate(imag_over, cv2.ROTATE_90_COUNTERCLOCKWISE)
                        else:
                            rotated = cv2.rotate(self.frame_rgb, cv2.ROTATE_90_COUNTERCLOCKWISE)

                        # Create PIL image
                        pil_image = Image.fromarray(rotated)
                        
                        # Resize for display
                        #display_width = 800
                        #display_height = 480
                        #pil_image = pil_image.resize((display_width, display_height), Image.LANCZOS)
                        
                        # Convert to PhotoImage
                        photo = ImageTk.PhotoImage(pil_image)
                        
                        # Update label
                        self.webcam_label.config(image=photo, text="")
                        self.webcam_label.image = photo  # Keep reference
                        
            except Exception as e:
                self.log_info(f"Webcam image update error: {e}")
        
        # Schedule next update
        #if self.webcam_running:
            #self.root.after(33, self.update_webcam_image)  # ~30 FPS
    def update_webcam_image2(self):
        """Update the webcam image"""
        if not self.webcam_running2:
            return
        while self.webcam_running2:    
            try:
                if self.webcam2 and self.webcam2.isOpened():
                    ret, frame = self.webcam2.read()
                    if ret:
                        # Convert BGR to RGB
                        self.frame_rgb2 = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        
                        if self.overlay==True:
                            imag_over = self.overlay_image(self.frame_rgb2,self.imageoverlay,0,0,0.3)
                            rotated = cv2.rotate(imag_over, cv2.ROTATE_90_COUNTERCLOCKWISE)
                        else:
                            rotated = cv2.rotate(self.frame_rgb2, cv2.ROTATE_90_COUNTERCLOCKWISE)

                        # Create PIL image
                        pil_image = Image.fromarray(rotated)
                        
                        
                        # Create PIL image
                        #pil_image = Image.fromarray(self.frame_rgb2)
                        
                        # Resize for display
                        #display_width = 640
                        #display_height = 480
                        #pil_image = pil_image.resize((display_width, display_height), Image.LANCZOS)
                        
                        # Convert to PhotoImage
                        photo = ImageTk.PhotoImage(pil_image)
                        
                        # Update label
                        self.webcam_label2.config(image=photo, text="")
                        self.webcam_label2.image = photo  # Keep reference
                        
            except Exception as e:
                self.log_info(f"Webcam image update error: {e}")
        
        # Schedule next update
        #if self.webcam_running:
            #self.root.after(33, self.update_webcam_image)  # ~30 FPS
        
    def thermal_camera_worker(self):
        """Thermal camera worker thread"""
        try:
            self.manager = SeekCameraManager(SeekCameraIOType.USB)
                       
            self.manager.register_event_callback(self.on_event, self)
        
            self.log_info("Thermal camera manager initialized")
         
                        
         
                
        except Exception as e:
            self.log_info(f"Thermal camera worker error: {e}")
            self.root.after(0, lambda: messagebox.showerror("Thermal Camera Error", f"Failed to initialize thermal camera: {e}"))
            
   
            
    def on_event(self, camera, event_type, event_status, renderer):
        """Thermal camera event callback"""
        self.log_info("on_event")
        event_msg = f"THERMAL {str(event_type)}: {camera.chipid}"
        self.root.after(0, lambda: self.log_info(event_msg))
        print(event_msg)
        
        if event_type == SeekCameraManagerEvent.CONNECT:
            if camera.chipid == "E61738A10618":
            
                self.log_info("conneCt")    
                # Claim the renderer
                renderer.busy = True
                renderer.camera = camera
                renderer.first_frame = True
                # Set color palette
                try:
                    palette = getattr(SeekCameraColorPalette, self.palette_var.get())
                    camera.color_palette = palette
                except AttributeError:
                    camera.color_palette = SeekCameraColorPalette.TYRIAN
                
                # Start imaging
                camera.register_frame_available_callback(self.on_frame, renderer)
                camera.capture_session_start(SeekCameraFrameFormat.COLOR_ARGB8888)
                print("in1")
                self.root.after(0, lambda: self.thermal_status_label.config(text="Status: Connected"))
            else:
             
                self.log_info("conneCt")    
                # Claim the renderer
                renderer.busy2 = True
                renderer.camera2 = camera
                renderer.first_frame2 = True
                
                # Set color palette
                try:
                    palette = getattr(SeekCameraColorPalette, self.palette_var.get())
                    renderer.camera2.color_palette = palette
                except AttributeError:
                    renderer.camera2.color_palette = SeekCameraColorPalette.TYRIAN
                
                # Start imaging
                renderer.camera2.register_frame_available_callback(self.on_frame2, renderer)
                renderer.camera2.capture_session_start(SeekCameraFrameFormat.COLOR_ARGB8888)
                print("in2")
                #self.root.after(0, lambda: self.thermal_status_label2.config(text="Status: Connected2"))
            
        elif event_type == SeekCameraManagerEvent.DISCONNECT:
            if renderer.camera == camera:
                camera.capture_session_stop()
                renderer.camera = None
                renderer.frame = None
                renderer.busy = False
                self.root.after(0, lambda: self.thermal_status_label.config(text="Status: Disconnected"))
                self.log_info("on_disconnect")
                
        elif event_type == SeekCameraManagerEvent.ERROR:
            error_msg = f"{str(event_status)}: {camera.chipid}"
            self.root.after(0, lambda: self.log_info(f"THERMAL ERROR - {error_msg}"))
            
        elif event_type == SeekCameraManagerEvent.READY_TO_PAIR:
            self.root.after(0, lambda: self.log_info("Thermal camera ready to pair"))
            
    
            
    def update_thermal_image(self):
        """Update the thermal image"""
        if not self.running:
            return
        while self.running:    
            try:
                # Wait for new frame with timeout
                with self.frame_condition:
                    if self.frame_condition.wait(0.15):  # 150ms timeout
                        if self.frame and hasattr(self.frame, 'data'):
                            img_data = self.frame.data
                            
                            # Convert to PIL Image
                            if img_data is not None and img_data.size > 0:
                                # Convert from ARGB to RGB
                                if len(img_data.shape) == 3 and img_data.shape[2] == 4:
                                    # Remove alpha channel and convert ARGB to RGB
                                    img_rgb = img_data[:, :, [2, 1, 0]]  # BGR to RGB
                                else:
                                    img_rgb = img_data
                                
                                # Create PIL image
                                pil_image = Image.fromarray(img_rgb.astype(np.uint8))
                                
                                # Resize for display (scale by 2x)
                                if self.first_frame:
                                    self.display_width = pil_image.width * 2
                                    self.display_height = pil_image.height * 2
                                    self.first_frame = False
                                
                                pil_image = pil_image.resize((self.display_width, self.display_height), Image.NEAREST)
                                pil_image = pil_image.rotate(90, expand=True)
                                # Convert to PhotoImage
                                photo = ImageTk.PhotoImage(pil_image)
                                
                                # Update label
                                self.thermal_label.config(image=photo, text="")
                                self.thermal_label.image = photo  # Keep reference
                with self.frame_condition2:
                    if self.frame_condition2.wait(0.15):  # 150ms timeout
                        if self.frame2 and hasattr(self.frame2, 'data'):
                            img_data2 = self.frame2.data
                            
                            # Convert to PIL Image
                            if img_data2 is not None and img_data2.size > 0:
                                # Convert from ARGB to RGB
                                if len(img_data2.shape) == 3 and img_data2.shape[2] == 4:
                                    # Remove alpha channel and convert ARGB to RGB
                                    img_rgb2 = img_data2[:, :, [2, 1, 0]]  # BGR to RGB
                                else:
                                    img_rgb2 = img_data2
                                
                                # Create PIL image
                                pil_image2 = Image.fromarray(img_rgb2.astype(np.uint8))
                                
                                # Resize for display (scale by 2x)
                                if self.first_frame2:
                                    self.display_width2 = pil_image2.width * 2
                                    self.display_height2 = pil_image2.height * 2
                                    self.first_frame2 = False
                                
                                pil_image2 = pil_image2.resize((self.display_width2, self.display_height2), Image.NEAREST)
                                pil_image2 = pil_image2.rotate(90, expand=True)
                                # Convert to PhotoImage
                                photo2 = ImageTk.PhotoImage(pil_image2)
                                
                                # Update label
                                self.thermal_label2.config(image=photo2, text="")
                                self.thermal_label2.image = photo2  # Keep reference
                                
            except Exception as e:
                self.log_info(f"Thermal image update error: {e}")
        
        # Schedule next update
        #if self.running:
            #self.root.after(50, self.update_thermal_image)  # Update every 50ms.log_info(f"Image update error: {e}"
   
        

            
    def on_closing(self):
        """Handle window closing"""
        self.stop_thermal_camera()
        self.stop_webcam()
        #self.stop_webcam2()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = ThermalCameraGUI(root)
    
    # Handle window closing
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        app.on_closing()


if __name__ == "__main__":
    main()