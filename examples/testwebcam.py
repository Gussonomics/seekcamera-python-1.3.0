# dual_webcam_threaded_tk_opencv.py
import cv2
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
import os

# ---------- Worker: one per camera, runs in its own thread ----------
class CameraWorker:
    def __init__(self, index: int, width: int = 1280, height: int = 720):
        self.index = index
        self.width = width
        self.height = height
        self.cap = None
        self.thread = None
        self.stop_event = threading.Event()
        self.frame_lock = threading.Lock()
        self._frame = None
        self.running = False
        self.last_error = None

    def start(self) -> bool:
        self.stop()  # ensure clean state
        # CAP_DSHOW helps on some Windows setups; harmless elsewhere
        self.cap = cv2.VideoCapture(self.index, cv2.CAP_DSHOW)
        if not self.cap or not self.cap.isOpened():
            self.last_error = f"Cannot open camera at index {self.index}"
            self.cap = None
            return False

        # Try setting resolution (best-effort)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)

        self.stop_event.clear()
        self.running = True
        self.thread = threading.Thread(target=self._loop, name=f"Cam{self.index}-Thread", daemon=True)
        self.thread.start()
        return True

    def _loop(self):
        # Read frames until asked to stop
        while not self.stop_event.is_set():
            ok, frame = self.cap.read()
            if not ok:
                self.last_error = "Failed to read frame"
                # Brief sleep to avoid tight error loop
                time.sleep(0.01)
                continue
            with self.frame_lock:
                self._frame = frame
            # Small sleep to reduce CPU; tweak for your needs
            time.sleep(0.001)

    def get_frame(self):
        with self.frame_lock:
            return None if self._frame is None else self._frame.copy()

    def snapshot(self, path: str) -> bool:
        frame = self.get_frame()
        if frame is None:
            return False
        return cv2.imwrite(path, frame)  # BGR

    def stop(self):
        self.running = False
        self.stop_event.set()
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        self.thread = None
        if self.cap:
            try:
                self.cap.release()
            except Exception:
                pass
        self.cap = None


# ---------- UI Panel for one camera ----------
class CameraPanel(ttk.Frame):
    def __init__(self, master, title="Camera", default_index=0):
        super().__init__(master, padding=8)
        self.worker = None

        header = ttk.Frame(self)
        header.pack(fill="x")
        ttk.Label(header, text=title, font=("TkDefaultFont", 10, "bold")).pack(side="left")

        ctrl = ttk.Frame(self)
        ctrl.pack(fill="x", pady=(6, 0))
        ttk.Label(ctrl, text="Index:").pack(side="left")
        self.index_var = tk.IntVar(value=default_index)
        ttk.Spinbox(ctrl, from_=0, to=10, width=5, textvariable=self.index_var).pack(side="left", padx=(4, 8))

        self.btn_start = ttk.Button(ctrl, text="Start", command=self.start)
        self.btn_start.pack(side="left")
        self.btn_stop = ttk.Button(ctrl, text="Stop", command=self.stop, state="disabled")
        self.btn_stop.pack(side="left", padx=(6, 0))
        self.btn_snap = ttk.Button(ctrl, text="Snapshot", command=self.snapshot, state="disabled")
        self.btn_snap.pack(side="left", padx=(6, 0))

        self.video = ttk.Label(self)
        self.video.pack(pady=8)

        self.status = tk.StringVar(value="Idle")
        ttk.Label(self, textvariable=self.status, relief="sunken", anchor="w").pack(fill="x")

        # schedule UI refresh timer handle
        self._ui_job = None

    def start(self):
        self.stop()  # ensure fresh
        idx = int(self.index_var.get())
        self.worker = CameraWorker(idx)
        if not self.worker.start():
            msg = self.worker.last_error or f"Failed to start camera {idx}"
            messagebox.showerror("Camera Error", msg)
            self.status.set(msg)
            self.worker = None
            return
        self.btn_start.config(state="disabled")
        self.btn_stop.config(state="normal")
        self.btn_snap.config(state="normal")
        self.status.set(f"Camera {idx} running (threaded)")
        self._schedule_ui_update()

    def stop(self):
        if self._ui_job:
            try:
                self.after_cancel(self._ui_job)
            except Exception:
                pass
            self._ui_job = None
        if self.worker:
            self.worker.stop()
            self.worker = None
        self.video.config(image="", text="")
        self.btn_start.config(state="normal")
        self.btn_stop.config(state="disabled")
        self.btn_snap.config(state="disabled")
        self.status.set("Stopped")

    def _schedule_ui_update(self):
        # Pull latest frame from worker and display (Tk must update on main thread)
        if self.worker and self.worker.running:
            frame = self.worker.get_frame()
            if frame is not None:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                imgtk = ImageTk.PhotoImage(Image.fromarray(rgb))
                self.video.imgtk = imgtk  # keep reference
                self.video.configure(image=imgtk)
            elif self.worker.last_error:
                self.status.set(self.worker.last_error)
        # ~60–70 fps cap; increase to 25–33 ms if CPU usage is high
        self._ui_job = self.after(15, self._schedule_ui_update)

    def snapshot(self, preset_path: str | None = None):
        if not self.worker or not self.worker.running:
            messagebox.showinfo("Snapshot", "Camera is not running.")
            return None
        if preset_path is None:
            path = filedialog.asksaveasfilename(
                defaultextension=".png",
                filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg;*.jpeg"), ("All files", "*.*")]
            )
            if not path:
                return None
        else:
            path = preset_path
        ok = self.worker.snapshot(path)
        if ok:
            self.status.set(f"Saved: {os.path.basename(path)}")
            return path
        else:
            messagebox.showerror("Save Error", "No frame available.")
            return None


# ---------- Main App ----------
class DualWebcamApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Dual Webcam (Threaded) - OpenCV + Tkinter")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        top = ttk.Frame(root, padding=8)
        top.pack(fill="x")
        ttk.Button(top, text="Start All", command=self.start_all).pack(side="left")
        ttk.Button(top, text="Stop All", command=self.stop_all).pack(side="left", padx=(6, 0))
        ttk.Button(top, text="Snap Both", command=self.snap_both).pack(side="left", padx=(6, 0))
        ttk.Button(top, text="Quit", command=self.on_close).pack(side="right")

        body = ttk.Frame(root)
        body.pack(fill="both", expand=True)
        self.cam_a = CameraPanel(body, title="Camera A", default_index=0)
        self.cam_b = CameraPanel(body, title="Camera B", default_index=1)
        self.cam_a.grid(row=0, column=0, sticky="nsew")
        self.cam_b.grid(row=0, column=1, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)

        root.bind("<F5>", lambda e: self.start_all())
        root.bind("<F6>", lambda e: self.stop_all())

    def start_all(self):
        self.cam_a.start()
        self.cam_b.start()

    def stop_all(self):
        self.cam_a.stop()
        self.cam_b.stop()

    def snap_both(self):
        directory = filedialog.askdirectory(mustexist=True)
        if not directory:
            return
        a_path = os.path.join(directory, "snapshot_A.png")
        b_path = os.path.join(directory, "snapshot_B.png")
        sa = self.cam_a.snapshot(a_path)
        sb = self.cam_b.snapshot(b_path)
        if sa or sb:
            msg = "Saved:"
            if sa: msg += f"\n - {sa}"
            if sb: msg += f"\n - {sb}"
            messagebox.showinfo("Snapshots", msg)
        else:
            messagebox.showinfo("Snapshots", "No images saved.")

    def on_close(self):
        self.stop_all()
        self.root.destroy()


def main():
    root = tk.Tk()
    # Optional: nicer default theme
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass
    DualWebcamApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
