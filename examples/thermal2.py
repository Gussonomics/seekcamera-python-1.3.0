#!/usr/bin/env python3
"""
Dual Seek Thermal Camera Capture using the official seekcamera-python SDK
Requires: pip install seekcamera-python opencv-python numpy
"""

import cv2
import numpy as np
import threading
import time
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import logging

# Import the official Seek Camera SDK
try:
    from seekcamera import (
        SeekCameraManager,
        SeekCameraManagerEvent,
        SeekCameraColorPalette,
        SeekCameraIOType,
        SeekFrame,
        SeekCamera
    )
except ImportError as e:
    print("Error: seekcamera-python not installed. Run: pip install seekcamera-python")
    print(f"Import error: {e}")
    exit(1)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class CameraInfo:
    """Information about a connected Seek camera"""
    camera: SeekCamera
    serial_number: str
    model_name: str
    firmware_version: str
    frame_width: int
    frame_height: int

class DualSeekCameraManager:
    """Manages two Seek Thermal cameras simultaneously"""
    
    def __init__(self):
        self.manager = SeekCameraManager(SeekCameraIOType.USB)
        self.cameras: List[CameraInfo] = []
        self.frames: Dict[str, np.ndarray] = {}
        self.thermal_frames: Dict[str, np.ndarray] = {}
        self.frame_locks = {}
        self.capture_active = False
        self.display_active = False
        self.frame_callbacks = {}
        
        # Threading
        self.capture_threads = []
        self.display_thread = None
        
    def initialize(self) -> bool:
        """Initialize the camera manager and discover cameras"""
        try:
            # First, let's check if we can find cameras via PyUSB
            import usb.core
            usb_devices = usb.core.find(find_all=True, idVendor=0x289d)
            usb_count = len(list(usb_devices))
            logger.info(f"PyUSB found {usb_count} Seek devices at USB level")
            
            if usb_count == 0:
                logger.error("No Seek devices found at USB level. Check:")
                logger.error("1. Cameras are plugged in and powered")
                logger.error("2. USB cables and ports")
                logger.error("3. USB permissions (Linux) or drivers (Windows)")
                return False
            
            # Wait a moment for SDK to detect
            time.sleep(2)
            
            # Get list of available cameras via SDK
            camera_list = self.manager.cameras
            logger.info(f"SDK found {len(camera_list)} cameras")
            
            if len(camera_list) == 0:
                logger.error("SDK cannot access cameras even though USB devices exist")
                logger.error("This usually indicates a permissions or driver issue")
                return False
            
            if len(camera_list) < 2:
                logger.warning(f"Only {len(camera_list)} camera(s) found, need 2")
                logger.info("Proceeding with available cameras for testing...")
            
            # Initialize available cameras (up to 2)
            for i, camera in enumerate(camera_list[:2]):
                try:
                    camera_info = self._get_camera_info(camera)
                    self.cameras.append(camera_info)
                    self.frame_locks[camera_info.serial_number] = threading.Lock()
                    logger.info(f"Camera {i+1}: {camera_info.model_name} - S/N: {camera_info.serial_number}")
                    
                except Exception as e:
                    logger.error(f"Failed to initialize camera {i+1}: {e}")
                    continue
            
            if len(self.cameras) == 0:
                logger.error("Could not initialize any cameras")
                return False
            
            logger.info(f"Successfully initialized {len(self.cameras)} camera(s)")
            return len(self.cameras) > 0
            
        except ImportError:
            logger.error("PyUSB not available for device checking")
            # Continue with SDK-only detection
            pass
        except Exception as e:
            logger.error(f"Failed to initialize camera manager: {e}")
            return False
    
    def _get_camera_info(self, camera: SeekCamera) -> CameraInfo:
        """Get detailed information about a camera"""
        return CameraInfo(
            camera=camera,
            serial_number=getattr(camera, 'serial_number', 'Unknown'),
            model_name=getattr(camera, 'model_name', 'Unknown'),
            firmware_version=getattr(camera, 'firmware_version', 'Unknown'),
            frame_width=getattr(camera, 'frame_width', 320),
            frame_height=getattr(camera, 'frame_height', 240)
        )
    
    def _on_camera_connect(self, camera: SeekCamera, event_type):
        """Handle camera connect event"""
        logger.info(f"Camera connected: {camera.model_name} - {camera.serial_number}")
    
    def _on_camera_disconnect(self, camera: SeekCamera, event_type):
        """Handle camera disconnect event"""
        logger.info(f"Camera disconnected: {camera.model_name} - {camera.serial_number}")
    
    def start_capture(self, color_palette: SeekCameraColorPalette = SeekCameraColorPalette.WHITE_HOT) -> bool:
        """Start capturing from both cameras"""
        if self.capture_active:
            logger.warning("Capture already active")
            return False
        
        try:
            self.capture_active = True
            
            # Start capture thread for each camera
            for camera_info in self.cameras:
                thread = threading.Thread(
                    target=self._capture_loop,
                    args=(camera_info, color_palette),
                    daemon=True
                )
                self.capture_threads.append(thread)
                thread.start()
                
            logger.info("Started capture for both cameras")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start capture: {e}")
            self.capture_active = False
            return False
    
    def _capture_loop(self, camera_info: CameraInfo, color_palette: SeekCameraColorPalette):
        """Capture loop for a single camera"""
        camera = camera_info.camera
        serial = camera_info.serial_number
        
        try:
            # Open the camera using context manager
            with camera:
                logger.info(f"Opened camera: {serial}")
                
                while self.capture_active:
                    try:
                        # Capture a frame
                        frame = camera.capture_session()
                        
                        if frame is not None:
                            # Get thermal data as numpy array
                            thermal_data = frame.thermography_float
                            if thermal_data is not None:
                                thermal_frame = np.array(thermal_data, dtype=np.float32)
                                thermal_frame = thermal_frame.reshape((camera_info.frame_height, camera_info.frame_width))
                            else:
                                # Fallback to raw data
                                thermal_data = frame.data
                                thermal_frame = np.array(thermal_data, dtype=np.uint16)
                                thermal_frame = thermal_frame.reshape((camera_info.frame_height, camera_info.frame_width))
                            
                            # Get color-mapped image
                            try:
                                color_frame = frame.to_image(color_palette)
                                # Convert PIL image to numpy array
                                color_array = np.array(color_frame)
                                
                                # Convert RGB to BGR for OpenCV
                                if len(color_array.shape) == 3 and color_array.shape[2] == 3:
                                    color_array = cv2.cvtColor(color_array, cv2.COLOR_RGB2BGR)
                            except Exception as e:
                                logger.warning(f"Color conversion error: {e}")
                                # Create grayscale fallback
                                if thermal_frame.dtype == np.float32:
                                    normalized = ((thermal_frame - np.min(thermal_frame)) / 
                                                (np.max(thermal_frame) - np.min(thermal_frame)) * 255).astype(np.uint8)
                                else:
                                    normalized = ((thermal_frame - np.min(thermal_frame)) / 
                                                (np.max(thermal_frame) - np.min(thermal_frame)) * 255).astype(np.uint8)
                                color_array = cv2.applyColorMap(normalized, cv2.COLORMAP_JET)
                            
                            # Store frames thread-safely
                            with self.frame_locks[serial]:
                                self.frames[serial] = color_array
                                self.thermal_frames[serial] = thermal_frame
                            
                            # Call custom callback if set
                            if serial in self.frame_callbacks:
                                self.frame_callbacks[serial](serial, color_array, thermal_frame)
                                
                            # Frame rate control
                            time.sleep(0.033)  # ~30 FPS
                            
                    except Exception as e:
                        logger.warning(f"Frame capture error for {serial}: {e}")
                        time.sleep(0.1)
                        
        except Exception as e:
            logger.error(f"Camera loop error for {serial}: {e}")
        
        logger.info(f"Capture stopped for camera: {serial}")
    
    def start_display(self, window_name: str = "Dual Seek Thermal Cameras"):
        """Start displaying frames from both cameras"""
        if self.display_active:
            return
        
        self.display_active = True
        self.display_thread = threading.Thread(
            target=self._display_loop,
            args=(window_name,),
            daemon=True
        )
        self.display_thread.start()
    
    def _display_loop(self, window_name: str):
        """Display loop showing both camera feeds"""
        logger.info(f"Starting display window: {window_name}")
        logger.info("Press 'q' to quit, 's' to save frames, 'p' to change palette")
        
        current_palette = SeekCameraColorPalette.WHITE_HOT
        palette_names = {
            SeekCameraColorPalette.WHITE_HOT: "White Hot",
            SeekCameraColorPalette.BLACK_HOT: "Black Hot",
            SeekCameraColorPalette.SPECTRA: "Spectra",
            SeekCameraColorPalette.PRISM: "Prism",
            SeekCameraColorPalette.TYRIAN: "Tyrian",
            SeekCameraColorPalette.IRON: "Iron",
            SeekCameraColorPalette.AMBER: "Amber",
            SeekCameraColorPalette.HI: "Hi",
            SeekCameraColorPalette.GREEN: "Green"
        }
        
        # Use available palettes (some might not be available in all SDK versions)
        available_palettes = []
        for palette in palette_names.keys():
            try:
                available_palettes.append(palette)
            except:
                pass
        
        if not available_palettes:
            available_palettes = [SeekCameraColorPalette.WHITE_HOT]
        
        palette_index = 0
        
        while self.display_active and self.capture_active:
            try:
                display_frame = None
                camera_serials = [cam.serial_number for cam in self.cameras]
                
                if len(camera_serials) >= 2:
                    serial1, serial2 = camera_serials[0], camera_serials[1]
                    
                    # Get frames safely
                    frame1 = frame2 = None
                    
                    if serial1 in self.frames:
                        with self.frame_locks[serial1]:
                            frame1 = self.frames[serial1].copy() if serial1 in self.frames else None
                    
                    if serial2 in self.frames:
                        with self.frame_locks[serial2]:
                            frame2 = self.frames[serial2].copy() if serial2 in self.frames else None
                    
                    # Create side-by-side display
                    if frame1 is not None and frame2 is not None:
                        # Resize frames to same height
                        height = min(frame1.shape[0], frame2.shape[0])
                        width1 = int(frame1.shape[1] * height / frame1.shape[0])
                        width2 = int(frame2.shape[1] * height / frame2.shape[0])
                        
                        frame1_resized = cv2.resize(frame1, (width1, height))
                        frame2_resized = cv2.resize(frame2, (width2, height))
                        
                        # Add labels
                        cv2.putText(frame1_resized, f"Camera 1: {serial1}", 
                                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                        cv2.putText(frame2_resized, f"Camera 2: {serial2}", 
                                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                        
                        # Combine horizontally
                        display_frame = np.hstack([frame1_resized, frame2_resized])
                        
                        # Add palette info
                        palette_name = palette_names.get(current_palette, "Unknown")
                        cv2.putText(display_frame, f"Palette: {palette_name}", 
                                   (10, display_frame.shape[0] - 10), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                if display_frame is not None:
                    cv2.imshow(window_name, display_frame)
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                
                if key == ord('q'):
                    break
                elif key == ord('s'):
                    self._save_frames()
                elif key == ord('p'):
                    # Change palette
                    palette_index = (palette_index + 1) % len(available_palettes)
                    current_palette = available_palettes[palette_index]
                    palette_name = palette_names.get(current_palette, "Unknown")
                    logger.info(f"Changed palette to: {palette_name}")
                    
            except Exception as e:
                logger.error(f"Display error: {e}")
                time.sleep(0.1)
        
        cv2.destroyAllWindows()
        self.display_active = False
        logger.info("Display window closed")
    
    def _save_frames(self):
        """Save current frames from both cameras"""
        timestamp = int(time.time())
        
        for i, camera_info in enumerate(self.cameras):
            serial = camera_info.serial_number
            
            if serial in self.frames:
                with self.frame_locks[serial]:
                    if serial in self.frames:
                        # Save color frame
                        color_filename = f"seek_camera_{i+1}_{serial}_{timestamp}_color.jpg"
                        cv2.imwrite(color_filename, self.frames[serial])
                        
                        # Save thermal data as numpy file
                        if serial in self.thermal_frames:
                            thermal_filename = f"seek_camera_{i+1}_{serial}_{timestamp}_thermal.npy"
                            np.save(thermal_filename, self.thermal_frames[serial])
                        
                        logger.info(f"Saved frames for camera {i+1}: {color_filename}")
    
    def set_frame_callback(self, camera_index: int, callback):
        """Set a custom callback for frame processing"""
        if 0 <= camera_index < len(self.cameras):
            serial = self.cameras[camera_index].serial_number
            self.frame_callbacks[serial] = callback
    
    def get_latest_frames(self) -> Dict[str, Tuple[np.ndarray, np.ndarray]]:
        """Get latest frames from all cameras"""
        result = {}
        
        for camera_info in self.cameras:
            serial = camera_info.serial_number
            if serial in self.frames:
                with self.frame_locks[serial]:
                    if serial in self.frames and serial in self.thermal_frames:
                        result[serial] = (
                            self.frames[serial].copy(),
                            self.thermal_frames[serial].copy()
                        )
        
        return result
    
    def get_temperature_at_point(self, camera_index: int, x: int, y: int) -> Optional[float]:
        """Get temperature at specific point in thermal frame"""
        if 0 <= camera_index < len(self.cameras):
            serial = self.cameras[camera_index].serial_number
            if serial in self.thermal_frames:
                with self.frame_locks[serial]:
                    thermal_frame = self.thermal_frames[serial]
                    if 0 <= y < thermal_frame.shape[0] and 0 <= x < thermal_frame.shape[1]:
                        # Get raw or float temperature value
                        temp_value = thermal_frame[y, x]
                        
                        # If it's already in Celsius (float32), return as-is
                        if thermal_frame.dtype == np.float32:
                            return float(temp_value)
                        else:
                            # Convert raw value to temperature (simplified for uint16)
                            temp_kelvin = temp_value / 64.0  # Approximate conversion
                            temp_celsius = temp_kelvin - 273.15
                            return temp_celsius
        
        return None
    
    def stop(self):
        """Stop all capture and display operations"""
        logger.info("Stopping dual camera capture...")
        
        # Stop capture
        self.capture_active = False
        self.display_active = False
        
        # Wait for threads to finish
        for thread in self.capture_threads:
            thread.join(timeout=2.0)
        
        if self.display_thread:
            self.display_thread.join(timeout=2.0)
        
        logger.info("Dual camera capture stopped")
    
    def get_camera_info(self) -> List[Dict]:
        """Get information about connected cameras"""
        info_list = []
        
        for i, camera_info in enumerate(self.cameras):
            info = {
                'index': i,
                'serial_number': camera_info.serial_number,
                'model_name': camera_info.model_name,
                'firmware_version': camera_info.firmware_version,
                'resolution': f"{camera_info.frame_width}x{camera_info.frame_height}"
            }
            info_list.append(info)
        
        return info_list


# Example usage and demonstration
def main():
    """Main function demonstrating dual camera usage"""
    
    # Create dual camera manager
    dual_manager = DualSeekCameraManager()
    
    try:
        # Initialize cameras
        print("Initializing cameras...")
        if not dual_manager.initialize():
            print("Failed to initialize cameras. Check connections.")
            return
        
        # Print camera information
        print("\nConnected Cameras:")
        for info in dual_manager.get_camera_info():
            print(f"Camera {info['index'] + 1}: {info['model_name']} "
                  f"S/N:{info['serial_number']} {info['resolution']}")
        
        # Set up custom frame callbacks
        def camera1_callback(serial, color_frame, thermal_frame):
            # Example: Print temperature at center
            height, width = thermal_frame.shape
            center_temp = dual_manager.get_temperature_at_point(0, width//2, height//2)
            if center_temp is not None:
                print(f"Camera 1 center temp: {center_temp:.1f}°C")
        
        def camera2_callback(serial, color_frame, thermal_frame):
            # Example: Check for hot spots
            if thermal_frame.dtype == np.float32:
                # Already in Celsius
                max_temp = np.max(thermal_frame)
            else:
                # Convert from raw
                max_temp_raw = np.max(thermal_frame)
                max_temp = (max_temp_raw / 64.0) - 273.15  # Simplified conversion
                
            if max_temp > 30:  # Alert if over 30°C
                print(f"Camera 2 hot spot detected: {max_temp:.1f}°C")
        
        dual_manager.set_frame_callback(0, camera1_callback)
        dual_manager.set_frame_callback(1, camera2_callback)
        
        # Start capture
        print("\nStarting capture...")
        if not dual_manager.start_capture():
            print("Failed to start capture")
            return
        
        # Start display
        print("Starting display...")
        dual_manager.start_display()
        
        # Let it run
        print("\nCapture active. Display window controls:")
        print("- Press 'q' to quit")
        print("- Press 's' to save current frames")
        print("- Press 'p' to cycle color palettes")
        
        # Keep main thread alive
        try:
            while dual_manager.capture_active:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nInterrupted by user")
        
    except Exception as e:
        print(f"Error in main: {e}")
    
    finally:
        # Clean shutdown
        dual_manager.stop()
        print("Program terminated")


if __name__ == "__main__":
    main()