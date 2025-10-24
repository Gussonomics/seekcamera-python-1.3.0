import tkinter as tk
from tkinter import ttk, messagebox
from threading import Condition, Thread
import time
from PIL import Image, ImageTk
import numpy as np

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
        self.root = root
        self.root.title("Seek Thermal Camera - Tkinter GUI")
        self.root.geometry("800x600")
        
        # Camera and frame management
        self.busy = False
        self.frame = SeekFrame()
        self.camera = SeekCamera()
        self.camera2 = SeekCamera()
        self.frame_condition = Condition()
        self.first_frame = True
        self.running = False
        self.manager = None
        
        # GUI setup
        self.setup_gui()
        
        # Start camera thread
        self.camera_thread = None
        
    def setup_gui(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # Control panel
        control_frame = ttk.LabelFrame(main_frame, text="Camera Controls", padding="5")
        control_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Start/Stop buttons
        self.start_btn = ttk.Button(control_frame, text="Start Camera", command=self.start_camera)
        self.start_btn.grid(row=0, column=0, padx=(0, 5))
        
        self.stop_btn = ttk.Button(control_frame, text="Stop Camera", command=self.stop_camera, state=tk.DISABLED)
        self.stop_btn.grid(row=0, column=1, padx=(0, 5))
        
        # Status label
        self.status_label = ttk.Label(control_frame, text="Status: Not Connected")
        self.status_label.grid(row=0, column=2, padx=(20, 0))
        
        # Color palette selection
        ttk.Label(control_frame, text="Color Palette:").grid(row=1, column=0, sticky=tk.W, pady=(5, 0))
        self.palette_var = tk.StringVar(value="TYRIAN")
        palette_combo = ttk.Combobox(control_frame, textvariable=self.palette_var, 
                                   values=["TYRIAN", "IRON", "HI_CONTRAST", "RAINBOW", "LAVA", "ARCTIC"])
        palette_combo.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(5, 0))
        palette_combo.bind('<<ComboboxSelected>>', self.on_palette_change)
        
        # Image display area
        self.image_frame = ttk.LabelFrame(main_frame, text="Thermal Image", padding="5")
        self.image_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Image label
        self.image_label = ttk.Label(self.image_frame, text="No image available\nClick 'Start Camera' to begin")
        self.image_label.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure image frame grid
        self.image_frame.columnconfigure(0, weight=1)
        self.image_frame.rowconfigure(0, weight=1)
        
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
        
    def log_info(self, message):
        """Add message to info panel"""
        self.info_text.insert(tk.END, f"{time.strftime('%H:%M:%S')} - {message}\n")
        self.info_text.see(tk.END)
        
    def on_palette_change(self, event=None):
        """Handle color palette change"""
        print(self.camera.chipid)
        if self.camera and self.busy:
            palette_name = self.palette_var.get()
            try:
                palette = getattr(SeekCameraColorPalette, palette_name)
                self.camera.color_palette = palette
                self.log_info(f"Color palette changed to {palette_name}")
            except AttributeError:
                self.log_info(f"Invalid color palette: {palette_name}")
                
    def start_camera(self):
        """Start the camera"""
        if self.running:
            return
            
        self.running = True
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.status_label.config(text="Status: Starting...")
        self.camera_worker()
        # Start camera in separate thread
        self.camera_thread = Thread(target=self.update_image, daemon=True)
        self.camera_thread.start()
        
        # Start image update loop
       #self.update_image()
        
    def stop_camera(self):
        """Stop the camera"""
        self.running = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.status_label.config(text="Status: Stopping...")
        
        if self.manager:
            try:
                if self.camera and self.busy:
                    self.camera.capture_session_stop()
                self.manager = None
            except Exception as e:
                self.log_info(f"Error stopping camera: {e}")
        
        self.busy = False
        self.camera = None
        self.frame = None
        self.image_label.config(image="", text="Camera stopped\nClick 'Start Camera' to begin")
        self.status_label.config(text="Status: Not Connected")
        
    def camera_worker(self):
        """Camera worker thread"""
        try:
            self.manager = SeekCameraManager(SeekCameraIOType.USB)
            self.manager.register_event_callback(self.on_event, self)
            self.log_info("Camera manager initialized")
            
            #while self.running:
                #time.sleep(0.1)  # Small delay to prevent busy waiting
                
        except Exception as e:
            self.log_info(f"Camera worker error: {e}")
            self.root.after(0, lambda: messagebox.showerror("Camera Error", f"Failed to initialize camera: {e}"))
            
    def on_frame(self, _camera, camera_frame, renderer):
        """Frame callback - called when new frame is available"""
        with renderer.frame_condition:
            renderer.frame = camera_frame.color_argb8888
            renderer.frame_condition.notify()
            
    def on_event(self, camera, event_type, event_status, renderer):
        """Camera event callback"""
        event_msg = f"{str(event_type)}: {camera.chipid}"
        self.root.after(0, lambda: self.log_info(event_msg))
        print(event_msg)
        if event_type == SeekCameraManagerEvent.CONNECT:
            if renderer.busy:
                return
                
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
            
            self.root.after(0, lambda: self.status_label.config(text="Status: Connected"))
            
        elif event_type == SeekCameraManagerEvent.DISCONNECT:
            if renderer.camera == camera:
                camera.capture_session_stop()
                renderer.camera = None
                renderer.frame = None
                renderer.busy = False
                self.root.after(0, lambda: self.status_label.config(text="Status: Disconnected"))
                
        elif event_type == SeekCameraManagerEvent.ERROR:
            error_msg = f"{str(event_status)}: {camera.chipid}"
            self.root.after(0, lambda: self.log_info(f"ERROR - {error_msg}"))
            
        elif event_type == SeekCameraManagerEvent.READY_TO_PAIR:
            self.root.after(0, lambda: self.log_info("Camera ready to pair"))
            
    def update_image(self):
        """Update the displayed image"""
        if not self.running:
            return
            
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
                            
                            # Convert to PhotoImage
                            photo = ImageTk.PhotoImage(pil_image)
                            
                            # Update label
                            self.image_label.config(image=photo, text="")
                            self.image_label.image = photo  # Keep reference
                            
        except Exception as e:
            self.log_info(f"Image update error: {e}")
        
        # Schedule next update
        if self.running:
            self.root.after(50, self.update_image)  # Update every 50ms
            
    def on_closing(self):
        """Handle window closing"""
        self.stop_camera()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = ThermalCameraGUI(root)
    
    # Handle window closing
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        app.stop_camera()


if __name__ == "__main__":
    main()