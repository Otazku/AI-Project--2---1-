"""
main.py — Attendance Management System
Premium Dark-Themed Tkinter GUI with 4 Tabs
"""

import tkinter as tk
from tkinter import ttk, messagebox
import cv2
import numpy as np
from PIL import Image, ImageTk, ImageDraw, ImageFont
import pandas as pd
import threading
import os
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.colors as mcolors

import db
import ml_analytics

db.init_db()

# ─── Color Palette ───────────────────────────────────────
BG_DARK      = "#0f1117"
BG_CARD      = "#1a1d27"
BG_CARD2     = "#22263a"
BG_INPUT     = "#2a2e3f"
ACCENT       = "#6c5ce7"
ACCENT_HOVER = "#7f6ff0"
ACCENT2      = "#00cec9"
TEXT_PRIMARY  = "#e8e8f0"
TEXT_SECONDARY= "#8b8da3"
TEXT_DIM      = "#5a5c72"
BORDER       = "#2d3148"
SUCCESS      = "#00b894"
WARNING      = "#fdcb6e"
DANGER       = "#e17055"
GRADIENT_1   = "#6c5ce7"
GRADIENT_2   = "#a29bfe"


class ModernButton(tk.Canvas):
    """A custom rounded button with hover effects."""
    def __init__(self, parent, text, command, width=180, height=42,
                 bg=ACCENT, hover_bg=ACCENT_HOVER, fg="white", **kwargs):
        super().__init__(parent, width=width, height=height,
                         bg=BG_CARD, highlightthickness=0, **kwargs)
        self.command = command
        self.bg = bg
        self.hover_bg = hover_bg
        self.fg = fg
        self.w = width
        self.h = height
        self.text = text
        self._draw(bg)
        self.bind("<Enter>", lambda e: self._draw(hover_bg))
        self.bind("<Leave>", lambda e: self._draw(bg))
        self.bind("<Button-1>", lambda e: self.command())

    def _draw(self, color):
        self.delete("all")
        r = 10
        self.create_rounded_rect(2, 2, self.w-2, self.h-2, r, fill=color, outline="")
        self.create_text(self.w//2, self.h//2, text=self.text,
                         fill=self.fg, font=("Segoe UI Semibold", 10))

    def create_rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        self.create_arc(x1, y1, x1+2*r, y1+2*r, start=90, extent=90, style="pieslice", **kwargs)
        self.create_arc(x2-2*r, y1, x2, y1+2*r, start=0, extent=90, style="pieslice", **kwargs)
        self.create_arc(x1, y2-2*r, x1+2*r, y2, start=180, extent=90, style="pieslice", **kwargs)
        self.create_arc(x2-2*r, y2-2*r, x2, y2, start=270, extent=90, style="pieslice", **kwargs)
        self.create_rectangle(x1+r, y1, x2-r, y2, **kwargs)
        self.create_rectangle(x1, y1+r, x2, y2-r, **kwargs)


class StatusBadge(tk.Frame):
    """A small colored status indicator."""
    def __init__(self, parent, text, color=SUCCESS):
        super().__init__(parent, bg=BG_CARD)
        self.dot = tk.Canvas(self, width=10, height=10, bg=BG_CARD, highlightthickness=0)
        self.dot.create_oval(2, 2, 9, 9, fill=color, outline="")
        self.dot.pack(side=tk.LEFT, padx=(0, 5))
        self.label = tk.Label(self, text=text, bg=BG_CARD, fg=color,
                              font=("Segoe UI", 9))
        self.label.pack(side=tk.LEFT)


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Attendance System")
        self.root.geometry("1100x750")
        self.root.configure(bg=BG_DARK)
        self.root.minsize(900, 600)

        # ─── Custom ttk Style ────────────────────────────
        self.style = ttk.Style()
        self.style.theme_use("clam")

        self.style.configure("TNotebook", background=BG_DARK, borderwidth=0)
        self.style.configure("TNotebook.Tab",
                             background=BG_CARD, foreground=TEXT_SECONDARY,
                             padding=[20, 10], font=("Segoe UI Semibold", 10))
        self.style.map("TNotebook.Tab",
                       background=[("selected", ACCENT)],
                       foreground=[("selected", "white")])

        self.style.configure("Treeview",
                             background=BG_CARD2, foreground=TEXT_PRIMARY,
                             fieldbackground=BG_CARD2, borderwidth=0,
                             font=("Segoe UI", 10), rowheight=32)
        self.style.configure("Treeview.Heading",
                             background=BG_CARD, foreground=ACCENT,
                             font=("Segoe UI Semibold", 10), borderwidth=0)
        self.style.map("Treeview",
                       background=[("selected", ACCENT)],
                       foreground=[("selected", "white")])

        # ─── Header ──────────────────────────────────────
        header = tk.Frame(root, bg=BG_DARK, height=60)
        header.pack(fill="x", pady=(10, 0), padx=20)
        header.pack_propagate(False)

        tk.Label(header, text="AI Attendance System",
                 bg=BG_DARK, fg=TEXT_PRIMARY,
                 font=("Segoe UI Bold", 18)).pack(side=tk.LEFT)

        self.status_badge = StatusBadge(header, "System Ready", SUCCESS)
        self.status_badge.pack(side=tk.RIGHT, pady=15)

        # ─── Separator ───────────────────────────────────
        sep = tk.Canvas(root, height=2, bg=BG_DARK, highlightthickness=0)
        sep.pack(fill="x", padx=20)
        sep.create_line(0, 1, 2000, 1, fill=BORDER)

        # ─── Notebook ────────────────────────────────────
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(expand=True, fill="both", padx=20, pady=(5, 20))

        self.tab_live = tk.Frame(self.notebook, bg=BG_DARK)
        self.tab_register = tk.Frame(self.notebook, bg=BG_DARK)
        self.tab_records = tk.Frame(self.notebook, bg=BG_DARK)
        self.tab_analytics = tk.Frame(self.notebook, bg=BG_DARK)

        self.notebook.add(self.tab_live, text="  Live Attendance  ")
        self.notebook.add(self.tab_register, text="  Register Student  ")
        self.notebook.add(self.tab_records, text="  Records  ")
        self.notebook.add(self.tab_analytics, text="  ML Analytics  ")

        self.setup_live_tab()
        self.setup_register_tab()
        self.setup_records_tab()
        self.setup_analytics_tab()

        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_change)

    # ════════════════════════════════════════════════════════
    #  TAB 1: LIVE ATTENDANCE
    # ════════════════════════════════════════════════════════
    def setup_live_tab(self):
        container = tk.Frame(self.tab_live, bg=BG_DARK)
        container.pack(expand=True, fill="both", padx=20, pady=15)

        # Left: video feed
        left = tk.Frame(container, bg=BG_CARD, highlightbackground=BORDER,
                        highlightthickness=1)
        left.pack(side=tk.LEFT, expand=True, fill="both", padx=(0, 10))

        tk.Label(left, text="LIVE CAMERA FEED", bg=BG_CARD, fg=TEXT_DIM,
                 font=("Segoe UI", 9, "bold")).pack(pady=(12, 5))

        self.video_label = tk.Label(left, bg=BG_CARD2, width=64, height=24,
                                    text="Camera Off", fg=TEXT_DIM,
                                    font=("Segoe UI", 12))
        self.video_label.pack(padx=15, pady=(0, 15), expand=True, fill="both")

        # Right: controls + log
        right = tk.Frame(container, bg=BG_CARD, width=280,
                         highlightbackground=BORDER, highlightthickness=1)
        right.pack(side=tk.RIGHT, fill="y")
        right.pack_propagate(False)

        tk.Label(right, text="CONTROLS", bg=BG_CARD, fg=TEXT_DIM,
                 font=("Segoe UI", 9, "bold")).pack(pady=(15, 10))

        self.btn_start = ModernButton(right, "Start Camera",
                                      self.start_camera, width=220, bg=SUCCESS)
        self.btn_start.pack(pady=5)

        self.btn_stop = ModernButton(right, "Stop Camera",
                                     self.stop_camera, width=220, bg=DANGER)
        self.btn_stop.pack(pady=5)

        tk.Label(right, text="", bg=BG_CARD).pack(pady=3)

        tk.Label(right, text="LIVE LOG", bg=BG_CARD, fg=TEXT_DIM,
                 font=("Segoe UI", 9, "bold")).pack()

        self.log_list = tk.Listbox(right, bg=BG_CARD2, fg=ACCENT2,
                                   font=("Consolas", 9), borderwidth=0,
                                   highlightthickness=0, selectbackground=ACCENT)
        self.log_list.pack(padx=15, pady=10, fill="both", expand=True)

        self.cam = None
        self.is_running = False
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        if os.path.exists("trainer.yml"):
            self.recognizer.read("trainer.yml")
        self.faceCascade = cv2.CascadeClassifier("haarcascade_frontalface_default.xml")
        self.marked_today = set()

    def start_camera(self):
        if not os.path.exists("trainer.yml"):
            messagebox.showwarning("Warning", "Model not trained yet! Register a student first.")
            return
        self.recognizer.read("trainer.yml")
        self.students = ["Unknown"] + db.get_all_students()
        self.cam = cv2.VideoCapture(0)
        self.is_running = True
        self.status_badge.label.config(text="Camera Active", fg=SUCCESS)
        self.update_frame()

    def stop_camera(self):
        self.is_running = False
        if self.cam:
            self.cam.release()
        self.video_label.config(image="", text="Camera Off", fg=TEXT_DIM)
        self.status_badge.label.config(text="System Ready", fg=SUCCESS)

    def update_frame(self):
        if not self.is_running:
            return
        ret, frame = self.cam.read()
        if ret:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.faceCascade.detectMultiScale(gray, 1.2, 5)
            for (x, y, w, h) in faces:
                fid, confidence = self.recognizer.predict(gray[y:y+h, x:x+w])
                if confidence < 70 and 0 <= fid < len(self.students):
                    name = self.students[fid]
                else:
                    name = "Unknown"

                color = (0, 206, 201) if name != "Unknown" else (225, 112, 85)
                cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
                cv2.putText(frame, name, (x, y-10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

                if name != "Unknown" and name not in self.marked_today:
                    if db.log_attendance(name):
                        self.marked_today.add(name)
                        self.log_list.insert(0, f"[OK] {name}")
                        self.log_list.itemconfig(0, fg=SUCCESS)

            img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(img)
            imgtk = ImageTk.PhotoImage(image=img)
            self.video_label.imgtk = imgtk
            self.video_label.configure(image=imgtk, text="")
        self.root.after(15, self.update_frame)

    # ════════════════════════════════════════════════════════
    #  TAB 2: REGISTER STUDENT
    # ════════════════════════════════════════════════════════
    def setup_register_tab(self):
        outer = tk.Frame(self.tab_register, bg=BG_DARK)
        outer.pack(expand=True)

        card = tk.Frame(outer, bg=BG_CARD, highlightbackground=BORDER,
                        highlightthickness=1, padx=40, pady=35)
        card.pack()

        tk.Label(card, text="Register New Student", bg=BG_CARD, fg=TEXT_PRIMARY,
                 font=("Segoe UI Bold", 16)).pack(pady=(0, 5))
        tk.Label(card, text="Capture face data and train the recognition model",
                 bg=BG_CARD, fg=TEXT_SECONDARY,
                 font=("Segoe UI", 10)).pack(pady=(0, 25))

        # Name input
        input_frame = tk.Frame(card, bg=BG_CARD)
        input_frame.pack(fill="x")
        tk.Label(input_frame, text="STUDENT NAME", bg=BG_CARD, fg=TEXT_DIM,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self.entry_name = tk.Entry(input_frame, bg=BG_INPUT, fg=TEXT_PRIMARY,
                                   font=("Segoe UI", 12), insertbackground=ACCENT,
                                   borderwidth=0, highlightthickness=1,
                                   highlightbackground=BORDER,
                                   highlightcolor=ACCENT)
        self.entry_name.pack(fill="x", ipady=8, pady=(3, 20))

        # Buttons
        btn_row = tk.Frame(card, bg=BG_CARD)
        btn_row.pack()

        ModernButton(btn_row, "1. Capture Faces", self.capture_faces,
                     width=200, bg=ACCENT).pack(side=tk.LEFT, padx=8)
        ModernButton(btn_row, "2. Train Model", self.train_model,
                     width=200, bg=ACCENT2).pack(side=tk.LEFT, padx=8)

        # Status
        self.register_status = tk.Label(card, text="", bg=BG_CARD, fg=TEXT_SECONDARY,
                                        font=("Segoe UI", 10))
        self.register_status.pack(pady=(20, 0))

    def capture_faces(self):
        name = self.entry_name.get().strip()
        if not name:
            messagebox.showerror("Error", "Please enter a student name.")
            return

        if not os.path.exists("dataset"):
            os.makedirs("dataset")

        students = ["Unknown"] + db.get_all_students()
        if name in students:
            student_id = students.index(name)
        else:
            db.add_student(name)
            students = ["Unknown"] + db.get_all_students()
            student_id = students.index(name)

        self.register_status.config(text="Opening camera... Look at the webcam!", fg=WARNING)
        self.root.update()

        cam = cv2.VideoCapture(0)
        face_detector = cv2.CascadeClassifier("haarcascade_frontalface_default.xml")
        count = 0

        while True:
            ret, img = cam.read()
            if not ret:
                break
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            faces = face_detector.detectMultiScale(gray, 1.3, 5)
            for (x, y, w, h) in faces:
                count += 1
                cv2.imwrite(f"dataset/User.{student_id}.{count}.jpg",
                            gray[y:y+h, x:x+w])
                cv2.rectangle(img, (x, y), (x+w, y+h), (108, 92, 231), 2)
                cv2.putText(img, f"Captured {count}/30", (x, y-10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.imshow("Capturing Faces — Press ESC to cancel", img)
            if count >= 30 or cv2.waitKey(1) == 27:
                break

        cam.release()
        cv2.destroyAllWindows()
        self.register_status.config(
            text=f"Captured {count} face images for '{name}'", fg=SUCCESS)

    def train_model(self):
        self.register_status.config(text="Training model...", fg=WARNING)
        self.root.update()
        try:
            from trainer import getImagesAndLabels
            faces, ids = getImagesAndLabels("dataset")
            if not faces:
                messagebox.showerror("Error", "No face data found. Capture first!")
                self.register_status.config(text="Training failed — no data", fg=DANGER)
                return
            recognizer = cv2.face.LBPHFaceRecognizer_create()
            recognizer.train(faces, np.array(ids))
            recognizer.save("trainer.yml")
            self.register_status.config(text="Model trained successfully!", fg=SUCCESS)
        except Exception as e:
            messagebox.showerror("Error", str(e))
            self.register_status.config(text="Training failed", fg=DANGER)

    # ════════════════════════════════════════════════════════
    #  TAB 3: RECORDS
    # ════════════════════════════════════════════════════════
    def setup_records_tab(self):
        container = tk.Frame(self.tab_records, bg=BG_DARK)
        container.pack(expand=True, fill="both", padx=20, pady=15)

        # Top bar
        top = tk.Frame(container, bg=BG_CARD, highlightbackground=BORDER,
                       highlightthickness=1)
        top.pack(fill="x", pady=(0, 10))

        tk.Label(top, text="Attendance Records", bg=BG_CARD, fg=TEXT_PRIMARY,
                 font=("Segoe UI Bold", 14)).pack(side=tk.LEFT, padx=15, pady=12)

        ModernButton(top, "Refresh", self.load_records,
                     width=120, height=34, bg=ACCENT).pack(side=tk.RIGHT, padx=15, pady=8)

        self.record_count_label = tk.Label(top, text="", bg=BG_CARD,
                                           fg=TEXT_SECONDARY, font=("Segoe UI", 10))
        self.record_count_label.pack(side=tk.RIGHT, padx=5)

        # Table
        tree_frame = tk.Frame(container, bg=BG_CARD, highlightbackground=BORDER,
                              highlightthickness=1)
        tree_frame.pack(expand=True, fill="both")

        columns = ("ID", "Name", "Time", "Date", "Day", "Hour")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col)
            w = 60 if col in ("ID", "Hour") else 140
            self.tree.column(col, width=w, anchor="center")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill="y")
        self.tree.pack(expand=True, fill="both", padx=2, pady=2)

    def load_records(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        records = db.get_all_attendance()
        for r in records:
            self.tree.insert("", tk.END, values=(
                r["id"], r["student_name"], r["time"],
                r["date"], r["day_of_week"], r["hour"]))
        self.record_count_label.config(text=f"{len(records)} records")

    # ════════════════════════════════════════════════════════
    #  TAB 4: ML ANALYTICS
    # ════════════════════════════════════════════════════════
    def setup_analytics_tab(self):
        container = tk.Frame(self.tab_analytics, bg=BG_DARK)
        container.pack(expand=True, fill="both", padx=20, pady=15)

        # Top bar
        top = tk.Frame(container, bg=BG_CARD, highlightbackground=BORDER,
                       highlightthickness=1)
        top.pack(fill="x", pady=(0, 10))

        tk.Label(top, text="ML Behavior Analytics", bg=BG_CARD, fg=TEXT_PRIMARY,
                 font=("Segoe UI Bold", 14)).pack(side=tk.LEFT, padx=15, pady=12)

        ModernButton(top, "Run Analysis", self.run_analysis,
                     width=150, height=34, bg=ACCENT).pack(side=tk.RIGHT, padx=10, pady=8)
        ModernButton(top, "Seed Demo Data", self.seed_data,
                     width=150, height=34, bg=ACCENT2).pack(side=tk.RIGHT, padx=5, pady=8)

        # Content area — split into charts and stats
        self.analytics_content = tk.Frame(container, bg=BG_DARK)
        self.analytics_content.pack(expand=True, fill="both")

    def seed_data(self):
        db.seed_synthetic_data()
        messagebox.showinfo("Success", "Synthetic data seeded successfully!")
        self.run_analysis()

    def run_analysis(self):
        for w in self.analytics_content.winfo_children():
            w.destroy()

        df = db.get_attendance_dataframe()
        if df.empty:
            tk.Label(self.analytics_content, text="No data to analyze.\nClick 'Seed Demo Data' first.",
                     bg=BG_DARK, fg=TEXT_SECONDARY, font=("Segoe UI", 12)).pack(pady=40)
            return

        res = ml_analytics.run_kmeans(df, n_clusters=3)
        if res.get("error"):
            tk.Label(self.analytics_content, text=res["error"],
                     bg=BG_DARK, fg=DANGER, font=("Segoe UI", 11)).pack(pady=40)
            return

        # ── Charts Row ─────────────────────────────────
        chart_frame = tk.Frame(self.analytics_content, bg=BG_DARK)
        chart_frame.pack(fill="both", expand=True, pady=(0, 10))

        fig = Figure(figsize=(10, 3.8), facecolor=BG_CARD)

        # Cluster scatter plot
        ax1 = fig.add_subplot(121)
        ax1.set_facecolor(BG_CARD2)
        dfc = res["df_clustered"]
        colors_map = {0: "#6c5ce7", 1: "#00cec9", 2: "#e17055"}
        point_colors = [colors_map.get(c, "#aaa") for c in dfc["cluster"]]
        ax1.scatter(dfc["hour"], dfc["day_num"], c=point_colors, s=50, alpha=0.7, edgecolors="white", linewidth=0.5)
        ax1.set_title("K-Means Behavior Clusters", color=TEXT_PRIMARY, fontsize=11, fontweight="bold")
        ax1.set_xlabel("Hour of Day", color=TEXT_SECONDARY, fontsize=9)
        ax1.set_ylabel("Day (0=Mon, 5=Sat)", color=TEXT_SECONDARY, fontsize=9)
        ax1.tick_params(colors=TEXT_DIM)
        for spine in ax1.spines.values():
            spine.set_color(BORDER)

        # Daily bar chart
        ax2 = fig.add_subplot(122)
        ax2.set_facecolor(BG_CARD2)
        counts = ml_analytics.get_daily_counts(df)
        bars = ax2.bar(list(counts.keys()), list(counts.values()),
                       color=[ACCENT, ACCENT2, SUCCESS, WARNING, DANGER, "#a29bfe"],
                       edgecolor="none", width=0.6)
        ax2.set_title("Attendance by Day", color=TEXT_PRIMARY, fontsize=11, fontweight="bold")
        ax2.tick_params(colors=TEXT_DIM, labelsize=8)
        ax2.set_ylabel("Count", color=TEXT_SECONDARY, fontsize=9)
        for spine in ax2.spines.values():
            spine.set_color(BORDER)

        fig.tight_layout(pad=2.0)
        canvas = FigureCanvasTkAgg(fig, master=chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

        # ── Stats Cards Row ────────────────────────────
        stats_frame = tk.Frame(self.analytics_content, bg=BG_DARK)
        stats_frame.pack(fill="x")

        behavior = ml_analytics.run_behavior_analysis(df)
        for stat in behavior:
            cluster = res["student_clusters"].get(stat["name"], "Unknown")
            cluster_clean = cluster.encode("ascii", "ignore").decode("ascii").strip()

            card = tk.Frame(stats_frame, bg=BG_CARD, highlightbackground=BORDER,
                            highlightthickness=1, padx=20, pady=12)
            card.pack(side=tk.LEFT, expand=True, fill="both", padx=5)

            tk.Label(card, text=stat["name"], bg=BG_CARD, fg=TEXT_PRIMARY,
                     font=("Segoe UI Bold", 11)).pack(anchor="w")
            tk.Label(card, text=f"Classification: {cluster_clean}", bg=BG_CARD,
                     fg=ACCENT, font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 8))

            metrics = [
                ("Attendance", f"{stat['attendance_rate']}%"),
                ("Streak", f"{stat['streak']} days"),
                ("Avg Arrival", f"{stat['avg_hour']}:00"),
                ("Best Day", stat["most_common_day"]),
            ]
            for label, value in metrics:
                row = tk.Frame(card, bg=BG_CARD)
                row.pack(fill="x", pady=1)
                tk.Label(row, text=label, bg=BG_CARD, fg=TEXT_DIM,
                         font=("Segoe UI", 9)).pack(side=tk.LEFT)
                tk.Label(row, text=value, bg=BG_CARD, fg=TEXT_PRIMARY,
                         font=("Segoe UI Semibold", 9)).pack(side=tk.RIGHT)

    def on_tab_change(self, event):
        idx = self.notebook.index(self.notebook.select())
        if idx != 0 and self.is_running:
            self.stop_camera()
        if idx == 2:
            self.load_records()


# ─── Launch ──────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.protocol("WM_DELETE_WINDOW", lambda: (app.stop_camera(), root.destroy()))
    root.mainloop()
