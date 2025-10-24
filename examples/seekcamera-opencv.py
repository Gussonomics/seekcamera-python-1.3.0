

from threading import Condition

import cv2

from seekcamera import (
    SeekCameraIOType,
    SeekCameraColorPalette,
    SeekCameraManager,
    SeekCameraManagerEvent,
    SeekCameraFrameFormat,
    SeekCamera,
    SeekFrame,
)


class Renderer:


    def __init__(self):
        self.busy = False
        self.busy2 = False
        self.frame = SeekFrame()
        self.frame2 = SeekFrame()
        self.camera = SeekCamera()
        self.camera2 = SeekCamera()
        self.frame_condition = Condition()
        self.first_frame = True
        self.frame_condition2 = Condition()
        self.first_frame2 = True


def on_frame(_camera, camera_frame, renderer):
    print(_camera.chipid)
    if _camera.chipid == 'E61738A10618': 
        with renderer.frame_condition:
            renderer.frame = camera_frame.color_argb8888
            renderer.frame_condition.notify()
  
            
def on_frame2(_camera, camera_frame, renderer):
    print(_camera.chipid)
    if _camera.chipid == 'E61738A10919': 
         with renderer.frame_condition2:
            renderer.frame2 = camera_frame.color_argb8888
            renderer.frame_condition2.notify()


def on_event(camera, event_type, event_status, renderer):

    print("{}: {}".format(str(event_type), camera.chipid))
    print("in")
    if event_type == SeekCameraManagerEvent.CONNECT:
        

        # Claim the renderer.
        # This is required in case of multiple cameras.
        if camera.chipid == "E61738A10618":
            renderer.busy = True
            renderer.camera = camera

            # Indicate the first frame has not come in yet.
            # This is required to properly resize the rendering window.
            renderer.first_frame = True
        
            # Set a custom color palette.
            # Other options can set in a similar fashion.
            camera.color_palette = SeekCameraColorPalette.TYRIAN

            # Start imaging and provide a custom callback to be called
            # every time a new frame is received.
            camera.register_frame_available_callback(on_frame, renderer)
            camera.capture_session_start(SeekCameraFrameFormat.COLOR_ARGB8888)
        if camera.chipid == "E61738A10919":
      
            # Claim the renderer.
            # This is required in case of multiple cameras.
            print(camera.chipid)
           
            print(camera.chipid)
            renderer.busy2 = True
            renderer.camera2 = camera

                # Indicate the first frame has not come in yet.
                # This is required to properly resize the rendering window.
            renderer.first_frame2 = True
                # Set a custom color palette.
                # Other options can set in a similar fashion.
            camera.color_palette = SeekCameraColorPalette.TYRIAN

                # Start imaging and provide a custom callback to be called
                # every time a new frame is received.
            camera.register_frame_available_callback(on_frame2, renderer)
            camera.capture_session_start(SeekCameraFrameFormat.COLOR_ARGB8888)

    elif event_type == SeekCameraManagerEvent.DISCONNECT:
        # Check that the camera disconnecting is one actually associated with
        # the renderer. This is required in case of multiple cameras.
        if renderer.camera == camera:
            # Stop imaging and reset all the renderer state.
            camera.capture_session_stop()
            renderer.camera = None
            renderer.frame = None
            renderer.fram2 = None
            renderer.busy = False

    elif event_type == SeekCameraManagerEvent.ERROR:
        print("{}: {}".format(str(event_status), camera.chipid))

    elif event_type == SeekCameraManagerEvent.READY_TO_PAIR:
        return


def main():
    window_name = "Seek Thermal1 - Python OpenCV Sample"
    window_name2 = "Seek Thermal2 - Python OpenCV Sample"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.namedWindow(window_name2, cv2.WINDOW_NORMAL)
    # Create a context structure responsible for managing all connected USB cameras.
    # Cameras with other IO types can be managed by using a bitwise or of the
    # SeekCameraIOType enum cases.
    with SeekCameraManager(SeekCameraIOType.USB) as manager:
        # Start listening for events.
        renderer = Renderer()
        manager.register_event_callback(on_event, renderer)

        while True:
            # Wait a maximum of 150ms for each frame to be received.
            # A condition variable is used to synchronize the access to the renderer;
            # it will be notified by the user defined frame available callback thread.
            with renderer.frame_condition:
                if renderer.frame_condition.wait(150.0 / 1000.0):
                    img = renderer.frame.data

                    # Resize the rendering window.
                    if renderer.first_frame:
                        (height, width, _) = img.shape
                        cv2.resizeWindow(window_name, width * 2, height * 2)
                        renderer.first_frame = False

                    # Render the image to the window.
                    cv2.imshow(window_name, img)
            with renderer.frame_condition2:
                if renderer.frame_condition2.wait(150.0 / 1000.0):
                    img = renderer.frame2.data

                    # Resize the rendering window.
                    if renderer.first_frame2:
                        (height, width, _) = img.shape
                        cv2.resizeWindow(window_name, width * 2, height * 2)
                        renderer.first_frame2 = False

                    # Render the image to the window.
                    cv2.imshow(window_name2, img)

            # Process key events.
            key = cv2.waitKey(1)
            if key == ord("q"):
                break

            # Check if the window has been closed manually.
            if not cv2.getWindowProperty(window_name, cv2.WND_PROP_VISIBLE):
                break

    cv2.destroyWindow(window_name)


if __name__ == "__main__":
    main()
